"""设置 TRADE_MYSQL_SERVER_URL 后在随机独立库验证真实 InnoDB 锁与迁移。"""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
import os
from threading import Barrier
import uuid

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.exceptions import BizError
from app.models import FoundItem, LostItem, MatchRecord, User
from app.models.trade import Order, Product, utcnow
from app.services.circulation_guard import claim_lane_open, ensure_claim_lane, lock_found
from app.services.circulation_service import CirculationService
from conftest import PNG


@pytest.fixture
def mysql_case(tmp_path, monkeypatch):
    server_url = os.environ.get("TRADE_MYSQL_SERVER_URL")
    if not server_url:
        pytest.skip("TRADE_MYSQL_SERVER_URL 未设置，未执行真实 MySQL 验证")
    server = create_engine(server_url)
    database = "trade_test_" + uuid.uuid4().hex[:16]
    url = make_url(server_url).set(database=database)
    with server.begin() as connection:
        connection.execute(text(f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4"))
    engine = create_engine(url, isolation_level="REPEATABLE READ")
    sessions = sessionmaker(engine, autoflush=False)
    try:
        monkeypatch.setattr(settings, "DATABASE_URL", url.render_as_string(hide_password=False))
        config = Config("migrations/alembic.ini")
        config.attributes["configure_logger"] = False
        command.upgrade(config, "head")
        command.downgrade(config, "0010_recognition_task")
        assert "claim_deadline_at" not in {column["name"] for column in inspect(engine).get_columns("found_item")}
        command.upgrade(config, "head")
        monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
        (tmp_path / "bag.png").write_bytes(PNG)
        with sessions() as db:
            users = []
            for index in range(4):
                user = User(student_no=f"mysql{index}", phone=f"1390000000{index}",
                            password_hash="unused", role=int(index == 0))
                db.add(user)
                db.flush()
                users.append(user.id)
            found = FoundItem(finder_id=users[1], category_name="书包", images=["/uploads/bag.png"],
                              description="MySQL test", keep_status=0,
                              publicized_at=utcnow() - timedelta(days=100),
                              claim_deadline_at=utcnow() - timedelta(days=1))
            lost = LostItem(publisher_id=users[2], category_name="书包", title="lost", description="lost bag", images=[])
            db.add_all([found, lost])
            db.flush()
            match = MatchRecord(found_id=found.id, lost_id=lost.id, match_score=80, status=0)
            db.add(match)
            db.commit()
            found_id, match_id = found.id, match.id
        yield sessions, users, found_id, match_id
    finally:
        engine.dispose()
        with server.begin() as connection:
            connection.execute(text(f"DROP DATABASE `{database}`"))
        server.dispose()


def ready_draft(sessions, users, found_id, *, approve=False):
    with sessions() as db:
        service = CirculationService(db)
        product, reasons = service.create_draft(found_id)
        assert not reasons
        product.title = "书包"
        product.description = "公开描述"
        product.price = Decimal("12.50")
        product.seller_id = users[1]
        product.disposal_basis = "测试处置授权"
        db.commit()
        product_id = product.id
        if approve:
            service.approve(product_id, db.get(User, users[0]))
            db.commit()
        return product_id


def test_mysql_competing_buyers(mysql_case):
    sessions, users, found_id, _ = mysql_case
    product_id = ready_draft(sessions, users, found_id, approve=True)
    barrier = Barrier(2)

    def buy(user_id):
        with sessions() as db:
            user = db.get(User, user_id)
            barrier.wait(timeout=15)
            try:
                CirculationService(db).create_order(product_id, user)
                db.commit()
                return "purchased"
            except BizError:
                db.rollback()
                return "blocked"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(buy, users[2:]))
    assert sorted(outcomes) == ["blocked", "purchased"]
    with sessions() as db:
        order = db.query(Order).one()
        assert order.price == Decimal("12.50")
        CirculationService(db).update_order(order.id, db.get(User, order.buyer_id), complete=True)
        db.commit()
        assert db.get(Product, product_id).status == "sold"
        assert db.get(FoundItem, found_id).status == 0


def test_mysql_claim_and_approve_are_exclusive(mysql_case):
    sessions, users, found_id, match_id = mysql_case
    product_id = ready_draft(sessions, users, found_id)
    barrier = Barrier(2)

    def act(operation):
        with sessions() as db:
            admin = db.get(User, users[0])
            barrier.wait(timeout=15)
            try:
                if operation == "claim":
                    ensure_claim_lane(db, found_id)
                    db.get(MatchRecord, match_id).status = 1
                else:
                    CirculationService(db).approve(product_id, admin)
                db.commit()
                return "success"
            except BizError:
                db.rollback()
                return "blocked"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(act, ["claim", "approve"]))
    assert sorted(outcomes) == ["blocked", "success"]


def test_mysql_two_scanners_create_one_draft(mysql_case):
    sessions, _, found_id, _ = mysql_case
    barrier = Barrier(2)

    def scan_once(number):
        with sessions() as db:
            barrier.wait(timeout=15)
            product, _ = CirculationService(db).create_draft(found_id)
            db.commit()
            return product is not None

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(scan_once, range(2))) == 1
    with sessions() as db:
        assert db.query(Product).count() == 1


def test_mysql_locked_lane_check_ignores_stale_snapshot(mysql_case):
    sessions, users, found_id, _ = mysql_case
    product_id = ready_draft(sessions, users, found_id)
    with sessions() as worker:
        assert worker.get(Product, product_id).status == "draft"
        with sessions() as admin_session:
            CirculationService(admin_session).approve(product_id, admin_session.get(User, users[0]))
            admin_session.commit()
        lock_found(worker, found_id)
        assert not claim_lane_open(worker, found_id, lock=True)
