"""Add weekly planning fields to User model

Revision ID: abc123def456
Revises: 06dd8acd5245
Create Date: 2025-10-24 20:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'abc123def456'
down_revision: Union[str, Sequence[str], None] = '06dd8acd5245'  # ← CORREGIDO: Apunta a la última migración
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - Add weekly planning tracking fields."""
    # Add last_planning_offer_date column (nullable for backward compatibility)
    op.add_column('users', sa.Column(
        'last_planning_offer_date',
        sa.Date(),
        nullable=True
    ))
    
    # Add weekly_planning_completed column with server_default
    # CRITICAL: server_default is required for NOT NULL columns when table has existing data
    op.add_column('users', sa.Column(
        'weekly_planning_completed',
        sa.Boolean(),
        nullable=False,
        server_default='false'
    ))


def downgrade() -> None:
    """Downgrade schema - Remove weekly planning tracking fields."""
    op.drop_column('users', 'weekly_planning_completed')
    op.drop_column('users', 'last_planning_offer_date')