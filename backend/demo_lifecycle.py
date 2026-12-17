"""Execute with the gateway stopped. Uses the real ephemeral database, child processes and clock."""
import os, time, subprocess, sys
from pathlib import Path
from fastapi.testclient import TestClient

if __name__=='__main__':
    clean={k:v for k,v in os.environ.items() if k!='DEMO_ENABLED'}
    assert subprocess.run([sys.executable,'-c','import demo_server'],env=clean,stderr=subprocess.DEVNULL).returncode!=0
    assert subprocess.run([sys.executable,'-c','import app.core'],env=dict(clean,SPARELINK_MODE='demo'),stderr=subprocess.DEVNULL).returncode!=0
    os.environ.update(DEMO_ENABLED='1',DEMO_IDLE='10',DEMO_SECONDS='30',DEMO_CAPACITY='1',DEMO_STARTS='2',DEMO_RESETS='1')
    import demo_server as gateway
    assert not gateway.SECURE
    with TestClient(gateway.app,base_url=gateway.ORIGIN,headers={'origin':gateway.ORIGIN,'x-demo-start':'1'}) as c:
        assert c.post('/sandbox/start').status_code==200
        box=next(iter(gateway.allocated))
        temp=Path(gateway.app.state.temp)
        appdir=temp/'mysql'/box.name
        assert appdir.is_dir()
        print('Seed schema bytes',sum(p.stat().st_size for p in appdir.iterdir() if p.is_file()))
        with gateway.pymysql.connect(host='127.0.0.1',port=13387,user='root',password=gateway.mysql.password) as db:
            with db.cursor() as cur:
                cur.execute('SHOW GRANTS FOR %s@%s',(box.name,'127.0.0.1'))
                grants=[g[0] for g in cur.fetchall()]
                assert all('USAGE' in g or box.name+'.' in g.replace(chr(96),'') for g in grants)
        c.cookies.clear()
        assert c.post('/sandbox/start').status_code==503
        assert c.post('/sandbox/start').status_code==429
        c.cookies.set('demo_owner',box.owner)
        for _ in range(25):
            time.sleep(1)
            if not gateway.allocated: break
        assert not gateway.sessions and not gateway.allocated
        assert not c.get('/sandbox/status').json()['active']
        assert c.post('/sandbox/reset',headers={'x-demo-csrf':box.csrf}).status_code==401
        assert not appdir.exists() and not box.folder.exists()
        assert box.api.poll() is not None and box.broker.poll() is not None
        print('Fail-closed config, capacity, rate limit, expiry, revocation and cleanup passed')
    assert not temp.exists()
