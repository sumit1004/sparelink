"""Record attachment storage provider and Cloudinary asset metadata."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
import os

revision='003'
down_revision='002'
branch_labels=None
depends_on=None

COLUMNS=(
    ('provider', lambda: sa.Column('provider',sa.String(24),nullable=False,server_default='local')),
    ('asset_id', lambda: sa.Column('asset_id',sa.String(160),nullable=True)),
    ('public_id', lambda: sa.Column('public_id',sa.String(255),nullable=True)),
    ('resource_type', lambda: sa.Column('resource_type',sa.String(24),nullable=True)),
    ('delivery_type', lambda: sa.Column('delivery_type',sa.String(24),nullable=True)),
    ('size', lambda: sa.Column('size',sa.Integer(),nullable=True)),
    ('deleted', lambda: sa.Column('deleted',sa.Boolean(),nullable=False,server_default=sa.false())),
)

def upgrade():
    bind=op.get_bind()
    existing={c['name'] for c in inspect(bind).get_columns('attachments')}
    missing=[factory() for name,factory in COLUMNS if name not in existing]
    if missing:
        with op.batch_alter_table('attachments') as batch:
            for col in missing: batch.add_column(col)
    if os.getenv('S3_BUCKET') and 'provider' not in existing:
        op.execute(sa.text("UPDATE attachments SET provider='s3'"))

def downgrade():
    bind=op.get_bind()
    existing={c['name'] for c in inspect(bind).get_columns('attachments')}
    present=[name for name,_ in reversed(COLUMNS) if name in existing]
    if present:
        with op.batch_alter_table('attachments') as batch:
            for name in present: batch.drop_column(name)
