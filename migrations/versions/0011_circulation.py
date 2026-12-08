"""到期拾物草稿、交易订单与归属异议，历史记录保留空截止时间。"""

import sqlalchemy as sa
from alembic import op

revision = "0011_circulation"
down_revision = "0010_recognition_task"
branch_labels = None
depends_on = None


def identifier(name, target=None, **kwargs):
    constraints = [sa.ForeignKey(target, ondelete="RESTRICT")] if target else []
    return sa.Column(name, sa.BigInteger().with_variant(sa.Integer(), "sqlite"), *constraints, **kwargs)


def upgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("found_item")}
    for name in ("publicized_at", "claim_deadline_at"):
        if name not in columns:
            op.add_column("found_item", sa.Column(name, sa.DateTime(), nullable=True))
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("found_item")}
    if "ix_found_item_claim_deadline_at" not in indexes:
        op.create_index("ix_found_item_claim_deadline_at", "found_item", ["claim_deadline_at"])
    existing = set(sa.inspect(bind).get_table_names())
    if "products" not in existing:
        op.create_table(
            "products",
            identifier("id", primary_key=True, autoincrement=True),
            identifier("source_found_id", "found_item.id", nullable=False, unique=True),
            sa.Column("title", sa.String(100), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("category", sa.String(100), nullable=False, index=True),
            sa.Column("images", sa.JSON(), nullable=False),
            sa.Column("price", sa.Numeric(10, 2), nullable=True),
            identifier("seller_id", "user.id", nullable=True),
            sa.Column("status", sa.String(16), nullable=False, index=True),
            sa.Column("source_snapshot", sa.JSON(), nullable=False),
            sa.Column("disposal_basis", sa.Text(), nullable=False),
            sa.Column("review_note", sa.Text(), nullable=False),
            identifier("reviewed_by", "user.id", nullable=True),
            sa.Column("reviewed_at", sa.DateTime(), nullable=True),
            sa.Column("custody_confirmed_at", sa.DateTime(), nullable=True),
            sa.Column("listed_at", sa.DateTime(), nullable=True),
            sa.Column("sold_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.CheckConstraint("status IN ('draft','on_sale','reserved','sold','removed','frozen')", name="ck_product_status"),
            sa.CheckConstraint("price IS NULL OR price > 0", name="ck_product_price"),
        )
    if "orders" not in existing:
        op.create_table(
            "orders",
            identifier("id", primary_key=True, autoincrement=True),
            identifier("product_id", "products.id", nullable=False, index=True),
            identifier("active_product_id", "products.id", nullable=True, unique=True),
            identifier("buyer_id", "user.id", nullable=False, index=True),
            identifier("seller_id", "user.id", nullable=False, index=True),
            sa.Column("price", sa.Numeric(10, 2), nullable=False),
            sa.Column("status", sa.String(16), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.Column("canceled_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint("status IN ('pending','completed','canceled')", name="ck_order_status"),
            sa.CheckConstraint("price > 0", name="ck_order_price"),
        )
    if "ownership_reviews" not in existing:
        op.create_table(
            "ownership_reviews",
            identifier("id", primary_key=True, autoincrement=True),
            identifier("product_id", "products.id", nullable=False, index=True),
            identifier("applicant_id", "user.id", nullable=False, index=True),
            sa.Column("evidence", sa.Text(), nullable=False),
            sa.Column("status", sa.String(16), nullable=False, index=True),
            sa.Column("resolution", sa.Text(), nullable=False),
            identifier("reviewed_by", "user.id", nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("reviewed_at", sa.DateTime(), nullable=True),
            sa.Column("returned_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint("status IN ('pending','rejected','upheld','returned')", name="ck_ownership_review_status"),
        )


def downgrade():
    op.drop_table("ownership_reviews")
    op.drop_table("orders")
    op.drop_table("products")
    op.drop_index("ix_found_item_claim_deadline_at", table_name="found_item")
    with op.batch_alter_table("found_item") as batch:
        batch.drop_column("claim_deadline_at")
        batch.drop_column("publicized_at")
