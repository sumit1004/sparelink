from pathlib import Path
from fastapi import UploadFile
from fastapi.responses import StreamingResponse
from pydantic import ValidationError
import json, csv, io, cloudinary, cloudinary.uploader, cloudinary.utils, httpx
from sqlalchemy import insert as sql_insert
from .business import *

_s3_client=None
def _s3():
    global _s3_client
    if _s3_client is None:
        try:
            import boto3
            from botocore.config import Config
        except ImportError as exc:
            raise RuntimeError('Legacy S3 files require the optional boto3 package') from exc
        _s3_client=boto3.client('s3',endpoint_url=env('S3_ENDPOINT') or None,config=Config(connect_timeout=5,read_timeout=20,retries={'max_attempts':2}))
    return _s3_client

def storage(key,mode,body=None,provider=None,overwrite=False):
    provider=provider or env('STORAGE_PROVIDER','local')
    if provider=='cloudinary':
        if not all(env(k) for k in ('CLOUDINARY_CLOUD_NAME','CLOUDINARY_API_KEY','CLOUDINARY_API_SECRET')):
            raise RuntimeError('Cloudinary credentials are required for cloudinary storage')
        cloudinary.config(cloud_name=env('CLOUDINARY_CLOUD_NAME'),api_key=env('CLOUDINARY_API_KEY'),
                          api_secret=env('CLOUDINARY_API_SECRET'),secure=True)
        public_id=env('CLOUDINARY_FOLDER','sparelink')+'/'+key
        if mode=='put':
            result=cloudinary.uploader.upload(body,public_id=public_id,resource_type='raw',
                type='authenticated',overwrite=overwrite,unique_filename=False,timeout=20)
            return result
        if mode=='get':
            url=cloudinary.utils.private_download_url(public_id,'',
                resource_type='raw',type='authenticated',expires_at=int(now().timestamp())+int(env('SIGNED_DOWNLOAD_SECONDS','120')))
            response=httpx.get(url,timeout=25,follow_redirects=False)
            if response.status_code==404: raise FileNotFoundError(key)
            response.raise_for_status()
            return io.BytesIO(response.content)
        cloudinary.uploader.destroy(public_id,
            resource_type='raw',type='authenticated',invalidate=True,timeout=20)
        return
    if provider not in ('local','s3'):
        raise RuntimeError('STORAGE_PROVIDER must be local, cloudinary or s3')
    if provider=='s3':
        if not env('S3_BUCKET'): raise RuntimeError('S3_BUCKET is required for legacy S3 storage')
        client=_s3()
        args=dict(Bucket=env('S3_BUCKET'),Key=key)
        try:
            if mode=='get': return client.get_object(**args)['Body']
            if mode=='put': return client.put_object(**args,Body=body)
            return client.delete_object(**args)
        except Exception as exc:
            from botocore.exceptions import ClientError
            if not isinstance(exc,ClientError): raise
            if mode=='get' and exc.response.get('Error',{}).get('Code') in ('NoSuchKey','404','NotFound'):
                raise FileNotFoundError(key) from None
            raise
    path=Path(env('STORAGE_PATH','private'))/key
    if mode=='get': return path.open('rb')
    if mode=='put':
        path.parent.mkdir(parents=True,exist_ok=True)
        return path.write_bytes(body)
    path.unlink(missing_ok=True)

@api.post('/evidence')
def upload(file:UploadFile,a=Auth):
    a.need(verified=False)
    limit=int(env('MAX_UPLOAD_MB','12'))*1048576
    body=file.file.read(limit+1)
    require(0<len(body)<=limit,'Invalid file size')
    mime=next((v for k,v in [(b'%PDF-','application/pdf'),(b'\xff\xd8\xff','image/jpeg'),(b'\x89PNG\r\n\x1a\n','image/png')] if body.startswith(k)),None)
    require(mime and mime==file.content_type,'Only JPEG, PNG and PDF are supported')
    name=Path(file.filename or 'document').name[:240]
    require(not any(ord(c)<32 for c in name),'Invalid filename')
    path=token()
    provider=env('STORAGE_PROVIDER','local')
    d=add(a.s,Document(business=a.bid,actor=a.uid,name=name,path=path,mime=mime,
        provider=provider,size=len(body)))
    try:
        result=storage(path,'put',body,provider=provider)
        if isinstance(result,dict):
            d.asset_id=result.get('asset_id')
            d.public_id=result.get('public_id')
            d.resource_type=result.get('resource_type')
            d.delivery_type=result.get('type')
    except Exception:
        a.s.delete(d)
        raise HTTPException(503,'File storage is unavailable') from None
    return dict(id=d.id)

