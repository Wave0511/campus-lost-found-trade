from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from app.core.config import settings


def test_legacy_upgrade_does_not_enable_old_found_items(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'legacy.db').as_posix()}"
    monkeypatch.setattr(settings, "DATABASE_URL", url)
    config = Config("migrations/alembic.ini")
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")
    command.downgrade(config, "0010_recognition_task")
    engine = create_engine(url)
    try:
        assert "claim_deadline_at" not in {column["name"] for column in inspect(engine).get_columns("found_item")}
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO user (id, student_no, phone, password_hash, role, credit_score, status, created_at) "
                              "VALUES (1, 'legacy', '13800000000', 'unused', 0, 100, 0, '2020-01-01')"))
            conn.execute(text("INSERT INTO found_item (id, finder_id, category_name, description, images, keep_status, "
                              "contact_allowed, status, created_at, expires_at) "
                              "VALUES (1, 1, 'bag', 'old record', '[]', 0, 1, 0, '2020-01-01', '2020-04-01')"))
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        with engine.connect() as conn:
            row = conn.execute(text("SELECT publicized_at, claim_deadline_at, description FROM found_item WHERE id=1")).one()
            assert row == (None, None, "old record")
            assert conn.execute(text("SELECT COUNT(*) FROM products")).scalar() == 0
        assert {"products", "orders", "ownership_reviews"}.issubset(inspect(engine).get_table_names())
    finally:
        engine.dispose()
