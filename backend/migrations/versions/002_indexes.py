"""Add composite lookup indexes for documents, messages, events, offers, and targets."""
from alembic import op
from sqlalchemy import inspect

revision = '002'
down_revision = '001'

INDEXES = [
    ('target_supplier_state', 'sourcing_targets', ['supplier', 'state', 'id']),
    ('offer_request_avail', 'supplier_responses', ['request', 'availability']),
    ('attachment_lookup', 'attachments', ['entity', 'ref', 'version']),
    ('message_target_id', 'messages', ['target', 'id']),
    ('event_business_notify', 'domain_events', ['business', 'notify', 'id']),
    ('event_business_request', 'domain_events', ['business', 'request', 'id']),
]

def upgrade():
    bind = op.get_bind()
    insp = inspect(bind)
    for name, table, cols in INDEXES:
        existing = {ix['name'] for ix in insp.get_indexes(table)}
        if name not in existing:
            op.create_index(name, table, cols)

def downgrade():
    bind = op.get_bind()
    insp = inspect(bind)
    for name, table, _ in reversed(INDEXES):
        existing = {ix['name'] for ix in insp.get_indexes(table)}
        if name in existing:
            op.drop_index(name, table_name=table)
