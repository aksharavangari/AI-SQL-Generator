import os
import importlib
from fastapi.testclient import TestClient


def make_client(tmp_path, monkeypatch):
    db = tmp_path / "users.db"
    monkeypatch.setenv("APP_DB_CWD", str(tmp_path))
    monkeypatch.setenv("SQLITE_PATH", str(db))
    # ensure no real API key
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    # reload modules
    import backend.app.config as cfg
    import backend.app.db as bdb
    import backend.app.main as main
    importlib.reload(cfg)
    importlib.reload(bdb)
    importlib.reload(main)
    return TestClient(main.app)


def auth_headers(client):
    # CSRF cookie is set; send header
    token = client.cookies.get("sqlgen_csrf")
    return {"X-CSRF-Token": token} if token else {}


def test_register_login_me_logout(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    with client:
        r = client.post("/api/auth/register", json={"username": "alice", "password": "Password123"})
        assert r.status_code == 200
        r = client.post("/api/auth/login", json={"username": "alice", "password": "Password123"})
        assert r.status_code == 200
        assert r.json()["user"]["username"] == "alice"
        r = client.get("/api/me")
        assert r.status_code == 200
        assert r.json()["user"]["username"] == "alice"
        r = client.post("/api/auth/logout", headers=auth_headers(client))
        assert r.status_code == 200
        r = client.get("/api/me")
        assert r.status_code == 401


def test_generate_requires_auth_and_csrf(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    with client:
        r = client.post("/api/generate", json={"language":"SQL","description":"x"})
        assert r.status_code in (401,403)


def test_generate_with_mocked_gemini(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    # mock call_model/generate_code
    import backend.app.routes.api as api_mod
    monkeypatch.setattr(api_mod, "generate_code", lambda *a, **k: "SELECT 1;")
    with client:
        r = client.post("/api/auth/register", json={"username": "bob", "password": "Password123"})
        assert r.status_code == 200
        r = client.post("/api/auth/login", json={"username": "bob", "password": "Password123"})
        assert r.status_code == 200
        token = client.cookies.get("sqlgen_csrf")
        r = client.post("/api/generate", json={"language":"SQL","description":"show one"}, headers={"X-CSRF-Token": token})
        assert r.status_code == 200
        assert r.json()["code"] == "SELECT 1;"

def test_csrf_required_for_mutating_endpoint(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    with client:
        client.post('/api/auth/register', json={'username':'cuser','password':'Password123'})
        client.post('/api/auth/login', json={'username':'cuser','password':'Password123'})
        # missing CSRF
        r = client.post('/api/history/clear')
        assert r.status_code == 403


def test_cross_user_history_isolation(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    monkeypatch.setenv('GEMINI_API_KEY','test-key')
    import backend.app.routes.api as api_mod
    monkeypatch.setattr(api_mod, 'generate_code', lambda *a, **k: 'SELECT 1;')
    with client:
        for u in ('user1','user2'):
            r = client.post('/api/auth/register', json={'username':u,'password':'Password123'})
            assert r.status_code == 200
        # u1 login + generate
        r = client.post('/api/auth/login', json={'username':'user1','password':'Password123'})
        assert r.status_code == 200
        token = client.cookies.get('sqlgen_csrf')
        assert token
        r = client.post('/api/generate', json={'language':'SQL','description':'show one'}, headers={'X-CSRF-Token': token})
        assert r.status_code == 200
        r = client.get('/api/history')
        assert r.status_code == 200
        assert len(r.json()['items']) == 1
        r = client.post('/api/auth/logout', headers={'X-CSRF-Token': token})
        assert r.status_code == 200
        # u2 sees no history
        client2 = make_client(tmp_path, monkeypatch)
        with client2:
            r = client2.post('/api/auth/login', json={'username':'user2','password':'Password123'})
            assert r.status_code == 200
            r = client2.get('/api/history')
            assert r.status_code == 200
            assert r.json()['items'] == []


def test_admin_endpoint_forbidden_for_normal_user(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    with client:
        client.post('/api/auth/register', json={'username':'normal','password':'Password123'})
        client.post('/api/auth/login', json={'username':'normal','password':'Password123'})
        r = client.get('/api/admin/users')
        assert r.status_code == 403

