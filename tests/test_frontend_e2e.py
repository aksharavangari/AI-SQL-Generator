import os, subprocess, time, socket, signal, uuid
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def _free_port():
    s = socket.socket(); s.bind(('127.0.0.1',0)); p=s.getsockname()[1]; s.close(); return p


def _wait_http(url, timeout=30):
    import urllib.request
    end = time.time()+timeout
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(0.5)
    return False


@pytest.fixture(scope='module')
def react_app(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('fe')
    db = tmp/'users.db'
    backend_port = _free_port()
    front_port = _free_port()
    env = os.environ.copy()
    env['APP_DB_CWD'] = str(tmp)
    env['SQLITE_PATH'] = str(db)
    env.pop('GEMINI_API_KEY', None)
    backend = subprocess.Popen([str(ROOT/'.venv/bin/python'), '-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', str(backend_port)], cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert _wait_http(f'http://127.0.0.1:{backend_port}/api/health', 30)
    # config must live inside frontend project so vite can resolve deps
    cfg = ROOT/'frontend'/f'.tmp-vite.{uuid.uuid4().hex}.mjs'
    cfg.write_text(
        "import { defineConfig } from 'vite'\n"
        "import react from '@vitejs/plugin-react'\n"
        "import tailwindcss from '@tailwindcss/vite'\n"
        "export default defineConfig({\n"
        "  plugins: [react(), tailwindcss()],\n"
        f"  server: {{ port: {front_port}, strictPort: true, host: '127.0.0.1', proxy: {{ '/api': 'http://127.0.0.1:{backend_port}' }} }},\n"
        "})\n"
    )
    frontend = subprocess.Popen(['npm','run','dev','--','--host','127.0.0.1','--port',str(front_port),'--config',str(cfg)], cwd=str(ROOT/'frontend'), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if not _wait_http(f'http://127.0.0.1:{front_port}', 60):
        out = ''
        try: out = (frontend.stdout.read() or '')[-2000:]
        except Exception: pass
        for p in (frontend, backend):
            try: p.send_signal(signal.SIGTERM)
            except Exception: pass
        try: cfg.unlink(missing_ok=True)
        except Exception: pass
        pytest.skip(f'Vite dev server did not start: {out[:500]}')
    yield {'front': f'http://127.0.0.1:{front_port}', 'backend': f'http://127.0.0.1:{backend_port}', 'tmp': tmp}
    for p in (frontend, backend):
        try: p.send_signal(signal.SIGTERM)
        except Exception: pass
    for p in (frontend, backend):
        try: p.wait(timeout=5)
        except Exception:
            try: p.kill()
            except Exception: pass
    try: cfg.unlink(missing_ok=True)
    except Exception: pass


@pytest.mark.e2e
def test_react_login_register_dashboard(react_app):
    base = react_app['front']
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        context = browser.new_context(viewport={'width':1440,'height':900})
        page = context.new_page()
        page.goto(base + '/register', wait_until='networkidle', timeout=30000)
        page.locator('#username').fill('e2euser')
        page.locator('#password').fill('Password123')
        page.get_by_role('button', name='Create account').click()
        page.wait_for_timeout(1500)
        page.goto(base + '/login', wait_until='networkidle')
        page.locator('#username').fill('e2euser')
        page.locator('#password').fill('Password123')
        page.get_by_role('button', name='Sign in').click()
        page.wait_for_timeout(1500)
        assert 'Developer tools' in page.content() or 'Dashboard' in page.content()
        page.goto(base + '/generator', wait_until='networkidle')
        page.wait_for_timeout(1000)
        assert page.get_by_text('Code Generator').first.is_visible()
        # theme persistence
        page.goto(base + '/settings', wait_until='networkidle')
        page.get_by_role('button', name='Dark').click()
        page.wait_for_timeout(800)
        assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == 'dark'
        page.get_by_role('button', name='Sign out').click()
        page.wait_for_timeout(1000)
        assert page.evaluate("() => document.documentElement.getAttribute('data-theme')") == 'dark'
        browser.close()