def bind(a,files,obj,version=1):
    if not files: return
    for id in files:
        d=a.own(Document,id,True)
        require(d.actor==a.uid and not d.entity and not d.deleted,'Upload unavailable')
        d.entity=obj.__tablename__
        d.ref=obj.id
        d.version=version
    a.s.flush()

def docs(s,obj,version=None):
    q=rows(s,Document,Document.entity==obj.__tablename__,Document.ref==obj.id,Document.deleted==False)
    if version: q=q.filter(Document.version==version)
    return [view(d) for d in q]

def docs_map(s,model,refs,version=None):
    ids=list({i for i in refs if i})
    out={i:[] for i in ids}
    if not ids: return out
    q=rows(s,Document,Document.entity==model.__tablename__,Document.ref.in_(ids),Document.deleted==False)
    if version: q=q.filter(Document.version==version)
    for d in q: out.setdefault(d.ref,[]).append(view(d))
    return out

def live_access(s,r,t,links=None,supplier_biz=None):
    if t.state=='revoked' or r.version!=t.version: return False
    if r.business==t.supplier: return True
    all_links=links if links is not None else linked(s,r.business).all()
    rel=[x for x in all_links if t.supplier in (x.buyer,x.supplier)]
    if any(x.state=='blocked' for x in rel): return False
    if t.pool=='local': return True
    approved=[x for x in rel if x.buyer==r.business and x.state=='approved']
    if t.pool=='approved': return any(x.kind=='vendor' for x in approved)
    sup=supplier_biz or get(s,Business,t.supplier)
    return (t.pool=='peer' and r.details['peer_authorized'] and
        sup.profile.get('peers') and any(x.kind=='peer' and x.share for x in approved))

def target_access(a,t):
    a.need()
    r=get(a.s,Incident,t.request)
    require(a.bid==r.business or (a.bid==t.supplier and live_access(a.s,r,t) and a.permissions.intersection({'sell','stock','manage'})))
    return r

def reservation_access(a,r):
    a.need()
    require(a.bid==r.buyer or (a.bid==r.supplier and a.permissions.intersection({'sell','stock','manage'})))

@api.get('/evidence/{id}')
def download(id:int,a=Auth):
    d=get(a.s,Document,id)
    require(d.entity and not d.deleted)
    if d.entity==Business.__tablename__:
        if not a.user.admin:
            a.need('manage',verified=False)
            require(d.ref==a.bid)
    elif d.entity==Message.__tablename__:
        target_access(a,get(a.s,Target,get(a.s,Message,d.ref).target))
    elif d.entity==Incident.__tablename__:
        a.need()
        if a.bid!=d.business:
            t=rows(a.s,Target,Target.request==d.ref,Target.version==d.version,Target.supplier==a.bid).first()
            require(t)
            target_access(a,t)
    elif d.entity==Offer.__tablename__:
        target_access(a,get(a.s,Target,get(a.s,Offer,d.ref).target))
    elif d.entity==Reservation.__tablename__:
        reservation_access(a,get(a.s,Reservation,d.ref))
        require(d.version!=2 or a.bid==d.business)
    else:
        a.need()
        require(a.bid==d.business)
    try: stream=storage(d.path,'get',provider=d.provider)
    except FileNotFoundError: raise HTTPException(404,'Attachment file unavailable')
    def chunks():
        try:
            while part:=stream.read(65536): yield part
        finally: stream.close()
    return StreamingResponse(chunks(),media_type=d.mime,headers={'Content-Disposition':'inline; filename="attachment.'+d.mime.split('/')[1]+'"','Content-Security-Policy':"default-src 'none'; sandbox"})

class Files(Input):
    files:list[int]=Field(default=[],max_length=15)

@api.post('/businesses/documents')
def documents(p:Files,a=Auth):
    a.need('manage',verified=False)
    bind(a,p.files,a.biz)
    a.event('Business documents attached',a.biz,notify=a.biz.state=='verified')

class Equipment(Files):
    name:Name
    manufacturer:Name
    model:Name
    serial:str=Field('',max_length=160)
    criticality:Literal['standard','high','critical']
    location:int

def loc(a,id):
    x=a.own(Location,id)
    require(not x.archived,'Location archived')
    return x

