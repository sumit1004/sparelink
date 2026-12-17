"""Single-process demo gateway. Never imports the normal application or its .env."""
import asyncio, contextlib, os, re, secrets, shutil, socket, subprocess, sys, tempfile, time
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit
import httpx, pymysql, uvicorn
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from redis import Redis
from audit_stack import wait

ROOT=Path(__file__).resolve().parent
DIST=ROOT.parent/'frontend'/'dist'
ORIGIN=os.getenv('DEMO_ORIGIN','http://127.0.0.1:8787').strip().rstrip('/').lower()
PUBLIC=os.getenv('DEMO_PUBLIC','http://localhost:5173').strip().rstrip('/').lower()
LOCAL=(ORIGIN,PUBLIC)==('http://127.0.0.1:8787','http://localhost:5173')
PORT=int(os.getenv('PORT','8787'))
HOST='127.0.0.1' if LOCAL and 'PORT' not in os.environ else '0.0.0.0'
SECURE=ORIGIN.startswith('https://')
TTL=int(os.getenv('DEMO_SECONDS','3600'))
IDLE=int(os.getenv('DEMO_IDLE','1200'))
MAX=int(os.getenv('DEMO_CAPACITY','3'))
CREATES=int(os.getenv('DEMO_STARTS','10'))
RESET=int(os.getenv('DEMO_RESETS','3'))
MYSQL=shutil.which('mysqld') or (
    r'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe'
    if os.name=='nt'
    else next((p for p in ('/usr/sbin/mysqld','/usr/bin/mysqld') if Path(p).is_file()),'mysqld'))
BROKER=(
    shutil.which('memurai') or r'C:\Program Files\Memurai\memurai.exe'
    if os.name=='nt'
    else shutil.which('redis-server') or next((p for p in ('/usr/bin/redis-server','/usr/sbin/redis-server') if Path(p).is_file()),'redis-server'))
if not (1<=PORT<=65535): raise RuntimeError('Invalid demo PORT')
if os.getenv('DEMO_ENABLED')!='1' or not (1<=MAX<=8 and 10<=IDLE<=TTL<=10800 and 1<=RESET<=10 and 1<=CREATES<=100):
    raise RuntimeError('Enable and bound the isolated sandbox explicitly')
if not LOCAL:
    if os.name=='nt' or any(not re.fullmatch(r'https://[a-z0-9.-]+',x) for x in (ORIGIN,PUBLIC)) or ORIGIN==PUBLIC:
        raise RuntimeError('Hosted mode requires Linux, Redis and distinct HTTPS hosts')
if not (DIST/'index.html').is_file() or not (DIST/'assets').is_dir():
    raise RuntimeError(f'Missing built frontend dist under {DIST}')
SAFE={k:v for k,v in os.environ.items() if k.upper() in
      ('PATH','PATHEXT','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','HOME','COMSPEC','SYSTEMDRIVE','LANG','LC_ALL','TZ')}
if os.name!='nt':
    path_parts=[p for p in SAFE.get('PATH','/usr/local/bin:/usr/bin:/bin').split(':') if p]
    for d in ('/usr/sbin','/sbin'):
        if d not in path_parts and Path(d).is_dir(): path_parts.append(d)
    SAFE['PATH']=':'.join(path_parts)
SAFE.update(PYTHONUNBUFFERED='1',PYTHONUTF8='1',PYTHONNOUSERSITE='1')
def new(): return secrets.token_urlsafe(40)

