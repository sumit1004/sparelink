"""Local fixture-only background job inspection."""
from app.workers import *
from pathlib import Path
if Path('.audit-identity').exists():
    Path('.audit-identity').unlink()
    from audit_identity import verify_identity
    verify_identity()
assert engine.url.port==13386 and engine.url.database=='sparelink_audit'
assert REDIS=='redis://127.0.0.1:16386/0'
if Path('.audit-more').exists():
    Path('.audit-more').unlink()
    from audit_more import extra
    extra()
with Session() as s:
    print('Jobs',s.query(Job.kind,Job.state,Job.error,func.count()).group_by(Job.kind,Job.state,Job.error).all())
    print('Unsent',rows(s,Event,Event.sent==False).count(),'queue depth',bus.llen('sparelink:celery'))
    print('Registered tasks', [k for k in celery.tasks if not k.startswith('celery.')])
    print('Recent task execution',bool(bus.get('sparelink:outbox-heartbeat')),bool(bus.get('sparelink:schedule-heartbeat')))
