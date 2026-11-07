"""add optimistic concurrency version

Revision ID: 238bb6e8d5dd
Revises: 0e3d6591070c
Create Date: 2026-10-18 09:23:56.515833

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "238bb6e8d5dd"
down_revision: str | Sequence[str] | None = "0e3d6591070c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add optimistic concurrency version to existing tables."""
    for table_name in (
        "categories",
        "organizations",
        "stores",
    ):
        op.add_column(
            table_name,
            sa.Column(
                "version",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("1"),
            ),
        )

        op.alter_column(
            table_name,
            "version",
            server_default=None,
            existing_type=sa.Integer(),
            existing_nullable=False,
        )


def downgrade() -> None:
    """Remove optimistic concurrency version columns."""
    for table_name in (
        "stores",
        "organizations",
        "categories",
    ):
        op.drop_column(table_name, "version")
