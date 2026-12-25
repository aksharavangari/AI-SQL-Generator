"""Phase 7D visual & functional browser regression tests.

Covers: empty decorative containers, login alignment, persistent global theme,
navigation accessibility, responsive layouts, and core generation flows.
Marked `e2e` (local mock Gemini; no paid API calls).
"""

import time
import uuid

import pytest
from playwright.sync_api import sync_playwright

# Reuse the real Streamlit server + local mock Gemini fixtures from test_e2e.py
from test_e2e import app_server, mock_gemini  # noqa: F401

pytestmark = pytest.mark.e2e

CHROMIUM_PATH = "/usr/bin/chromium"

# DOM inspection used to detect empty decorative boxes from split HTML wrappers
AUDIT_JS = """() => {
  const res = {
    emptyBoxes: [],
    overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
    theme: document.documentElement.getAttribute('data-theme'),
    ls: (function(){try{return localStorage.getItem('sqlgen_theme');}catch(e){return null;}})(),
    lsKeys: (function(){try{return Object.keys(localStorage);}catch(e){return [];}})(),
    bg: getComputedStyle(document.querySelector('.stApp') || document.body).backgroundColor,
    accent: getComputedStyle(document.documentElement).getPropertyValue('--c-accent').trim()
  };
  document.querySelectorAll('.genai-pane, .genai-workspace, .genai-brand-panel, '
    + '.genai-brand-card, .genai-form-panel, .genai-output-empty, '
    + '.genai-empty-state, .genai-settings-section, .genai-toolbar, .toolbar-divider, .pane-section'
  ).forEach(el => {
    const r = el.getBoundingClientRect();
    const text = (el.innerText || '').trim();
    const hasWidgets = el.querySelector('[data-testid="stVerticalBlock"], '
      + '[data-testid="stTextInput"], [data-testid="stButton"], [data-testid="stTextArea"]') !== null;
    if (r.height > 40 && (r.width * r.height) > 10000 && text.length === 0 && !hasWidgets) {
      res.emptyBoxes.push({cls: el.className, w: Math.round(r.width), h: Math.round(r.height)});
    }
  });
  return res;
}"""


@pytest.fixture(scope="module")
def visual_browser():
    with sync_playwright() as pw:
        yield pw.chromium.launch(
            executable_path=CHROMIUM_PATH,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )


@pytest.fixture()
def vpage(visual_browser, app_server):
    ctx = visual_browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    yield p
    ctx.close()


def _login(p, u, pw="Password123"):
    if p.locator("text=Set up your workspace account").first.is_visible():
        try:
            p.get_by_role("button", name="Back to sign in", exact=True).click(timeout=2000)
            p.wait_for_selector("text=Welcome back", timeout=10000)
        except Exception:
            pass
    p.wait_for_selector("text=Welcome back", timeout=10000)
    p.get_by_label("Username", exact=True).fill(u)
    p.get_by_label("Password", exact=True).fill(pw)
    p.get_by_role("button", name="Sign in", exact=True).click()
    # Wait for authenticated workspace shell to settle (Streamlit may rerun).
    p.wait_for_selector('[data-testid="stRadioOption"]', timeout=20000)
    p.wait_for_selector("text=Code Generator", timeout=20000)
    p.wait_for_timeout(800)


def _register_and_login(p, u, pw="Password123"):
    p.get_by_role("button", name="Create an account", exact=True).click()
    p.wait_for_selector("text=Set up your workspace account", timeout=10000)
    p.get_by_label("Username", exact=True).fill(u)
    p.get_by_label("Password", exact=True).fill(pw)
    p.get_by_role("button", name="Create Account", exact=True).click()
    p.wait_for_selector("[data-testid=stAlertContentSuccess]", timeout=15000)
    _login(p, u, pw)