def spawn(args,cwd,env=SAFE):
    if os.name=='nt' and args[0]==sys.executable:
        args=[sys._base_executable,*args[1:]]
        env=dict(env,PYTHONPATH=str(Path(sys.prefix)/'Lib'/'site-packages'))
    return subprocess.Popen(args,cwd=cwd,env=env,stdout=sys.stdout,stderr=sys.stderr,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

def stop(p):
    if p and p.poll() is None:
        p.terminate()
        try: p.wait(6)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()

def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        n=s.getsockname()[1]
        if n<20000: raise RuntimeError('Unsafe ephemeral port')
        return n

class Database:
    def __init__(self):
        self.password=new()
        self.proc=None

    def sql(self,*commands):
        if not self.proc or self.proc.poll() is not None: raise RuntimeError('Demo MySQL stopped')
        with pymysql.connect(host='127.0.0.1',port=13387,user='root',password=self.password,connect_timeout=4) as db:
            with db.cursor() as c:
                for q in commands: c.execute(q)

    def start(self, folder):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 13387))

        mysql_tmp = folder / 'mysql-tmp'
        mysql_tmp.mkdir(mode=0o700, parents=True, exist_ok=True)

        mysql_env = dict(
            SAFE,
            TMPDIR=str(mysql_tmp),
            TEMP=str(mysql_tmp),
            TMP=str(mysql_tmp)
        )

        init = folder / 'start.sql'
        init.write_text(
            f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{self.password}';\n"
            f"CREATE USER IF NOT EXISTS 'root'@'127.0.0.1' IDENTIFIED BY '{self.password}';\n"
            f"GRANT ALL ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION;\n"
        )

        args = [
            MYSQL,
            '--no-defaults',
            '--datadir=' + str(folder / 'mysql'),
            '--tmpdir=' + str(mysql_tmp)
        ]

        subprocess.run(
            args + ['--initialize-insecure'],
            cwd=folder,
            env=mysql_env,
            check=True
        )

        extra = (
            ['--no-monitor', '--console']
            if os.name == 'nt'
            else [
                '--socket=' + str(folder / 'mysql.sock'),
                '--pid-file=' + str(folder / 'mysql.pid'),
                '--performance-schema=0',
                '--innodb-buffer-pool-size=32M',
                '--innodb-log-buffer-size=4M',
                '--max-connections=40'
            ]
        )

        self.proc = spawn(
            args + [
                '--port=13387',
                '--mysqlx=0',
                '--bind-address=127.0.0.1',
                '--skip-log-bin',
                '--init-file=' + str(init),
                *extra
            ],
            folder,
            env=mysql_env
        )

        wait(13387, self.proc)
        self.sql('SELECT 1')
        init.unlink()

mysql=Database()

class Sandbox:
    def __init__(self):
        self.name='judge'+secrets.token_hex(10)
        self.folder=Path(tempfile.mkdtemp(dir=app.state.temp))
        self.gate=new()
        self.csrf=new()
        self.owner=new()
        self.lock=asyncio.Lock()
        self.broker=self.api=None
        self.writes=self.bytes=self.readers=0
        self.resets=deque()
        self.requests=deque()
        self.started=self.last=time.monotonic()
        self.closed=False

    def provision(self):
        pwd=new()
        name=self.name
        mysql.sql(f"CREATE DATABASE {name} CHARACTER SET utf8mb4",
                  f"CREATE USER '{name}'@'127.0.0.1' IDENTIFIED BY '{pwd}'",
                  f"GRANT ALL ON {name}.* TO '{name}'@'127.0.0.1'")
        broker_port=port()
        key=secrets.token_hex(32)
        conf=self.folder/'redis.conf'
        conf.write_text(f'bind 127.0.0.1\nport {broker_port}\ndir {self.folder}\nrequirepass {key}\nmaxmemory 64mb\nsave ""\nappendonly no\n')
        self.broker=spawn([BROKER,str(conf)],self.folder)
        wait(broker_port,self.broker)
        cache=Redis(host='127.0.0.1',port=broker_port,password=key,protocol=2)
        if int(cache.info('server')['redis_version'].split('.')[0])<7: raise RuntimeError('Redis 7+ required')
        self.address=f'http://127.0.0.1:{port()}'
        env=dict(SAFE,DEMO_ENABLED='1',SPARELINK_MODE='demo',ENVIRONMENT='sandbox',DEMO_GATE=self.gate,
                 APP_URL=ORIGIN,ALLOWED_ORIGINS=ORIGIN,MYSQL_DATABASE=name,MYSQL_USER=name,MYSQL_PASSWORD=pwd,
                 MYSQL_PORT='13387',MYSQL_HOST='127.0.0.1',SESSION_SECRET=new(),MAX_UPLOAD_MB='3',
                 STORAGE_PATH=str(self.folder/'files'),REDIS_URL=f'redis://:{key}@127.0.0.1:{broker_port}/0')
        self.api=spawn([sys.executable,'-m','demo_instance',self.address.split(':')[-1]],ROOT,env)
        wait(urlsplit(self.address).port,self.api)
        self.started=self.last=time.monotonic()
        return self

    def cleanup(self):
        stop(self.api)
        stop(self.broker)
        if self.folder.exists(): shutil.rmtree(self.folder)
        if not re.fullmatch('judge[a-f0-9]{20}',self.name): raise RuntimeError('Invalid allocation')
        if mysql.proc and mysql.proc.poll() is None:
            mysql.sql(f'DROP DATABASE IF EXISTS {self.name}',f"DROP USER IF EXISTS '{self.name}'@'127.0.0.1'")

    def remaining(self):
        return min(self.started+TTL,self.last+IDLE)-time.monotonic()

    async def dispose(self):
        self.closed=True
        sessions.pop(self.owner,None)
        await asyncio.to_thread(self.cleanup)
        allocated.discard(self)

sessions={}
allocated=set()
attempts={}
async def prepare():
    box=Sandbox()
    allocated.add(box)
    try:
        return await asyncio.to_thread(box.provision)
    except Exception:
        async with box.lock: await box.dispose()
        raise