@api.post('/machines')
def equipment(p:Equipment,id:int=0,a=Auth):
    a.need('maintain')
    loc(a,p.location)
    values=p.model_dump(exclude={'files'})
    m=a.own(Machine,id,True) if id else add(a.s,Machine(business=a.bid,**values))
    require(not m.archived)
    for k,v in values.items(): setattr(m,k,v)
    bind(a,p.files,m)
    a.event('Machine saved',m)
    return m

class Spec(Input):
    value:str|float|bool|int|None
    unit:str=Field('',max_length=50)

class Identity(Input):
    category:int
    manufacturer:Name
    number:Name
    specs:dict[str,Spec]={}

@api.post('/parts')
def part(p:Identity,machine:int,a=Auth):
    a.need('maintain')
    require(not a.own(Machine,machine).archived and not get(a.s,Category,p.category).archived)
    x=add(a.s,Part(business=a.bid,machine=machine,**p.model_dump()))
    a.event('Part associated',x)

@api.get('/parts')
def parts(a=Auth):
    a.need()
    return rows(a.s,Part,Part.business==a.bid,Part.archived==False).all()

@api.get('/machines')
def machines(a=Auth):
    a.need()
    return rows(a.s,Machine,Machine.business==a.bid,Machine.archived==False).all()

@api.get('/machines/{id}')
def machine(id:int,a=Auth):
    a.need()
    m=a.own(Machine,id)
    history=rows(a.s,Incident,Incident.machine==id,Incident.business==a.bid).all()
    return dict(**view(m),files=docs(a.s,m),parts=rows(a.s,Part,Part.machine==id,Part.archived==False).all(),
        history=[dict(**view(r),minutes=round(((r.restored or now())-r.occurred).total_seconds()/60) if r.state not in ('cancelled','draft') else None) for r in history])

Condition=Literal['new','used','refurbished']
Qty=Annotated[int,Field(ge=1,le=100000000)]
class Item(Identity,Files):
    quantity:int=Field(ge=0,le=100000000)
    location:int
    bin:str=Field('',max_length=140)
    condition:Condition
    visibility:Literal['private','approved','peer','network']='private'

def movement(s,x,actor,delta,held,reason):
    x.quantity+=delta
    x.reserved+=held
    require(x.quantity>=x.reserved>=0 and x.quantity<=100000000,'Insufficient free stock or invalid quantity',409)
    add(s,Movement(stock=x.id,actor=actor,delta=delta,held=held,reason=reason))

def record_item(a,p,id=0):
    loc(a,p.location)
    require(not get(a.s,Category,p.category).archived,'Category archived')
    identity=p.model_dump(include={'manufacturer','category','number','specs'})
    if id:
        x=a.own(Stock,id,True)
        require(not x.archived and not x.reserved,'Release existing allocations before editing')
        part=a.own(Part,x.part)
        if any(getattr(part,k)!=v for k,v in identity.items()) or p.condition!=x.condition or x.location!=p.location:
            require(not rows(a.s,Offer,Offer.stock==id,Offer.availability.in_(['available','unconfirmed'])).first(),'Withdraw current offers before changing identity or location')
        for k,v in identity.items(): setattr(part,k,v)
    else:
        part=add(a.s,Part(business=a.bid,**identity))
        x=add(a.s,Stock(business=a.bid,part=part.id,quantity=0,location=p.location,condition=p.condition))
    for k in ('location','bin','condition','visibility'): setattr(x,k,getattr(p,k))
    x.confirmed=None
    movement(a.s,x,a.uid,p.quantity-x.quantity,0,'Listing saved')
    bind(a,p.files,x)
    a.event('Inventory saved',x,notify=False)
    return x

@api.post('/inventory')
def inventory_save(p:Item,id:int=0,a=Auth):
    a.need('stock')
    return record_item(a,p,id)