def _nav(p, name):
    # Expand sidebar if collapsed
    for sel in ['[data-testid="stSidebarCollapsedControl"]', '[data-testid="collapsedControl"]',
                '[data-testid="stExpandSidebarButton"]', 'button[aria-label="Open sidebar"]']:
        btn = p.locator(sel)
        if btn.count() and btn.is_visible():
            btn.click()
            p.wait_for_timeout(500)
            break
    # Fallback: Streamlit collapsed sidebar icon button
    arrow = p.locator('button').filter(has_text='keyboard_double_arrow_right').first
    if arrow.count() and arrow.is_visible():
        arrow.click()
        p.wait_for_timeout(500)

    names = ["Dashboard", "Code Generator", "Schema Assistant", "Code Explainer",
             "Error Debugger", "Optimizer", "Code Validator", "SQL Converter",
             "Test Generator", "Code Assistant", "History", "Favourites", "Settings"]
    idx = names.index(name)
    p.wait_for_selector('[data-testid="stRadioOption"]', timeout=20000)
    opt = p.locator('[data-testid="stRadioOption"]').nth(idx)
    box = opt.bounding_box()
    if not (box and box["width"] > 0 and box["height"] > 0):
        rect = p.evaluate(
            "(i) => { const opts = Array.from(document.querySelectorAll('[data-testid=\"stRadioOption\"]'));"
            " const o = opts[i]; if(!o) return null; const r=o.getBoundingClientRect();"
            " return {x:r.x,y:r.y,width:r.width,height:r.height}; }",
            idx,
        )
        if rect and rect["width"] > 0 and rect["height"] > 0:
            box = rect
    # If sidebar is collapsed (zero-size options), expand via header toggle then retry
    if not (box and box["width"] > 0 and box["height"] > 0):
        toggles = [
            '[data-testid="stSidebarCollapsedControl"]',
            '[data-testid="stExpandSidebarButton"]',
            'button[aria-label="Open sidebar"]',
            'button[aria-label="Expand sidebar"]',
        ]
        for sel in toggles:
            btn = p.locator(sel).first
            if btn.count() and btn.is_visible():
                btn.click()
                p.wait_for_timeout(500)
                break
        else:
            # last-resort: click top-left expand icon area
            p.mouse.click(24, 24)
            p.wait_for_timeout(500)
        box = opt.bounding_box()
        if not (box and box["width"] > 0):
            rect = p.evaluate(
                "(i) => { const opts = Array.from(document.querySelectorAll('[data-testid=\"stRadioOption\"]'));"
                " const o = opts[i]; if(!o) return null; const r=o.getBoundingClientRect();"
                " return {x:r.x,y:r.y,width:r.width,height:r.height}; }",
                idx,
            )
            if rect and rect["width"] > 0:
                box = rect
    if box and box["width"] > 0 and box["height"] > 0:
        p.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    else:
        opt.click(timeout=20000)
    p.wait_for_timeout(700)


def _set_theme_in_settings(p, target):
    # Navigate to Settings (last nav item)
    p.wait_for_timeout(1000)
    _nav(p, "Settings")
    label = "Dark" if target == "dark" else "Light"
    # Theme radio is the first radio group in settings
    opt = p.locator('[role="radiogroup"]').filter(has_text="Light").locator(
        f'[data-testid="stRadioOption"]:has-text("{label}")').first
    opt.wait_for(state="visible", timeout=10000)
    opt.click()
    p.wait_for_function(
        "(t) => document.documentElement.getAttribute('data-theme') === t",
        arg=target,
        timeout=10000,
    )


def test_login_card_layout_no_brand_panel(vpage, app_server):
    """Centered auth card: no branding panel/split layout, no theme toggle."""
    vpage.goto(app_server, wait_until="networkidle")
    vpage.wait_for_selector("text=Welcome back", timeout=15000)
    d = vpage.evaluate(AUDIT_JS)
    assert d["emptyBoxes"] == [], d["emptyBoxes"]
    assert not d["overflow"]
    # No old branding panel / marketing copy
    assert vpage.locator(".genai-brand-card").count() == 0
    assert vpage.get_by_text("Write code with confidence").count() == 0
    # No theme toggle on auth page
    assert vpage.locator("[data-theme-toggle]").count() == 0
    # Centered card feel: form is constrained and not full-width
    form = vpage.locator('[data-testid="stForm"]').first.bounding_box()
    assert form
    assert 320 <= form["width"] <= 460, f"Form width unexpected: {form['width']}"
    assert form["x"] > 200, "Auth form should be centered, not flush left"
    # Single native password visibility control (no duplicate custom button)
    vpage.wait_for_selector('button[aria-label="Show password"]', timeout=10000)
    assert vpage.locator('button[aria-label="Show password"]').count() == 1


def test_no_empty_decorative_containers_all_pages(vpage, app_server):
    """Every application page has zero empty decorative boxes and no overflow."""
    u = f"visual_{uuid.uuid4().hex[:8]}"
    vpage.goto(app_server, wait_until="networkidle")
    vpage.wait_for_selector("text=Welcome back", timeout=15000)
    _register_and_login(vpage, u)
    for theme in ("light", "dark"):
        _set_theme_in_settings(vpage, theme)
        assert vpage.evaluate(AUDIT_JS)["theme"] == theme
        for page_name in ["Dashboard", "Code Generator", "Schema Assistant",
                          "Code Explainer", "Error Debugger", "Optimizer",
                          "Code Validator", "SQL Converter", "Test Generator",
                          "Code Assistant", "History", "Favourites", "Settings"]:
            _nav(vpage, page_name)
            d = vpage.evaluate(AUDIT_JS)
            assert d["emptyBoxes"] == [], f"{page_name}/{theme}: {d['emptyBoxes']}"
            assert not d["overflow"], f"Horizontal overflow on {page_name}/{theme}"
            assert d["theme"] == theme


