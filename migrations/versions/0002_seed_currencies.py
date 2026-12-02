"""seed base currencies

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-02 12:20:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None

currencies = sa.table(
    'currencies',
    sa.column('code', sa.String),
    sa.column('rate', sa.Numeric),
)

# rate - вартість 1 одиниці валюти в базовій валюті UAH
SEED = [
    {'code': 'UAH', 'rate': 1},
    {'code': 'USD', 'rate': 41.5},
    {'code': 'EUR', 'rate': 45.0},
]


def upgrade():
    op.bulk_insert(currencies, SEED)


def downgrade():
    codes = [row['code'] for row in SEED]
    op.execute(currencies.delete().where(currencies.c.code.in_(codes)))
