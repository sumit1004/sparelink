"""SMTP transport. A lost final reply must never cause an automatic resend."""
import smtplib
import ssl
from email.message import EmailMessage
from .core import DEMO, digest, env

class DeliveryUncertain(Exception):
    """The receiver may already have accepted this message."""

def connect():
    if DEMO: raise RuntimeError('External delivery is disabled')
    host=env('SMTP_HOST').strip()
    port=int(env('SMTP_PORT','587'))
    if not host or not env('SMTP_FROM'):
        raise RuntimeError('SMTP_HOST and SMTP_FROM are required')
    context=ssl.create_default_context()
    if port==465:
        client=smtplib.SMTP_SSL(host,port,timeout=15,context=context)
    else:
        client=smtplib.SMTP(host,port,timeout=15)
    try:
        if port!=465:
            client.starttls(context=context)
        client.ehlo()
        user=env('SMTP_USER').strip()
        if user:
            password=env('SMTP_PASSWORD')
            if host.lower()=='smtp.gmail.com':
                password=''.join(password.split())
                # Preserve Gmail's actual response. Python login() can retry
                # another mechanism after a rejection and mask the first reply.
                client.user=user
                client.password=password
                client.auth('PLAIN',client.auth_plain)
            else:
                client.login(user,password)
        return client
    except Exception:
        client.close()
        raise

def email(to,subject,text,key):
    msg=EmailMessage()
    msg['From']=env('SMTP_FROM')
    msg['To']=to
    msg['Subject']='SpareLink · '+subject
    msg['Message-ID']='<'+digest(key)+'@sparelink.local>'
    msg.set_content(text)
    client=connect()
    try:
        try:
            rejected=client.send_message(msg)
        except (OSError,smtplib.SMTPServerDisconnected) as error:
            if isinstance(error,(smtplib.SMTPResponseException,smtplib.SMTPRecipientsRefused)):
                raise
            raise DeliveryUncertain() from error
        if rejected:
            raise smtplib.SMTPRecipientsRefused(rejected)
    finally:
        # A successful DATA response is the delivery boundary. No retry
        # should be caused by a transport error during shutdown.
        try: client.close()
        except OSError: pass

def failure_label(exc):
    code=getattr(exc,'smtp_code',None)
    return type(exc).__name__+(f' ({code})' if isinstance(code,int) else '')