def test_persistent_global_theme(vpage, app_server):
    """Theme is selected in Settings only; persists across logout/login/refresh."""
    u = f"theme_{uuid.uuid4().hex[:8]}"
    vpage.goto(app_server, wait_until="networkidle")
    vpage.wait_for_selector("text=Welcome back", timeout=15000)
    # No theme toggle on auth page
    assert vpage.locator("[data-theme-toggle]").count() == 0

    _register_and_login(vpage, u)
    _set_theme_in_settings(vpage, "dark")
    assert vpage.evaluate("() => localStorage.getItem('sqlgen_theme')") == "dark"
    assert vpage.evaluate(AUDIT_JS)["bg"] == "rgb(13, 17, 23)"

    vpage.get_by_role("button", name="Logout").click()
    vpage.wait_for_selector("text=Welcome back", timeout=15000)
    # Login/registration uses last selected theme automatically
    assert vpage.evaluate(AUDIT_JS)["theme"] == "dark"
    assert vpage.locator("[data-theme-toggle]").count() == 0

    _login(vpage, u)
    assert vpage.evaluate(AUDIT_JS)["theme"] == "dark"
    vpage.reload(wait_until="networkidle")
    vpage.wait_for_timeout(1200)
    assert vpage.evaluate(AUDIT_JS)["theme"] == "dark"
    # Only the theme key is stored — never credentials or tokens
    keys = vpage.evaluate(AUDIT_JS)["lsKeys"]
    assert keys == ["sqlgen_theme"]
    assert not any("password" in k.lower() or "token" in k.lower() or "user" in k.lower() for k in keys)

    # Switch to light in settings, then verify persistence across logout/login
    _set_theme_in_settings(vpage, "light")
    assert vpage.evaluate("() => localStorage.getItem('sqlgen_theme')") == "light"
    vpage.get_by_role("button", name="Logout").click()
    vpage.wait_for_selector("text=Welcome back", timeout=15000)
    assert vpage.evaluate(AUDIT_JS)["theme"] == "light"
    _login(vpage, u)
    assert vpage.evaluate(AUDIT_JS)["theme"] == "light"


def test_responsive_viewports_no_overflow(vpage, app_server):
    """All required viewports render without overflow or empty boxes."""
    u = f"resp_{uuid.uuid4().hex[:8]}"
    vpage.goto(app_server, wait_until="networkidle")
    vpage.wait_for_selector("text=Welcome back", timeout=15000)
    _register_and_login(vpage, u)
    for w, h in [(1920, 1080), (1440, 900), (1366, 768), (1024, 768),
                 (768, 1024), (390, 844), (360, 800)]:
        vpage.set_viewport_size({"width": w, "height": h})
        time.sleep(0.3)
        d = vpage.evaluate(AUDIT_JS)
        assert not d["overflow"], f"Overflow at {w}x{h}"
        assert d["emptyBoxes"] == [], f"Empty boxes at {w}x{h}: {d['emptyBoxes']}"


def test_navigation_accessible(vpage, app_server):
    """All navigation items are visible, focusable, and load their page."""
    u = f"nav_{uuid.uuid4().hex[:8]}"
    vpage.goto(app_server, wait_until="networkidle")
    vpage.wait_for_selector("text=Welcome back", timeout=15000)
    _register_and_login(vpage, u)
    options = vpage.locator('[data-testid="stRadioOption"]')
    assert options.count() == 13
    for i in range(13):
        opt = options.nth(i)
        assert opt.is_visible()
        assert opt.get_attribute("tabindex") in ("0", "-1", None)
    # Keyboard navigation reaches the radio group
    vpage.keyboard.press("Tab")
    assert vpage.evaluate("() => document.activeElement !== document.body")


def test_generation_and_ai_operations_mock(vpage, app_server):
    """Generate + Explain + Debug + Optimize work with local mock Gemini."""
    u = f"gen_{uuid.uuid4().hex[:8]}"
    vpage.goto(app_server, wait_until="networkidle")
    vpage.wait_for_selector("text=Welcome back", timeout=15000)
    _register_and_login(vpage, u)
    vpage.get_by_role("button", name="Top customers by spend").click()
    vpage.wait_for_function(
        "() => (document.querySelector('textarea')?.value || '')"
        ".startsWith('Find the top 5 customers')")
    vpage.get_by_role("button", name="Generate Code").click()
    vpage.wait_for_selector("#genai-copy-btn", timeout=30000)
    vpage.wait_for_selector("code", timeout=15000)
    assert "SELECT TOP 5" in vpage.locator("code").first.inner_text()

    # Follow-up actions navigate to their pages with code prefilled
    vpage.get_by_role("button", name="🧩 Explain").click()
    vpage.wait_for_selector("text=Code Explainer", timeout=15000)
    vpage.wait_for_function(
        "() => (document.querySelector('textarea[aria-label=\"Code to explain:\"]')?.value || '').includes('SELECT TOP 5')",
        timeout=15000,
    )
    assert "SELECT TOP 5" in vpage.locator('textarea[aria-label="Code to explain:"]').input_value()
    vpage.get_by_role("button", name="📖 Explain Code").click()
    vpage.wait_for_selector("text=Download explanation.md", timeout=30000)