async def housekeep():
    while True:
        await asyncio.sleep(2)
        if (ROOT/'.demo-stop').is_file():
            (ROOT/'.demo-stop').unlink()
            srv=globals().get('server')
            if srv: srv.should_exit=True
            return
        for box in list(allocated):
            if box not in sessions.values() and not box.closed: continue
            if box.closed or box.remaining()<=0 or box.api.poll() is not None or box.broker.poll() is not None:
                async with box.lock:
                    if box not in allocated: continue
                    try: await box.dispose()
                    except Exception as exc: print('Retrying demo cleanup',type(exc).__name__)
        for ip,times in list(attempts.items()):
            if times[-1]<time.monotonic()-600: attempts.pop(ip,None)

@contextlib.asynccontextmanager
async def lifespan(app):
    with tempfile.TemporaryDirectory(prefix='sparelink-demo-',ignore_cleanup_errors=True) as tmp:
        app.state.temp=tmp
        try:
            mysql.start(Path(tmp))
            async with httpx.AsyncClient(trust_env=False,timeout=40) as client:
                app.state.client=client
                janitor=asyncio.create_task(housekeep())
                try: yield
                finally:
                    janitor.cancel()
                    with contextlib.suppress(asyncio.CancelledError): await janitor
        finally:
            try:
                for box in list(allocated): box.cleanup()
            finally:
                stop(mysql.proc)

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.mount('/assets',StaticFiles(directory=DIST/'assets'))
@app.middleware('http')
async def boundary(request,call_next):
    if request.method in ('GET','HEAD') and request.url.path=='/healthz':
        return await call_next(request)
    if request.method=='POST' and request.url.path.startswith('/sandbox/') and request.headers.get('content-length','0')!='0':
        return JSONResponse({'detail':'Unexpected control payload'},413)
    if request.headers.get('host')!=urlsplit(ORIGIN).netloc or (
        request.method=='POST' and request.headers.get('origin')!=ORIGIN):
        return JSONResponse({'detail':'Invalid demo origin'},403)
    try: response=await call_next(request)
    except Exception as exc:
        print('Demo request failed',type(exc).__name__)
        return JSONResponse({'detail':'Sandbox unavailable. Please retry.'},503)
    response.headers.update({'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
        'X-Content-Type-Options':'nosniff','Permissions-Policy':'camera=(), microphone=(), geolocation=()'})
    return response

@app.api_route('/healthz',methods=['GET','HEAD'])
async def healthz():
    try:
        await asyncio.to_thread(mysql.sql,'SELECT 1')
        return {'status':'ok'}
    except Exception:
        return JSONResponse({'status':'degraded'},503)

def current(request):
    box=sessions.get(request.cookies.get('demo_owner',''))
    if not box or box.closed or box.remaining()<=0: raise HTTPException(401,'Demo expired. Start another sandbox.')
    limit(box.requests,900,60)
    return box

def validate(request,box):
    if request.headers.get('x-demo-csrf')!=box.csrf: raise HTTPException(403,'Reload the demo to continue.')

def limit(times,count,seconds):
    t=time.monotonic()
    while times and times[0]<t-seconds: times.popleft()
    if len(times)>=count: raise HTTPException(429,'Demo limit reached. Please try again later.')
    times.append(t)

def cookie(response,key,value):
    response.set_cookie(key,value,httponly=True,secure=SECURE,samesite='strict',max_age=TTL)

async def forward(box,path,request,body=b'',method=None):
    if box.closed or box.remaining()<=0: raise HTTPException(401,'Session ended')
    # Only the allocated loopback address and this generation's gate can reach the private API.
    headers={'origin':ORIGIN,'x-demo-gate':box.gate,'cookie':'session='+request.cookies.get('demo_login','')}
    for key in ('content-type','x-csrf','x-workspace'):
        if key in request.headers: headers[key]=request.headers[key]
    client=app.state.client
    req=httpx.Request(method or request.method,box.address+path,headers=headers,content=body)
    return await client.send(req,stream=True)

async def activate(request,box,role):
    if not re.fullmatch('[a-z_]{2,24}',role): raise HTTPException(422,'Unknown identity')
    result=await forward(box,'/control/role/'+role,request,method='POST')
    await result.aread()
    if result.status_code!=200: raise HTTPException(result.status_code,'Identity unavailable')
    response=JSONResponse({'ready':True})
    cookie(response,'demo_login',result.cookies['session'])
    cookie(response,'demo_owner',box.owner)
    box.csrf=new()
    box.last=time.monotonic()
    sessions[box.owner]=box
    return response

