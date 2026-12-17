import os, secrets, hmac
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
DEMO=os.getenv('SPARELINK_MODE')=='demo'
if DEMO:
    import re
    broker=urlsplit(os.getenv('REDIS_URL',''))
    if not (os.getenv('DEMO_ENABLED')=='1' and os.getenv('ENVIRONMENT')=='sandbox'
            and len(os.getenv('DEMO_GATE',''))>=48 and os.getenv('STORAGE_PATH')
            and os.getenv('APP_URL')==os.getenv('ALLOWED_ORIGINS') and os.getenv('APP_URL')
            and os.getenv('MYSQL_HOST')=='127.0.0.1' and os.getenv('MYSQL_PORT')=='13387'
            and re.fullmatch('judge[a-f0-9]{20}',os.getenv('MYSQL_DATABASE',''))
            and os.getenv('MYSQL_DATABASE')==os.getenv('MYSQL_USER') and not os.getenv('DATABASE_URL')
            and broker.hostname=='127.0.0.1' and broker.port and broker.port>=20000 and broker.password
            and not any(k.startswith(('SMTP_','S3_','AWS_','CLOUDINARY_','PUSH_','GEOCODER_','ROUTER_','CELERY_')) for k in os.environ)):
        raise RuntimeError('Incomplete or unsafe demo configuration')
elif os.getenv('SPARELINK_MODE') not in ('audit','docker'):
    load_dotenv(ROOT/'.env',interpolate=False,override=False)
    load_dotenv(ROOT.parent/'.env',interpolate=False,override=False)
from datetime import datetime, timezone
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker
from redis import Redis
from fastapi import HTTPException

def env(key,default=''):
    return os.getenv(key) or default

SECRET=env('SESSION_SECRET')
ORIGIN=env('APP_URL','http://localhost:5173').rstrip('/')
ORIGINS=[s.strip().rstrip('/') for s in env('ALLOWED_ORIGINS',ORIGIN).split(',')]
if len(SECRET)<32: raise RuntimeError('Set a stable SESSION_SECRET of at least 32 characters')
if env('ENVIRONMENT')=='production':
    if SECRET.lower() in ('change-me','changeme','secret','development-secret') or not env('MYSQL_PASSWORD'):
        raise RuntimeError('Production requires a unique SESSION_SECRET and MYSQL_PASSWORD')
    if not env('APP_URL').startswith('https://') or not all(x.startswith('https://') for x in ORIGINS):
        raise RuntimeError('Production APP_URL and ALLOWED_ORIGINS require HTTPS')
    if env('STORAGE_PROVIDER','cloudinary')!='cloudinary':
        raise RuntimeError('Production STORAGE_PROVIDER must be cloudinary')
    if not all(env(k) for k in ('CLOUDINARY_CLOUD_NAME','CLOUDINARY_API_KEY','CLOUDINARY_API_SECRET')):
        raise RuntimeError('Production Cloudinary credentials are required')
    redis_url=urlsplit(env('REDIS_URL'))
    if redis_url.scheme!='rediss' or not redis_url.hostname:
        raise RuntimeError('Production REDIS_URL must be the private TLS (rediss://) service URL')
    if not all(env(k) for k in ('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','SMTP_FROM')):
        raise RuntimeError('Production SMTP_HOST, SMTP_USER, SMTP_PASSWORD and SMTP_FROM are required')
if ORIGIN not in ORIGINS or any(urlsplit(s).scheme not in ('http','https') or not urlsplit(s).hostname or urlsplit(s).path for s in ORIGINS):
    raise RuntimeError('ALLOWED_ORIGINS must include APP_URL and contain exact HTTP(S) origins')
if env('ENVIRONMENT')=='production' and any(not x.startswith('https://') for x in ORIGINS):
    raise RuntimeError('Production origins require HTTPS')
os.environ.setdefault('STORAGE_PATH',str(ROOT/'private'))
SECURE=ORIGIN.startswith('https:')
REDIS=env('REDIS_URL','redis://127.0.0.1:6380/0' if os.name=='nt' else 'redis://localhost/0')
bus=Redis.from_url(REDIS,socket_connect_timeout=3,socket_timeout=4,protocol=2)
def database_url():
    raw=env('DATABASE_URL')
    if raw:
        try:
            url=make_url(raw)
            if raw.count('@')>1 or url.drivername!='mysql+pymysql' or not all((url.database,url.host,url.username,url.password)):
                raise ValueError()
            return url
        except Exception:
            raise RuntimeError('Invalid DATABASE_URL. Clear it and set MYSQL_* separately, or supply a single encoded mysql+pymysql URL.') from None
    if not all(env(k) for k in ('MYSQL_DATABASE','MYSQL_USER','MYSQL_PASSWORD')):
        raise RuntimeError('Set MYSQL_DATABASE, MYSQL_USER and MYSQL_PASSWORD in backend/.env or the environment')
    return URL.create('mysql+pymysql',username=env('MYSQL_USER'),password=env('MYSQL_PASSWORD'),
        host=env('MYSQL_HOST','127.0.0.1'),port=int(env('MYSQL_PORT','3306')),database=env('MYSQL_DATABASE'),query={'charset':'utf8mb4'})
url=database_url()
engine=create_engine(url,pool_size=20,max_overflow=30,pool_timeout=30,pool_pre_ping=True,pool_recycle=900,isolation_level='READ COMMITTED',hide_parameters=True)
Session=sessionmaker(engine,expire_on_commit=False,autoflush=True)

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

def utc(t):
    require(t and t.tzinfo,'Supply date and time with time zone')
    return t.astimezone(timezone.utc).replace(tzinfo=None)

def digest(s):
    return hmac.digest(SECRET.encode(),s.encode(),'sha256').hex()

def token():
    return secrets.token_urlsafe(36)

def require(check,message='Access denied',code=403):
    if not check:
        raise HTTPException(code if message=='Access denied' or code!=403 else 422,message)

def db():
    with Session() as s:
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
