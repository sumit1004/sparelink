"""Initial MySQL schema. No tenant or identity rows."""
from alembic import op
from app.schema_v1 import Base

revision='001'
down_revision=None

def upgrade():
    Base.metadata.create_all(op.get_bind())

def downgrade():
    raise RuntimeError('Restore a database backup to reverse the initial migration')