async def create(request,prior=None):
    if len(allocated)>=MAX: raise HTTPException(503,'All demo workspaces are in use. Try again shortly.')
    box=await prepare()
    try:
        if prior:
            box.resets=prior.resets
            box.started=prior.started
        return await activate(request,box,'factory')
    except Exception:
        async with box.lock: await box.dispose()
        raise

def client_ip(request:Request)->str:
    if not SECURE: return request.client.host if request.client else ''
    for h in ('cf-connecting-ip','x-real-ip','true-client-ip'):
        v=(request.headers.get(h) or '').strip()
        if v: return v
    xff=(request.headers.get('x-forwarded-for') or '').strip()
    if xff: return xff.split(',')[0].strip()
    return request.client.host if request.client else ''

@app.post('/sandbox/start')
async def start(request:Request):
    if request.headers.get('x-demo-start')!='1': raise HTTPException(403)
    if request.cookies.get('demo_owner') in sessions: raise HTTPException(409,'Resume your existing demo.')
    ip=client_ip(request)
    if not ip: raise HTTPException(403)
    limit(attempts.setdefault(ip,deque()),CREATES,600)
    return await asyncio.shield(create(request))

@app.get('/sandbox/status')
async def status(request:Request):
    try: box=current(request)
    except HTTPException as exc:
        if exc.status_code!=401: raise
        return {'active':False,'public':PUBLIC}
    async with box.lock:
        result=await forward(box,'/control/status',request)
        await result.aread()
        if result.status_code!=200: raise HTTPException(503)
        return dict(result.json(),active=True,csrf=box.csrf,seconds=int(box.remaining()),public=PUBLIC)

@app.post('/sandbox/{action}')
async def control(action:str,request:Request,role:str=''):
    return await asyncio.shield(change(action,request,role))

async def change(action,request,role):
    box=current(request)
    async with box.lock:
        if current(request) is not box: raise HTTPException(401)
        validate(request,box)
        if action=='switch':
            if box.writes>=400: raise HTTPException(429,'Reset the sandbox to continue.')
            box.writes+=1
            return await activate(request,box,role)
        if action not in ('exit','reset'): raise HTTPException(404)
        if action=='reset': limit(box.resets,RESET,300)
        await box.dispose()
        if action=='reset': return await create(request,box)
        response=JSONResponse({'public':PUBLIC})
        for key in ('demo_owner','demo_login'): response.delete_cookie(key,httponly=True,secure=SECURE,samesite='strict')
        return response

@app.api_route('/api/v1/{path:path}',methods=['GET','POST'])
async def api(path:str,request:Request):
    box=current(request)
    if not re.fullmatch(r'[A-Za-z0-9_ /-]+',path): raise HTTPException(404)
    body=bytearray()
    async for chunk in request.stream():
        if len(body)+len(chunk)>3300000: raise HTTPException(413,'Use files up to 3 MB')
        body.extend(chunk)
    async with box.lock:
        if path=='events' and box.readers>=6: raise HTTPException(429)
        if request.method=='POST':
            if box.writes>=400 or box.bytes+len(body)>16000000:
                raise HTTPException(429,'Demo quota reached. Reset to continue.')
            box.writes+=1
            box.bytes+=len(body)
        if box.closed or box.remaining()<=0: raise HTTPException(401,'Session ended')
        box.last=time.monotonic()
        result=await forward(box,'/api/v1/'+path+'?'+request.url.query,request,bytes(body))
    async def stream():
        if path=='events': box.readers+=1
        try:
            async for data in result.aiter_bytes():
                if box.closed: break
                yield data
        except httpx.TransportError:
            if not box.closed: raise
        finally:
            if path=='events': box.readers-=1
            await asyncio.shield(result.aclose())
    response=StreamingResponse(stream(),status_code=result.status_code,headers={k:v for k,v in result.headers.items()
        if k in ('content-type','content-disposition','content-security-policy','x-accel-buffering')})
    if 'session' in result.cookies: cookie(response,'demo_login',result.cookies['session'])
    if 'set-cookie' in result.headers and 'session' not in result.cookies:
        response.delete_cookie('demo_login',httponly=True,secure=SECURE,samesite='strict')
    return response

@app.get('/sample-bearing.pdf')
def sample():
    return FileResponse(DIST/'sample-bearing.pdf',media_type='application/pdf')

@app.get('/{path:path}')
def index(path:str):
    if path.startswith(('api/','sandbox/','control/')): raise HTTPException(404)
    html=(DIST/'index.html').read_text(encoding='utf8')
    return HTMLResponse(html.replace('<head>','<head><meta name="sparelink-sandbox" content="isolated">'),
        headers={'Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})

if __name__=='__main__':
    server=uvicorn.Server(uvicorn.Config(app,host=HOST,port=PORT,access_log=False,proxy_headers=SECURE,
        forwarded_allow_ips='*' if SECURE else '127.0.0.1'))
    server.run()
