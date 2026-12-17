"""Version one relational model. Immutable revisions retain original engineering inputs."""
from sqlalchemy import (Column as C,Integer as I, String as S, Boolean as B, DateTime as D,
    JSON,Numeric,Text,ForeignKey,UniqueConstraint as Unique,CheckConstraint as Check,Index,MetaData,Table,event)
from sqlalchemy.orm import DeclarativeBase
from .core import now

class Base(DeclarativeBase):
    metadata=MetaData()
    id=C(I,primary_key=True)
    created=C(D,default=now,index=True,nullable=False)
    updated=C(D,default=now,onupdate=now,nullable=False)

@event.listens_for(Table,'after_parent_attach')
def options(table,metadata):
    table.dialect_options['mysql']['engine']='InnoDB'
    table.dialect_options['mysql']['charset']='utf8mb4'

def fk(name,optional=False):
    return C(I,ForeignKey(name+'.id'),nullable=optional,index=True)
def label(size=180):
    return C(S(size),nullable=False,index=True)
def status(value):
    return C(S(64),default=value,index=True,nullable=False)
def data():
    return C(JSON,default=dict,nullable=False)
def flag():
    return C(B,default=False,nullable=False)
def org():
    return fk('businesses')
def req():
    return fk('breakdown_requests')

class User(Base):
    __tablename__='users'
    name=label()
    email=C(S(254),unique=True,nullable=False)
    phone=C(S(40))
    password=C(S(255),nullable=False)
    admin=flag()
    verified=flag()
    suspended=flag()
    preferences=data()

class Business(Base):
    __tablename__='businesses'
    name=label()
    kind=label(30)
    country=label()
    city=label()
    state=status('draft')
    profile=data()
    policies=data()
    submitted=C(D)

class Membership(Base):
    __tablename__='business_memberships'
    business=org()
    user=fk('users')
    roles=data()
    state=status('active')
    __table_args__=(Unique('business','user'),)

class Login(Base):
    __tablename__='user_sessions'
    user=fk('users')
    business=fk('businesses',True)
    secret=C(S(64),unique=True)
    expires=C(D,nullable=False)
    revoked=flag()

class Ticket(Base):
    __tablename__='identity_tokens_and_invitations'
    email=label(254)
    business=fk('businesses',True)
    purpose=label(30)
    roles=data()
    secret=C(S(64),unique=True)
    expires=C(D)
    state=status('pending')

class Location(Base):
    __tablename__='business_locations'
    business=org()
    name=label()
    address=C(Text)
    lat=C(Numeric(10,7))
    lon=C(Numeric(10,7))
    visible=flag()
    archived=flag()

class Category(Base):
    __tablename__='part_categories'
    name=C(S(150),unique=True)
    rules=data()
    version=C(I,default=1)
    archived=flag()

class Specialty(Base):
    __tablename__='supplier_categories'
    business=org()
    category=fk('part_categories')
    __table_args__=(Unique('business','category'),)

class Link(Base):
    __tablename__='business_relationships'
    buyer=org()
    supplier=org()
    kind=label(24)
    state=status('pending')
    share=flag()
    __table_args__=(Unique('buyer','supplier','kind'),Check('buyer<>supplier'),)

class Machine(Base):
    __tablename__='machines'
    business=org()
    location=fk('business_locations')
    name=label()
    manufacturer=label()
    model=label()
    serial=C(S(180))
    criticality=label(30)
    archived=flag()
    __table_args__=(Unique('business','name'),)

class Part(Base):
    __tablename__='parts'
    business=org()
    manufacturer=label()
    number=label()
    category=fk('part_categories')
    specs=data()
    machine=fk('machines',True)
    archived=flag()

class Stock(Base):
    __tablename__='inventory_listings'
    business=org()
    location=fk('business_locations')
    part=fk('parts')
    bin=C(S(140))
    condition=label(40)
    quantity=C(I,nullable=False)
    reserved=C(I,default=0,nullable=False)
    visibility=status('private')
    confirmed=C(D)
    archived=flag()
    __table_args__=(Check('quantity>=reserved AND reserved>=0'),)

class Movement(Base):
    __tablename__='inventory_movements'
    stock=fk('inventory_listings')
    actor=fk('users',True)
    delta=C(I)
    held=C(I)
    reason=C(Text)

class Import(Base):
    __tablename__='inventory_imports'
    business=org()
    actor=fk('users')
    errors=data()
    count=C(I)

