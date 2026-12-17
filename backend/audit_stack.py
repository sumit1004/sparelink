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
        wait(15173,start('node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','15173','--strictPort',cwd=front))
        print('Isolated services ready',flush=True)
        if '--background-check' in sys.argv:
            run('audit_flow.py')
            run('audit_background.py')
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
