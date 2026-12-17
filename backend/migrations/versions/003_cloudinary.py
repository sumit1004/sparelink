"""Record attachment storage provider and Cloudinary asset metadata."""
from alembic import op
import sqlalchemy as sa
import os

revision='003'
down_revision='002'
branch_labels=None
depends_on=None

def upgrade():
    with op.batch_alter_table('attachments') as batch:
        batch.add_column(sa.Column('provider',sa.String(24),nullable=False,server_default='local'))
        batch.add_column(sa.Column('asset_id',sa.String(160),nullable=True))
        batch.add_column(sa.Column('public_id',sa.String(255),nullable=True))
        batch.add_column(sa.Column('resource_type',sa.String(24),nullable=True))
        batch.add_column(sa.Column('delivery_type',sa.String(24),nullable=True))
        batch.add_column(sa.Column('size',sa.Integer(),nullable=True))
        batch.add_column(sa.Column('deleted',sa.Boolean(),nullable=False,server_default=sa.false()))
    if os.getenv('S3_BUCKET'):
        op.execute(sa.text("UPDATE attachments SET provider='s3'"))

def downgrade():
    with op.batch_alter_table('attachments') as batch:
        for name in ('deleted','size','delivery_type','resource_type','public_id','asset_id','provider'):
            batch.drop_column(name)
