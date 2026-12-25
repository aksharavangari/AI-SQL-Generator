import os, subprocess, time, importlib, shutil
import pytest
from fastapi.testclient import TestClient


def _docker():
    return shutil.which('docker') or shutil.which('podman')


@pytest.mark.skipif(not _docker(), reason='docker/podman not available')
def test_fastapi_against_real_postgres(tmp_path, monkeypatch):
    docker = _docker()
    name = f'sqlgen_pg_pytest_{os.getpid()}'
    port = 55434
    # start disposable postgres
    subprocess.run([docker,'rm','-f',name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = subprocess.run([docker,'run','-d','--rm','--name',name,'-e','POSTGRES_PASSWORD=testpass','-e','POSTGRES_USER=testuser','-e','POSTGRES_DB=testdb','-p',f'{port}:5432','postgres:16-alpine'], capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip(f'could not start postgres: {r.stderr[-200:]}')
    try:
        # wait ready
        ready=False
        for _ in range(30):
            rr = subprocess.run([docker,'exec',name,'pg_isready','-U','testuser','-d','testdb'], capture_output=True, text=True)
            if rr.returncode == 0:
                ready=True; break
            time.sleep(1)
        assert ready, 'postgres not ready'
        monkeypatch.setenv('DATABASE_URL', f'postgresql://testuser:testpass@127.0.0.1:{port}/testdb')
        monkeypatch.setenv('APP_DB_CWD', str(tmp_path))
        monkeypatch.delenv('GEMINI_API_KEY', raising=False)
        monkeypatch.setenv('GENERATION_DAILY_LIMIT','2')
        import backend.app.config as cfg
        import backend.app.db as bdb
        import backend.app.main as main
        import sqlgen.config as scfg
        importlib.reload(scfg)
        importlib.reload(cfg)
        importlib.reload(bdb)
        importlib.reload(main)
        client = TestClient(main.app)
        with client:
            # register/login
            r = client.post('/api/auth/register', json={'username':'pguser1','password':'Password123'})
            assert r.status_code == 200
            r = client.post('/api/auth/login', json={'username':'pguser1','password':'Password123'})
            assert r.status_code == 200
            token = client.cookies.get('sqlgen_csrf')
            assert token
            # me
            r = client.get('/api/me')
            assert r.status_code == 200
            assert r.json()['user']['username'] == 'pguser1'
            # settings
            r = client.post('/api/settings', json={'theme':'dark'}, headers={'X-CSRF-Token':token})
            assert r.status_code == 200
            r = client.get('/api/me')
            assert r.json()['user']['settings']['theme'] == 'dark'
            # favourite
            r = client.post('/api/favourites', json={'title':'t','language':'SQL','code':'SELECT 1','prompt':'p'}, headers={'X-CSRF-Token':token})
            assert r.status_code == 200
            r = client.get('/api/favourites')
            assert len(r.json()['items']) == 1
            # history isolation (second user)
            client.post('/api/auth/logout', headers={'X-CSRF-Token':token})
            client.post('/api/auth/register', json={'username':'pguser2','password':'Password123'})
            client.post('/api/auth/login', json={'username':'pguser2','password':'Password123'})
            r = client.get('/api/favourites')
            assert r.status_code == 200
            assert r.json()['items'] == []
    finally:
        subprocess.run([docker,'rm','-f',name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
