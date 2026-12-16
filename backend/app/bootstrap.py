from getpass import getpass
from .access import *
from pydantic import TypeAdapter

if __name__=='__main__':
    with Session.begin() as s:
        require(len(SECRET)>=32 and not rows(s,User,User.admin==True).first(),'Bootstrap unavailable')
        email=TypeAdapter(EmailStr).validate_python(input('Administrator email: ')).lower()
        name=input('Full name: ').strip()
        require(name and not rows(s,User,User.email==email).first(),'Supply a new administrator identity')
        u=add(s,User(name=name,email=email,password=password(getpass('Password: '),getpass('Confirm: ')),verified=True,admin=True))
        log(s,None,u.id,'Administrator created',u,notify=False)
