import asyncio, logging, uuid
from redis.asyncio import Redis as AsyncRedis
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from .operations import *

if len(SECRET)<32 or (env('ENVIRONMENT')=='production' and not SECURE):
    raise RuntimeError('Set SESSION_SECRET (32+ characters) and use HTTPS in production')
app=FastAPI(title='SpareLink',version='1.0',docs_url='/api/docs',redoc_url=None,openapi_url='/api/openapi.json')
app.add_middleware(CORSMiddleware,allow_origins=ORIGINS,allow_credentials=True,allow_methods=['GET','POST'],allow_headers=['Content-Type','X-CSRF','X-Workspace'])
logger=logging.getLogger('sparelink')

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    return JSONResponse({'detail':' · '.join('.'.join(map(str,x['loc'][1:]))+' '+x['msg'] for x in exc.errors()[:6])},422)

@app.middleware('http')
async def guard(request:Request,call_next):
    trace=uuid.uuid4().hex
    path=request.url.path
    try:
        if request.method=='POST' and request.headers.get('origin') not in ORIGINS:
            return JSONResponse({'detail':'Invalid origin'},403)
        ip=request.headers.get('x-real-ip') if env('TRUST_PROXY')=='1' else request.client.host
        identity=path.startswith(('/api/v1/auth','/api/v1/contact')) and path!='/api/v1/auth/session'
        key='rate:'+digest(str(ip))+str(identity)+str(int(datetime.now(timezone.utc).timestamp())//60)
        count=await asyncio.to_thread(bus.incr,key)
        if count==1: await asyncio.to_thread(bus.expire,key,90)
        if count>(18 if identity else 900):
            return JSONResponse({'detail':'Rate limit reached. Try again in a minute.'},429)
        response=await call_next(request)
    except IntegrityError:
        response=JSONResponse({'detail':'Record conflicts with existing data'},409)
    except Exception as exc:
        logger.error('request=%s exception=%s',trace,type(exc).__name__)
        response=JSONResponse({'detail':'Service unavailable. Reference '+trace},503)
    response.headers.update({'X-Request-ID':trace,'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
        'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY'})
    return response

def stream_access(cookie):
    with Session() as s:
        a=authenticate(s,cookie)
        if a.bid: a.need(verified=False)
        else: a.admin()
        return a.bid or 0

@api.get('/events')
async def stream(request:Request):
    cookie=request.cookies.get('session')
    bid=await asyncio.to_thread(stream_access,cookie)
    async def events():
        async with AsyncRedis.from_url(REDIS,protocol=2) as client:
            async with client.pubsub() as pub:
                await pub.subscribe('events:'+str(bid))
                yield 'retry: 4000\ndata: connected\n\n'
                while not await request.is_disconnected():
                    msg=await pub.get_message(ignore_subscribe_messages=True,timeout=15)
                    try:
                        if await asyncio.to_thread(stream_access,cookie)!=bid: break
                    except HTTPException: break
                    yield 'data: refresh\n\n' if msg else ': keepalive\n\n'
    return StreamingResponse(events(),media_type='text/event-stream',headers={'X-Accel-Buffering':'no'})

def check_health():
    with Session() as s:
        s.execute(text('SELECT 1'))
    bus.ping()
    return {'status':'ok','mysql':'ok','redis':'ok'}

@api.get('/health')
async def health():
    try:
        return await asyncio.to_thread(check_health)
    except Exception:
        return JSONResponse({'status':'degraded'},503)

app.include_router(api)
