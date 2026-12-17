"""Disposable native Windows integration stack. Never accepts an existing database."""
import contextlib, os, secrets, socket, subprocess, sys, time, tempfile
from pathlib import Path
import pymysql
from redis import Redis

ROOT=Path(__file__).resolve().parent
def wait(port,proc,timeout=90):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if proc.poll() is not None: raise RuntimeError(f'Process on {port} stopped')
        try:
            with socket.create_connection(('127.0.0.1',port),timeout=.3): return
        except OSError: time.sleep(.3)
    raise TimeoutError(port)

def main():
    from shutil import which
    mysql=which('mysqld') or r'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe'
    ports=[13386,16386,18008,15173]
    for port in ports:
        with socket.socket() as probe:
            probe.settimeout(.15)
            if probe.connect_ex(('127.0.0.1',port))==0: raise RuntimeError(f'Audit port {port} already in use')
    with tempfile.TemporaryDirectory(prefix='sparelink-audit-',ignore_cleanup_errors=True) as tmp, contextlib.ExitStack() as stack:
        data=Path(tmp)
        pw=secrets.token_hex(28)
        init=data/'initialize.sql'
        init.write_text(f"""ALTER USER 'root'@'localhost' IDENTIFIED BY '{pw}';
CREATE DATABASE sparelink_audit CHARACTER SET utf8mb4;
CREATE USER 'audit'@'127.0.0.1' IDENTIFIED BY '{pw}';
GRANT ALL ON sparelink_audit.* TO 'audit'@'127.0.0.1';
""")
        env=dict(os.environ,SPARELINK_MODE='audit',ENVIRONMENT='audit',MYSQL_HOST='127.0.0.1',MYSQL_DATABASE='sparelink_audit',MYSQL_USER='audit',MYSQL_PASSWORD=pw,MYSQL_PORT='13386',DATABASE_URL='',REDIS_URL='redis://127.0.0.1:16386/0',SESSION_SECRET=secrets.token_hex(40),STORAGE_PATH=str(data/'private'),APP_URL='http://localhost:15173',ALLOWED_ORIGINS='http://localhost:15173,http://127.0.0.1:15173',SPARELINK_API='http://127.0.0.1:18008',PYTHONUNBUFFERED='1',TRUST_PROXY='0')
        for k in list(env):
            if k.startswith(('AWS_','S3_','SMTP_','ROUTER_','PUSH_','GEOCODER_','MAP_')): env.pop(k)
        def start(*args,cwd=ROOT):
            proc=subprocess.Popen(args,cwd=cwd,env=env,stdout=sys.stdout,stderr=sys.stderr,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            def stop():
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(15)
            stack.callback(stop)
            return proc
        dbdir=data/'mysql'
        subprocess.run([mysql,'--no-defaults','--initialize-insecure','--datadir='+str(dbdir)],check=True,cwd=data)
        wait(13386,start(mysql,'--no-defaults','--datadir='+str(dbdir),'--port=13386','--no-monitor','--mysqlx=0','--bind-address=127.0.0.1','--init-file='+str(init),'--console',cwd=data))
        for _ in range(100):
            try:
                pymysql.connect(host='127.0.0.1',port=13386,user='audit',password=pw,database='sparelink_audit').close()
                break
            except pymysql.MySQLError: time.sleep(.25)
        else: raise RuntimeError('Temporary MySQL initialization failed')
        init.unlink(missing_ok=True)
        broker=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Memurai'/'memurai.exe'
        wait(16386,start(str(broker) if broker.is_file() else 'redis-server','--bind','127.0.0.1','--port','16386','--dir',tmp,'--appendonly','no',cwd=data))
        print('Isolated broker Redis API',Redis(host='127.0.0.1',port=16386,protocol=2).info('server')['redis_version'])
        def run(*args):
            subprocess.run([sys.executable,*args],check=True,env=env,cwd=ROOT)
        run('-m','alembic','upgrade','head')
        run('-m','alembic','check')
        run('-c',"""from app.access import *
assert engine.url.database=='sparelink_audit' and engine.url.port==13386
with Session.begin() as s:
    add(s,User(name='Audit administrator',email='audit-admin@example.com',password=ph.hash('isolated-fixture-only'),verified=True,admin=True))
print('Audit schema ready')""")
        def api():
            p=start(sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','18008','--no-access-log')
            wait(18008,p)
            return p
        def worker():
            return start(sys.executable,'-m','celery','-A','app.workers:celery','worker','--pool=solo','--loglevel=WARNING','--without-mingle','--without-gossip','--without-heartbeat')
        server=api()
        worker_proc=worker()
        beat=start(sys.executable,'-m','celery','-A','app.workers:celery','beat','-s',str(data/'beat'),'--loglevel=WARNING')
        front=ROOT.parent/'frontend'
        def browser_server():
            if '--browser-check' in sys.argv or '--regression' in sys.argv:
                if not (front/'dist'/'index.html').is_file(): raise RuntimeError('Build the frontend first')
                p=start(sys.executable,'-m','uvicorn','audit_browser:app','--host','127.0.0.1','--port','15173','--no-access-log')
            else:
                p=start('node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','15173','--strictPort',cwd=front)
            wait(15173,p)
            return p
        ui=browser_server()
        print('Isolated services ready',flush=True)
        if '--background-check' in sys.argv or '--browser-check' in sys.argv:
            flow=None
            if '--browser-check' in sys.argv:
                routes=ROOT/'.audit-routes'
                before=routes.stat().st_mtime_ns if routes.exists() else 0
                flow=start(sys.executable,'audit_flow.py')
                while not routes.exists() or routes.stat().st_mtime_ns==before:
                    if flow.poll() is not None: raise RuntimeError('Fixture setup failed')
                    time.sleep(1)
            else:
                run('audit_flow.py')
                run('audit_background.py')
                if '--regression' in sys.argv:
                    run('-c','from audit_more import extra; extra()')
                    run('audit_identity.py')
            if flow or '--regression' in sys.argv:
                errors=[]
                for suite in ('qa-public-auth','browser-audit','live-audit','onboarding-audit','qa-full-e2e',
                              'qa-roles-workflows','qa-responsive-visual','actions-audit','transaction-audit'):
                    # The audit clients share one loopback IP. Keep real throttling and
                    # give each suite enough space in the existing identity window.
                    redis=Redis(host='127.0.0.1',port=16386,protocol=2)
                    bucket=int(time.time())//60
                    used=sum(int(redis.get(k) or 0) for k in redis.scan_iter(match=f'rate:*True{bucket}'))
                    budget={'qa-public-auth':13,'browser-audit':3,'qa-full-e2e':8,'qa-roles-workflows':8,
                            'live-audit':6,'onboarding-audit':5}.get(suite,4)
                    general=sum(int(redis.get(k) or 0) for k in redis.scan_iter(match=f'rate:*False{bucket}'))
                    expected_reads={'browser-audit':800,'qa-responsive-visual':420,'qa-full-e2e':350}.get(suite,220)
                    if used+budget>18 or general+expected_reads>900:
                        time.sleep(max(0,60*(bucket+1)+1-time.time()))
                    if ui.poll() is not None:
                        print('Restarting stopped audit UI',ui.returncode)
                        ui=browser_server()
                    print('Running',suite,flush=True)
                    result=subprocess.run(['node',suite+'.mjs'],env=env,cwd=front)
                    print('Result',suite,result.returncode,flush=True)
                    if result.returncode: errors.append(suite)
                if flow and flow.wait()!=0: errors.append('audit_flow')
                if errors: raise RuntimeError(errors)
            return
        cmd=ROOT/'.audit-command'
        cmd.unlink(missing_ok=True)
        until=time.monotonic()+5500
        while time.monotonic()<until:
            if cmd.is_file():
                action=cmd.read_text().strip()
                cmd.unlink()
                if action=='stop': break
                if action=='restart':
                    for proc in (server,worker_proc):
                        if proc.poll() is None: proc.terminate(); proc.wait()
                    server=api()
                    worker_proc=worker()
                    print('Restarted API and worker',flush=True)
                if action=='background':
                    subprocess.run([sys.executable,'audit_background.py'],env=env,cwd=ROOT)
            time.sleep(.4)
if __name__=='__main__': main()
