"""Native development supervisor. Launch from backend with python -m app.native."""
import os
import socket
import sys
import subprocess
import time
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryFile

_venv_py=Path(__file__).resolve().parents[1]/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
if __name__=='__main__' and _venv_py.exists() and Path(sys.prefix).resolve()!=_venv_py.parents[1].resolve():
    try: raise SystemExit(subprocess.call([str(_venv_py),*(['-u'] if not sys.stdout.isatty() else []),'-m','app.native',*sys.argv[1:]]))
    except KeyboardInterrupt: raise SystemExit(130)

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text
from .core import ROOT, engine, env, bus, Session

def preflight():
    expected=ScriptDirectory.from_config(Config(str(ROOT/'alembic.ini'))).get_current_head()
    try:
        with Session() as s:
            revision=s.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            if revision!=expected: raise RuntimeError()
    except Exception:
        raise SystemExit(f'Check MySQL connectivity, application credentials and alembic current. Expected revision {expected}.') from None
    try:
        bus.ping()
        version=bus.info('server')['redis_version']
        if int(version.split('.')[0])<5:
            raise SystemExit('Legacy Redis cannot reliably run current Kombu tasks. Set REDIS_URL to the modern Memurai service.')
        print('Native services using Redis API',version,'on port',bus.connection_pool.connection_kwargs.get('port'))
    except Exception:
        raise SystemExit('Redis unavailable. Check REDIS_URL and the Windows Redis service.') from None
    if env('STORAGE_PROVIDER','local')=='local':
        try:
            root=Path(env('STORAGE_PATH'))
            root.mkdir(exist_ok=True,parents=True)
            with TemporaryFile(dir=root) as check: check.write(b'local storage preflight')
        except OSError:
            raise SystemExit('STORAGE_PATH must point to a writable private directory.') from None

def main():
    if os.name!='nt' or env('SPARELINK_MODE') in ('docker','audit'):
        raise SystemExit('Use this supervisor only for native Windows development.')
    import msvcrt
    with ExitStack() as stack:
        lock=stack.enter_context((ROOT/'.native.lock').open('a+b'))
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            raise SystemExit('A native supervisor is already running in this checkout.') from None
        preflight()
        with socket.socket() as probe:
            if probe.connect_ex(('127.0.0.1',8000))==0:
                raise SystemExit('Port 8000 already has a listener. Stop the existing API before starting the complete stack.')
        if bus.exists('sparelink:schedule-heartbeat'):
            raise SystemExit('Recent scheduler activity detected. Stop the previous scheduler and allow 75 seconds for its heartbeat to expire.')
        def launch(*args):
            p=subprocess.Popen([sys.executable,'-m',*args],cwd=ROOT)
            def close():
                if p.poll() is None:
                    p.terminate()
                    p.wait(timeout=15)
            stack.callback(close)
            return p
        services={
            'API':launch('uvicorn','app.main:app','--host','127.0.0.1','--port','8000','--no-access-log'),
            'worker':launch('celery','-A','app.workers:celery','worker','--pool=solo','--without-mingle','--without-gossip','--without-heartbeat','--loglevel=WARNING'),
            'scheduler':launch('celery','-A','app.workers:celery','beat','-s','celerybeat-schedule','--loglevel=WARNING')
        }
        try:
            while True:
                for name,p in services.items():
                    if p.poll() is not None: raise SystemExit(f'{name} exited. Stopping sibling processes.')
                time.sleep(2)
        except KeyboardInterrupt:
            print('Stopping native services.')
if __name__=='__main__': main()