@api.post('/inventory/imports')
def inventory_import(file:UploadFile,a=Auth):
    a.need('stock')
    raw=file.file.read(5000001)
    require(len(raw)<=5000000,'CSV exceeds 5 MB')
    active_locs={l.id for l in rows(a.s,Location,Location.business==a.bid,Location.archived==False)}
    active_cats={c.id for c in rows(a.s,Category,Category.archived==False)}
    errors=[]
    valid=[]
    try:
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),strict=True)
        for i,line in enumerate(reader,2):
            require(i<=5001,'Limit imports to 5000 rows')
            try:
                if None in line: raise ValueError('Unexpected extra columns')
                line['specs']=json.loads(line.get('specs') or '{}')
                p=Item(**{k:v for k,v in line.items() if v!='' and k!='files' and k})
                require(p.location in active_locs,'Access denied')
                require(p.category in active_cats,'Category archived')
                valid.append(p)
            except (ValidationError,ValueError,HTTPException) as e:
                errors.append(dict(row=i,error='; '.join(str(x['loc'])+' '+x['msg'] for x in e.errors()) if isinstance(e,ValidationError) else getattr(e,'detail','Invalid JSON')))
    except (UnicodeError,csv.Error):
        raise HTTPException(422,'Invalid UTF-8 CSV')
    count=len(valid)
    require(count or errors,'Include a header and at least one row')
    for start in range(0,count,500):
        batch=valid[start:start+500]
        parts_batch=[Part(business=a.bid,**p.model_dump(include={'manufacturer','category','number','specs'})) for p in batch]
        a.s.add_all(parts_batch)
        a.s.flush()
        stocks_batch=[Stock(business=a.bid,part=pt.id,quantity=p.quantity,reserved=0,location=p.location,bin=p.bin,condition=p.condition,visibility=p.visibility) for p,pt in zip(batch,parts_batch)]
        a.s.add_all(stocks_batch)
        a.s.flush()
        ts=now()
        a.s.execute(sql_insert(Movement),[dict(stock=st.id,actor=a.uid,delta=p.quantity,held=0,reason='Listing saved',created=ts,updated=ts) for p,st in zip(batch,stocks_batch)])
        a.s.execute(sql_insert(Event),[dict(business=a.bid,actor=a.uid,action='Inventory saved',entity=Stock.__tablename__,ref=st.id,info={},sent=False,notify=False,created=ts,updated=ts) for st in stocks_batch])
    return add(a.s,Import(business=a.bid,actor=a.uid,count=count,errors=errors))

_STOCK_COLS=tuple(k for k in Stock.__table__.columns.keys() if k not in ('password','secret','path','payload','key'))
_PART_COLS=('category','manufacturer','number','specs')

def listing(s,x,part=None):
    p=part or get(s,Part,x.part)
    return dict(**{k:getattr(x,k) for k in _STOCK_COLS},**{k:getattr(p,k) for k in _PART_COLS},available=x.quantity-x.reserved,
        status='unavailable' if x.quantity<=x.reserved else 'confirmed' if x.confirmed else 'unconfirmed')

@api.get('/inventory')
def inventory(a=Auth):
    a.need('stock','buy','maintain','sell','review')
    items=a.s.query(Stock,Part).join(Part,Stock.part==Part.id).filter(Stock.business==a.bid,Stock.archived==False).all()
    return [listing(a.s,x,p) for x,p in items]

@api.get('/inventory/{id}')
def stock(id:int,a=Auth):
    a.need()
    x=a.own(Stock,id)
    return dict(**listing(a.s,x),files=docs(a.s,x),movements=rows(a.s,Movement,Movement.stock==id).order_by(Movement.id.desc()).all(),
        reservations=rows(a.s,Reservation).join(Offer).filter(Offer.stock==id).all())

class Adjustment(Input):
    delta:int
    reason:Name

@api.post('/inventory/{id}/adjust')
def adjust(id:int,p:Adjustment,a=Auth):
    a.need('stock')
    x=a.own(Stock,id,True)
    require(not x.archived)
    movement(a.s,x,a.uid,p.delta,0,p.reason)
    x.confirmed=now() if p.delta==0 else None
    a.event('Inventory adjusted' if p.delta else 'Stock confirmed',x,info=p.model_dump())
    for rid, in rows(a.s,Offer,Offer.stock==id).with_entities(Offer.request).distinct():
        job(a.s,'assess',rid,'adjust:'+str(id)+':'+str(x.updated)+':'+str(rid))

@api.post('/{kind}/{id}/archive')
def archive(kind:Literal['inventory','machines','parts'],id:int,a=Auth):
    a.need('stock' if kind=='inventory' else 'maintain')
    x=a.own({'inventory':Stock,'machines':Machine,'parts':Part}[kind],id,True)
    if kind=='inventory':
        require(not x.reserved and not rows(a.s,Offer,Offer.stock==id,Offer.availability.in_(['available','unconfirmed'])).first(),'Release reservations and withdraw offers first')
        a.own(Part,x.part).archived=True
    if kind=='parts': require(x.machine)
    if kind=='machines':
        require(not rows(a.s,Incident,Incident.machine==id,Incident.state.notin_(['closed','cancelled','restored'])).first(),'Machine has open incidents')
    x.archived=True
    a.event('Record archived',x)
