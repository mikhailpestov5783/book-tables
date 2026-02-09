"""admin

Revision ID: d1b8f0acd711
Revises: 0a268fa4972e
Create Date: 2026-02-06 14:10:33.345427

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from utils import get_password_hash


# revision identifiers, used by Alembic.
revision: str = 'd1b8f0acd711'
down_revision: Union[str, Sequence[str], None] = '0a268fa4972e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    password = get_password_hash("admin")
    op.execute(sa.insert(
        sa.table(
            'users',
            sa.column('email'),
            sa.column('password'),
            sa.column('role')
        )
    ).values(
        email='admin@admin.com',
        password=password,
        role='admin'
    ))


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        sa.delete(sa.table('users')).where(
            sa.column('email') == 'admin@admin.com')
    )
