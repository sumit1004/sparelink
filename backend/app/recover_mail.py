"""Requeue explicitly selected pre-delivery authentication failures, once."""
import argparse
from .access import Session, Job, Ticket, User, rows, now, env
from .delivery import connect

def eligible(s,ids):
    address=env('SMTP_USER').strip().casefold()
    if not address: raise RuntimeError('Set SMTP_USER before recovering mail')
    candidates=[]
    purposes=set()
    for id in sorted(set(ids)):
        j=rows(s,Job,Job.id==id,Job.kind=='mail').with_for_update().one_or_none()
        if not j or j.state!='failed' or not (j.error or '').startswith('SMTPAuthenticationError'):
            continue
        t=rows(s,Ticket,Ticket.id==j.ref).with_for_update().one()
        if t.state!='pending' or t.expires<=now() or t.purpose not in ('verify','reset'):
            continue
        if t.email.casefold()!=address: continue
        u=rows(s,User,User.email==address,User.suspended==False).first()
        if not u or (t.purpose=='verify' and u.verified): continue
        if t.purpose in purposes:
            raise RuntimeError('Multiple current tickets for the same purpose. Resolve manually.')
        purposes.add(t.purpose)
        candidates.append(j)
    return candidates

def recover(ids,apply=False):
    with Session.begin() as s:
        selected=[j.id for j in eligible(s,ids)]
    if not selected or not apply: return selected
    # Check the exact configured provider before changing failed jobs.
    client=connect()
    client.close()
    with Session.begin() as s:
        jobs=eligible(s,selected)
        for j in jobs:
            j.state='queued'
            j.due=now()
        return [j.id for j in jobs]

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ids',type=int,nargs='+')
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    try:
        print('Requeued' if args.apply else 'Eligible',recover(args.ids,args.apply))
    except Exception as error:
        raise SystemExit('Recovery stopped: '+type(error).__name__) from None
