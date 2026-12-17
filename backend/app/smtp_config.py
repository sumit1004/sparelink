"""Local-only Gmail app password setup. Never receive credentials through CLI arguments."""
import os
import re
import smtplib
import ssl
import tempfile
import tkinter as tk
from tkinter import ttk
from dotenv import dotenv_values
from .core import ROOT

def setup():
    path=ROOT/'.env'
    settings=dotenv_values(path,interpolate=False)
    if settings.get('SMTP_HOST')!='smtp.gmail.com' or not settings.get('SMTP_USER'):
        raise SystemExit('Configure Gmail SMTP host and username in backend/.env first.')
    win=tk.Tk()
    win.title('SpareLink | Local email setup')
    win.attributes('-topmost',True)
    win.geometry('525x280')
    win.minsize(500,270)
    box=ttk.Frame(win,padding=20)
    box.pack(fill='both',expand=True)
    ttk.Label(box,text='Gmail App Password',font=('Segoe UI',15,'bold')).pack(anchor='w')
    ttk.Label(box,text='Use a new 16-character Google App Password for the SMTP_USER in backend/.env. Do not enter your regular account password.',wraplength=460).pack(anchor='w',pady=8)
    field=ttk.Entry(box,show='•',font=('Segoe UI',13))
    field.pack(fill='x')
    status=ttk.Label(box,text='Checks Gmail over TLS before saving locally. No email is sent here.',wraplength=455)
    status.pack(anchor='w',pady=8)
    actions=ttk.Frame(box)
    actions.pack(fill='x')
    def verify(event=None):
        password=''.join(field.get().split())
        if not re.fullmatch('[a-zA-Z0-9]{16}',password):
            status.config(text='Enter the 16 characters from Google App Passwords.')
            return
        button.state(['disabled'])
        status.config(text='Checking the configured account with Gmail…')
        win.update_idletasks()
        try:
            port=int(settings.get('SMTP_PORT') or 587)
            ctx=ssl.create_default_context()
            host='smtp.gmail.com'
            client=smtplib.SMTP_SSL(host,port,context=ctx,timeout=15) if port==465 else smtplib.SMTP(host,port,timeout=15)
            try:
                if port!=465: client.starttls(context=ctx)
                client.ehlo()
                client.user=settings['SMTP_USER'].strip()
                client.password=password
                client.auth('PLAIN',client.auth_plain)
            finally: client.close()
            if dotenv_values(path,interpolate=False).get('SMTP_USER')!=settings['SMTP_USER']:
                raise ValueError()
            content=path.read_text(encoding='utf-8-sig')
            content,count=re.subn(r'(?m)^SMTP_PASSWORD=.*$', 'SMTP_PASSWORD='+password,content)
            if count!=1: raise ValueError()
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,prefix='.env.',delete=False) as tmp:
                tmp.write(content)
            try: os.replace(tmp.name,path)
            finally:
                if os.path.exists(tmp.name): os.unlink(tmp.name)
            field.delete(0,'end')
            print('Gmail authentication accepted, saved to backend/.env',flush=True)
            status.config(text='Gmail accepted the password. Saved locally. This window will close.')
            win.after(2000,win.destroy)
            return
        except smtplib.SMTPAuthenticationError:
            status.config(text='Gmail declined the password. Check the selected Google account and use a newly generated App Password.')
        except Exception as exc:
            status.config(text='No credential saved. Check the connection or .env file. '+type(exc).__name__)
        finally:
            field.delete(0,'end')
        button.state(['!disabled'])
    button=ttk.Button(actions,text='Verify and save locally',command=verify)
    button.pack(side='right')
    ttk.Button(actions,text='Cancel',command=win.destroy).pack(side='left')
    win.bind('<Return>',verify)
    field.focus_force()
    win.mainloop()

if __name__=='__main__': setup()
