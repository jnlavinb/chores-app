"""Make chore is_recurrent non-nullable

Revision ID: 84de5d6edb3e
Revises: 09167e944b34
Create Date: 2025-09-04 05:16:41.123456

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '84de5d6edb3e' # Asegúrate de que este ID coincida con el tuyo
down_revision: Union[str, Sequence[str], None] = '09167e944b34' # El ID de la revisión anterior
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ### Paso 1: Actualizar todos los valores NULL existentes a False ###
    op.execute('UPDATE chores SET is_recurrent = FALSE WHERE is_recurrent IS NULL')

    # ### Paso 2: Ahora que no hay NULLs, aplicar la restricción NOT NULL ###
    op.alter_column('chores', 'is_recurrent',
               existing_type=sa.BOOLEAN(),
               nullable=False,
               server_default=sa.text('false'))


def downgrade() -> None:
    # ### Para revertir, simplemente hacemos la columna nulable de nuevo ###
    op.alter_column('chores', 'is_recurrent',
               existing_type=sa.BOOLEAN(),
               nullable=True,
               server_default=None)