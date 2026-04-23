"""initial sqlite schema"""

from alembic import op
import sqlalchemy as sa


revision = "20260419_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tg_user_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tg_user_id", sa.BigInteger(), nullable=False),
        sa.Column("first_name", sa.Text(), nullable=True),
        sa.Column("last_name", sa.Text(), nullable=True),
        sa.Column("username", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("lastupdated", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tg_user_versions_tg_user_id", "tg_user_versions", ["tg_user_id"])
    op.create_index(
        "uq_tg_user_versions_tg_user_id_active",
        "tg_user_versions",
        ["tg_user_id"],
        unique=True,
        sqlite_where=sa.text("active = 1"),
    )

    op.create_table(
        "cached_posts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("x_post_id", sa.Text(), nullable=False),
        sa.Column("original_url", sa.Text(), nullable=False),
        sa.Column("normalized_url", sa.Text(), nullable=False),
        sa.Column("author_handle", sa.Text(), nullable=True),
        sa.Column("author_name", sa.Text(), nullable=True),
        sa.Column("post_text", sa.Text(), nullable=True),
        sa.Column("media_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("cache_kind", sa.Text(), nullable=False, server_default=sa.text("'unknown'")),
        sa.Column("caption_mode", sa.Text(), nullable=False, server_default=sa.text("'none'")),
        sa.Column("cache_chat_id", sa.BigInteger(), nullable=True),
        sa.Column("cache_message_ids", sa.Text(), nullable=True),
        sa.Column("cache_first_message_id", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'processing'")),
        sa.Column("extractor_name", sa.Text(), nullable=True),
        sa.Column("error_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("x_post_id", name="uq_cached_posts_x_post_id"),
    )

    op.create_table(
        "request_log",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tg_user_id", sa.BigInteger(), nullable=False),
        sa.Column("tg_user_version_id", sa.Integer(), sa.ForeignKey("tg_user_versions.id"), nullable=True),
        sa.Column("requester_chat_id", sa.BigInteger(), nullable=False),
        sa.Column("requester_message_id", sa.BigInteger(), nullable=True),
        sa.Column("raw_url", sa.Text(), nullable=False),
        sa.Column("normalized_url", sa.Text(), nullable=True),
        sa.Column("x_post_id", sa.Text(), nullable=True),
        sa.Column("cached_post_id", sa.Integer(), sa.ForeignKey("cached_posts.id"), nullable=True),
        sa.Column("cache_chat_id", sa.BigInteger(), nullable=True),
        sa.Column("cache_message_ids", sa.Text(), nullable=True),
        sa.Column("served_from_cache", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'processing'")),
        sa.Column("error_text", sa.Text(), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("request_log")
    op.drop_table("cached_posts")
    op.drop_index("uq_tg_user_versions_tg_user_id_active", table_name="tg_user_versions")
    op.drop_index("ix_tg_user_versions_tg_user_id", table_name="tg_user_versions")
    op.drop_table("tg_user_versions")