class Incident(Base):
    __tablename__='breakdown_requests'
    business=org()
    owner=fk('users')
    machine=fk('machines')
    location=fk('business_locations')
    category=fk('part_categories')
    title=label()
    urgency=label(40)
    severity=label(40)
    occurred=C(D)
    deadline=C(D,index=True)
    restored=C(D)
    state=status('draft')
    version=C(I,default=1)
    details=data()
    policy=data()
    stages=data()
    next_run=C(D,index=True)
    key=label(80)
    __table_args__=(Unique('business','key'),)

class Target(Base):
    __tablename__='sourcing_targets'
    request=req()
    supplier=org()
    version=C(I)
    pool=label(40)
    deadline=C(D,index=True)
    state=status('sent')
    reason=C(Text)
    candidates=data()
    __table_args__=(Unique('request','version','supplier'),Index('target_supplier_state','supplier','state','id'),)

class Offer(Base):
    __tablename__='supplier_responses'
    target=fk('sourcing_targets')
    request=req()
    supplier=org()
    stock=fk('inventory_listings',True)
    location=fk('business_locations')
    category=fk('part_categories')
    quantity=C(I)
    price=C(Numeric(18,4))
    currency=C(S(3))
    ready=C(D)
    eta=C(D)
    expires=C(D,index=True)
    confirmation=C(D,index=True)
    confirmed=C(D)
    version=C(I,default=1)
    details=data()
    availability=status('unconfirmed')
    evidence=status('not submitted')
    technical=status('pending')
    assessment=data()
    ranking=data()
    reviewer=fk('users',True)
    decision=C(Text)
    assessed_version=C(I)
    first_eligible=C(D)
    __table_args__=(Check('quantity>0'),Index('offer_request_avail','request','availability'),)

class Reservation(Base):
    __tablename__='reservations'
    request=req()
    offer=fk('supplier_responses')
    buyer=org()
    supplier=org()
    quantity=C(I)
    terms=data()
    state=status('pending')
    expires=C(D,index=True)
    accepted=C(D)
    fulfillment=status('awaiting preparation')
    handover=C(D)
    received=C(D)
    inspection=data()
    held=flag()
    restoration=status('pending')
    __table_args__=(Check('quantity>0'),)

class Revision(Base):
    __tablename__='record_versions'
    business=fk('businesses',True)
    actor=fk('users',True)
    entity=label(50)
    ref=C(I,index=True)
    version=C(I)
    snapshot=data()
    __table_args__=(Index('revision_lookup','entity','ref','version'),)

class Document(Base):
    __tablename__='attachments'
    business=org()
    actor=fk('users')
    path=C(S(96),unique=True)
    name=C(S(255))
    mime=C(S(80))
    provider=C(S(24),default='local',nullable=False)
    asset_id=C(S(160))
    public_id=C(S(255))
    resource_type=C(S(24))
    delivery_type=C(S(24))
    size=C(I)
    deleted=C(B,default=False,nullable=False)
    entity=C(S(40),index=True)
    ref=C(I,index=True)
    version=C(I)
    __table_args__=(Index('attachment_lookup','entity','ref','version'),)

class Message(Base):
    __tablename__='messages'
    target=fk('sourcing_targets')
    actor=fk('users')
    business=org()
    body=C(Text)
    __table_args__=(Index('message_target_id','target','id'),)

class Read(Base):
    __tablename__='read_receipts'
    user=fk('users')
    entity=label(30)
    ref=C(I,index=True)
    __table_args__=(Unique('user','entity','ref'),)

class Event(Base):
    __tablename__='domain_events'
    business=fk('businesses',True)
    actor=fk('users',True)
    request=fk('breakdown_requests',True)
    action=label()
    entity=label(50)
    ref=C(I,index=True)
    info=data()
    sent=flag()
    notify=flag()
    __table_args__=(Index('event_outbox','sent','id'),Index('event_business_notify','business','notify','id'),Index('event_business_request','business','request','id'),)

class Job(Base):
    __tablename__='scheduled_jobs'
    kind=label(50)
    ref=C(I,index=True)
    key=C(S(150),unique=True)
    payload=data()
    state=status('queued')
    due=C(D,index=True)
    attempts=C(I,default=0)
    error=C(S(120))

class Case(Base):
    __tablename__='support_cases'
    business=fk('businesses',True)
    request=fk('breakdown_requests',True)
    contact=data()
    category=label()
    message=C(Text)
    state=status('open')
    assigned=fk('users',True)
    notes=C(Text)
    resolution=C(Text)

class Setting(Base):
    __tablename__='application_settings'
    name=C(S(120),unique=True)
    value=data()
    version=C(I,default=1)

class Content(Base):
    __tablename__='public_content'
    kind=label(40)
    title=label()
    body=C(Text)
    published=flag()
