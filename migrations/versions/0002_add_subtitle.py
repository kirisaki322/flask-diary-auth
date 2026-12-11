"""Добавить необязательный подзаголовок к записям."""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("notes", sa.Column("subtitle", sa.String(180), nullable=True))


def downgrade():
    op.drop_column("notes", "subtitle")
