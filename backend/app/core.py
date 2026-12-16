import os, secrets, hmac
from datetime import datetime, timezone
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker
from redis import Redis
from fastapi import HTTPException

def env(key,default=''):
    return os.getenv(key) or default

SECRET=env('SESSION_SECRET')
ORIGIN=env('APP_URL','http://localhost:8080').rstrip('/')
ORIGINS=env('ALLOWED_ORIGINS',ORIGIN).split(',')
SECURE=ORIGIN.startswith('https:')
REDIS=env('REDIS_URL','redis://localhost/0')
bus=Redis.from_url(REDIS,socket_connect_timeout=3,socket_timeout=4)
url=env('DATABASE_URL') or URL.create('mysql+pymysql',username=env('MYSQL_USER'),password=env('MYSQL_PASSWORD'),host=env('MYSQL_HOST','mysql'),database=env('MYSQL_DATABASE'),query={'charset':'utf8mb4'})
engine=create_engine(url,pool_pre_ping=True,pool_recycle=900,isolation_level='READ COMMITTED',hide_parameters=True)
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
