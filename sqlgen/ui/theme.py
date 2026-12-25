"""Centralized persistent theme system for the entire application.

Design goals (Phase 7D):
- ONE theme system applied before page content in app.main().
- Browser-side persistence via localStorage; theme survives logout,
  refresh, new tabs and application restarts.
- Instant switching with no server round-trip and no theme flash.
- No credentials or tokens in browser theme storage.
- All component rules use CSS custom properties so switching
  `data-theme` on <html> recolors every widget consistently.

Streamlit 1.69 injects concrete light-theme CSS (no variables), so our
<style> rules use !important on background/color/border properties. They
are injected once at the start of every script run before widgets render.
"""

import streamlit as st

from .. import config
from .design_tokens import PALETTE, get_palette

_THEME_KEY = "sqlgen_theme"

# Script injected once, bound to a theme-toggle button when present.
# st.html sanitizes on* attributes and silently blocks scripts containing
# a literal '<', so all comparisons avoid '<'.
_THEME_SCRIPT = (
    "(function(){"
    "var KEY='sqlgen_theme';"
    "var d='__DEFAULT_THEME__';"
    "var saved=null;"
    "try{saved=localStorage.getItem(KEY);}catch(e){}"
    "var t=(saved==='dark'||saved==='light')?saved:d;"
    "document.documentElement.setAttribute('data-theme',t);"
    "window.sqlgenSetTheme=function(next){"
    "if(next!=='dark'&&next!=='light'){return;}"
    "try{localStorage.setItem(KEY,next);}catch(e){}"
    "document.documentElement.setAttribute('data-theme',next);"
    "var btns=document.querySelectorAll('[data-theme-toggle]');"
    "for(var i=0;!(i>=btns.length);i++){"
    "btns[i].textContent=(next==='dark'?'☀ Light':'◐ Dark');"
    "btns[i].setAttribute('aria-pressed',next==='dark'?'true':'false');}"
    "};"
    "window.sqlgenGetTheme=function(){"
    "return document.documentElement.getAttribute('data-theme')||d;};"
    "function bind(){"
    "var btns=document.querySelectorAll('[data-theme-toggle]');"
    "for(var i=0;!(i>=btns.length);i++){"
    "var b=btns[i];if(b.__bound){continue;}b.__bound=true;"
    "var cur=window.sqlgenGetTheme();"
    "b.textContent=(cur==='dark'?'☀ Light':'◐ Dark');"
    "b.setAttribute('aria-pressed',cur==='dark'?'true':'false');"
    "b.addEventListener('click',function(){"
    "window.sqlgenSetTheme(window.sqlgenGetTheme()==='dark'?'light':'dark');});}"
    "if(!(window.__themeBindTries>=60)){window.__themeBindTries=(window.__themeBindTries||0)+1;setTimeout(bind,60);}"
    "}"
    "setTimeout(bind,0);"
    "})();"
)


def _vars_block(theme):
    p = get_palette(theme)
    selector = '[data-theme="dark"]' if theme == "dark" else ':root, [data-theme="light"]'
    lines = [selector + " {"]
    for key, value in p.items():
        lines.append(f"  --c-{key}: {value};")
    lines.append("}")
    return "\n".join(lines)


_BASE_CSS = """
/* ========================================================================
   Design tokens (typography, spacing, radius, shadows, motion)
   ======================================================================== */
:root {
  --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Monaco', Consolas, monospace;
  --font-ui: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --sp-1: 4px; --sp-2: 8px; --sp-3: 12px; --sp-4: 16px; --sp-5: 20px;
  --sp-6: 24px; --sp-8: 32px; --sp-10: 40px; --sp-12: 48px;
  --r-sm: 4px; --r-md: 6px; --r-lg: 8px; --r-xl: 12px; --r-full: 9999px;
  --sh-sm: 0 1px 2px rgb(0 0 0 / 0.05);
  --sh-md: 0 4px 12px rgb(0 0 0 / 0.08);
  --tr-fast: 150ms ease;
}

/* ========================================================================
   Base typography & layout
   ======================================================================== */
.stApp, .stApp view, .block-container, body {
  font-family: var(--font-ui) !important;
  letter-spacing: 0.005em;
  -webkit-font-smoothing: antialiased;
  background-color: var(--c-bg) !important;
  color: var(--c-text_primary) !important;
}
.block-container {
  padding-top: var(--sp-6) !important;
  padding-bottom: var(--sp-8) !important;
  max-width: 1200px !important;
}
h1, h2, h3, h4, h5, h6 {
  font-family: var(--font-ui) !important;
  font-weight: 600 !important;
  line-height: 1.25 !important;
  letter-spacing: -0.015em !important;
  color: var(--c-text_primary) !important;
}
h1 { font-size: 1.75rem !important; }
h2 { font-size: 1.35rem !important; }
h3 { font-size: 1.125rem !important; }
[data-testid="stMarkdown"] p, [data-testid="stMarkdown"] li {
  color: var(--c-text_primary) !important;
  line-height: 1.55 !important;
  font-size: 1rem !important;
}
[data-testid="stMarkdown"] code {
  font-family: var(--font-mono) !important;
  background: var(--c-code_bg) !important;
  color: var(--c-code_text) !important;
  border-radius: var(--r-sm) !important;
  padding: 1px 5px !important;
  font-size: 0.9em !important;
}
[data-testid="stCaption"] p, [data-testid="stCaptionContainer"] p {
  color: var(--c-text_secondary) !important;
  font-size: 0.875rem !important;
}
/* Widget labels (Streamlit paints these with its own light theme color) */
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label,
[data-testid="stSelectbox"] label,
[data-testid="stRadio"] label,
[data-testid="stCheckbox"] label {
  color: var(--c-text_primary) !important;
}
[data-testid="stTextInput"] .react-aria-TextField > div {
  background: transparent !important;
}
[data-testid="stTextInput"] button[aria-label="Show password"],
[data-testid="stTextInput"] button[aria-label^="Help"],
[data-testid="stTextInput"] button span,
[data-testid="stTextInput"] button {
  color: var(--c-text_secondary) !important;
  background: transparent !important;
}
/* Streamlit's tab selection indicator uses its default red; align with accent */
.react-aria-SelectionIndicator { background-color: var(--c-accent) !important; }
a { color: var(--c-accent) !important; text-decoration: none; }
a:hover { text-decoration: underline; }
:focus-visible { outline: 2px solid var(--c-accent) !important; outline-offset: 2px !important; }
.skip-link {
  position: absolute; top: -60px; left: 0; z-index: 999;
  background: var(--c-accent); color: var(--c-text_on_accent);
  padding: var(--sp-2) var(--sp-4); border-radius: 0 0 var(--r-md) 0;
  transition: top var(--tr-fast);
}
.skip-link:focus { top: 0; }

/* ========================================================================
   Header & Sidebar (professional navigation)
   ======================================================================== */
[data-testid="stHeader"] {
  background: var(--c-surface) !important;
  border-bottom: 1px solid var(--c-border) !important;
}
/* Hide Streamlit's decorative top color bar (not a loading indicator). */
[data-testid="stDecoration"] {
  display: none !important;
}
section[data-testid="stSidebar"] {
  background: var(--c-sidebar_bg) !important;
  border-right: 1px solid var(--c-sidebar_border) !important;
}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] [data-testid="stMarkdown"],
section[data-testid="stSidebar"] [role="radio"],
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
  color: var(--c-sidebar_text) !important;
}
/* Style the sidebar radio as accessible navigation items */
section[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stWidgetLabel"] {
  font-size: 0.75rem !important;
  letter-spacing: 0.06em !important;
  text-transform: uppercase !important;
  color: var(--c-text_muted) !important;
  margin-bottom: var(--sp-2) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] {
  border-radius: var(--r-lg) !important;
  padding: 2px var(--sp-2) !important;
  transition: background-color var(--tr-fast), color var(--tr-fast) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child {
  display: none !important; /* remove default radio circle */
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] > div {
  padding: var(--sp-2) var(--sp-3) !important;
  border-left: 3px solid transparent !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover {
  background: var(--c-accent_subtle) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] {
  background: var(--c-accent_subtle) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] > div {
  border-left-color: var(--c-accent) !important;
  color: var(--c-accent) !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p {
  color: var(--c-accent) !important;
  font-weight: 600 !important;
}
section[data-testid="stSidebar"] [data-testid="stDivider"] {
  border-color: var(--c-border) !important;
}

/* ========================================================================
   Buttons
   ======================================================================== */
[data-testid="stButton"] > button,
button[data-testid^="stBaseButton-"],
div[data-testid="stDownloadButton"] > button {
  border-radius: var(--r-lg) !important;
  font-family: var(--font-ui) !important;
  font-size: 0.875rem !important;
  font-weight: 500 !important;
  padding: var(--sp-2) var(--sp-5) !important;
  border: 1px solid var(--c-btn_secondary_border) !important;
  background: var(--c-btn_secondary_bg) !important;
  color: var(--c-btn_secondary_text) !important;
  transition: background-color var(--tr-fast), border-color var(--tr-fast) !important;
}
[data-testid="stButton"] > button:hover,
button[data-testid^="stBaseButton-"]:hover,
div[data-testid="stDownloadButton"] > button:hover {
  background: var(--c-btn_secondary_hover) !important;
  border-color: var(--c-border_strong) !important;
}
[data-testid="stButton"] > button[kind="primary"],
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"],
[data-testid="stButton"] > button[kind="primaryFormSubmit"] {
  background: var(--c-accent) !important;
  color: var(--c-text_on_accent) !important;
  border: none !important;
  font-weight: 600 !important;
}
[data-testid="stButton"] > button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover,
[data-testid="stButton"] > button[kind="primaryFormSubmit"]:hover {
  background: var(--c-accent_hover) !important;
}
div[data-testid="stDownloadButton"] > button {
  background: var(--c-success_bg) !important;
  color: var(--c-success) !important;
  border-color: var(--c-success_border) !important;
}
div[data-testid="stDownloadButton"] > button:hover {
  background: var(--c-success) !important;
  color: #ffffff !important;
}
[data-testid="stButton"] > button:disabled,
button[data-testid^="stBaseButton-"]:disabled,
[data-testid="stFormSubmitButton"] > button:disabled {
  background: var(--c-btn_secondary_bg) !important;
  color: var(--c-text_muted) !important;
  border-color: var(--c-border) !important;
  opacity: 0.75 !important;
}
[data-testid="stFormSubmitButton"] > button {
  border-radius: var(--r-lg) !important;
  font-size: 0.95rem !important;
  font-weight: 600 !important;
  padding: var(--sp-3) var(--sp-5) !important;
}
[data-testid="stFormSubmitButton"] > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"] {
  background: var(--c-accent) !important;
  color: var(--c-text_on_accent) !important;
  border: none !important;
}

/* ========================================================================
   Inputs, forms & containers
   ======================================================================== */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] [data-baseweb="select"] {
  background-color: var(--c-input_bg) !important;
  border: 1px solid var(--c-input_border) !important;
  border-radius: var(--r-lg) !important;
  color: var(--c-text_primary) !important;
  font-size: 1rem !important;
  padding: var(--sp-2) var(--sp-4) !important;
  transition: border-color var(--tr-fast), box-shadow var(--tr-fast) !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stSelectbox"] [data-baseweb="select"]:focus-within {
  border-color: var(--c-input_border_focus) !important;
  box-shadow: 0 0 0 3px var(--c-accent_subtle) !important;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder { color: var(--c-input_placeholder) !important; }
[data-testid="stSelectbox"] [data-baseweb="select"] > div { color: var(--c-text_primary) !important; }
[data-testid="stSelectbox"] [data-baseweb="select"] svg { fill: var(--c-text_muted) !important; }
[data-testid="stForm"],
[data-testid="stVerticalBlockBorderWrapper"] > div[data-testid="stContainer"] {
  background: var(--c-surface) !important;
  border: 1px solid var(--c-border) !important;
  border-radius: var(--r-xl) !important;
  box-shadow: var(--sh-sm) !important;
}
[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--c-surface) !important;
  border: 1px solid var(--c-border) !important;
  border-radius: var(--r-xl) !important;
}

/* ========================================================================
   Code, metrics, alerts, tabs, expanders, dataframes
   ======================================================================== */
[data-testid="stCodeBlock"] pre {
  background: var(--c-code_bg) !important;
  border: 1px solid var(--c-code_border) !important;
  border-radius: var(--r-lg) !important;
  font-family: var(--font-mono) !important;
  font-size: 0.875rem !important;
  line-height: 1.6 !important;
}
[data-testid="stCodeBlock"] code { color: var(--c-code_text) !important; background: transparent !important; }
[data-testid="stMetric"] {
  background: var(--c-surface) !important;
  border: 1px solid var(--c-border) !important;
  border-radius: var(--r-xl) !important;
  padding: var(--sp-4) var(--sp-5) !important;
  box-shadow: var(--sh-sm) !important;
}
[data-testid="stMetric"] [data-testid="stMetricLabel"] { color: var(--c-text_secondary) !important; font-size: 0.875rem !important; }
[data-testid="stMetric"] [data-testid="stMetricValue"] { color: var(--c-text_primary) !important; font-weight: 700 !important; }
[data-testid="stAlert"] [data-testid="stAlertContainer"] {
  background: var(--c-surface) !important;
  border: 1px solid var(--c-border) !important;
  border-radius: var(--r-lg) !important;
}
[data-testid="stAlertContentError"] p, [data-testid="stAlertContentError"] li { color: var(--c-error) !important; }
[data-testid="stAlertContentWarning"] p { color: var(--c-warning) !important; }
[data-testid="stAlertContentSuccess"] p { color: var(--c-success) !important; }
[data-testid="stAlertContentInfo"] p { color: var(--c-info) !important; }
[data-testid="stStatus"] {
  background: var(--c-surface) !important;
  border: 1px solid var(--c-border) !important;
  border-radius: var(--r-lg) !important;
}
[data-testid="stException"] {
  background: var(--c-error_bg) !important;
  border: 1px solid var(--c-error_border) !important;
  border-radius: var(--r-lg) !important;
}
[data-testid="stException"] * { color: var(--c-error) !important; }
[data-testid="stExpander"] details {
  background: var(--c-surface) !important;
  border: 1px solid var(--c-border) !important;
  border-radius: var(--r-lg) !important;
}
[data-testid="stExpander"] summary { color: var(--c-text_primary) !important; font-weight: 500 !important; }
[data-testid="stTabs"] [role="tablist"] {
  border-bottom: 1px solid var(--c-border) !important;
  gap: var(--sp-1) !important;
}
[data-testid="stTabs"] [role="tab"] {
  background: transparent !important;
  color: var(--c-text_secondary) !important;
  border-bottom: 2px solid transparent !important;
  font-weight: 500 !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
  color: var(--c-accent) !important;
  border-bottom-color: var(--c-accent) !important;
}
[data-testid="stDivider"] { border-color: var(--c-border) !important; }
[role="dialog"], [data-baseweb="menu"] {
  background: var(--c-surface) !important;
  color: var(--c-text_primary) !important;
  border: 1px solid var(--c-border) !important;
  border-radius: var(--r-lg) !important;
  box-shadow: var(--sh-md) !important;
}
[data-baseweb="menu-item"] { color: var(--c-text_primary) !important; }
[data-baseweb="menu-item"]:hover, [data-baseweb="menu-item"]:focus { background: var(--c-accent_subtle) !important; }
[data-testid="stDataFrame"] { border: 1px solid var(--c-border) !important; border-radius: var(--r-lg) !important; overflow: hidden !important; }

/* ========================================================================
   Self-contained HTML components (no widget wrappers)
   ======================================================================== */
.genai-badge {
  display: inline-flex; align-items: center;
  padding: var(--sp-1) var(--sp-3);
  font-size: 0.75rem; font-weight: 500;
  border-radius: var(--r-full); line-height: 1;
  background: var(--c-accent_subtle); color: var(--c-accent);
}
.genai-theme-toggle {
  background: var(--c-btn_secondary_bg) !important;
  color: var(--c-text_primary) !important;
  border: 1px solid var(--c-btn_secondary_border) !important;
  border-radius: var(--r-lg) !important;
  padding: var(--sp-2) var(--sp-4) !important;
  font-size: 0.875rem !important;
  font-family: var(--font-ui) !important;
  cursor: pointer;
  transition: background-color var(--tr-fast) !important;
}
.genai-theme-toggle:hover { background: var(--c-accent_subtle) !important; border-color: var(--c-accent) !important; }
.genai-pwd-toggle {
  background: transparent !important;
  color: var(--c-text_secondary) !important;
  border: 1px solid var(--c-input_border) !important;
  border-radius: var(--r-lg) !important;
  padding: var(--sp-2) var(--sp-3) !important;
  cursor: pointer;
  font-size: 0.875rem !important;
}
.genai-alert-inline {
  background: var(--c-info_bg); color: var(--c-info);
  border: 1px solid var(--c-info_border);
  border-radius: var(--r-lg); padding: var(--sp-3) var(--sp-4);
  margin-bottom: var(--sp-4); font-size: 0.9rem;
}

/* ========================================================================
   Responsive
   ======================================================================== */
/* Keep button labels fully readable (no ellipsis truncation) */
.stMarkdownEllipsis {
  white-space: normal !important;
  overflow: visible !important;
  text-overflow: clip !important;
}
[data-testid="stButton"] > button,
button[data-testid^="stBaseButton-"],
[data-testid="stButton"] button > div,
button[data-testid^="stBaseButton-"] > div,
[data-testid="stButton"] button span,
button[data-testid^="stBaseButton-"] span {
  white-space: normal !important;
  text-overflow: clip !important;
  line-height: 1.35 !important;
  overflow-wrap: break-word !important;
  height: auto !important;
  min-height: 38px !important;
}

@media (max-width: 1024px) {
  .block-container { padding-left: var(--sp-4) !important; padding-right: var(--sp-4) !important; padding-top: var(--sp-4) !important; }
  h1 { font-size: 1.45rem !important; }
  h2 { font-size: 1.2rem !important; }
  [data-testid="stButton"] > button { width: 100%; }
}
@media (max-width: 768px) {
  .block-container { padding-left: var(--sp-3) !important; padding-right: var(--sp-3) !important; }
  h1 { font-size: 1.3rem !important; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: var(--c-scrollbar_thumb); border-radius: var(--r-full); }
::-webkit-scrollbar-track { background: var(--c-scrollbar_track); }
"""

# Login-specific layout (only injected on login page)
_LOGIN_CSS = """
.stApp [data-testid="stMainBlockContainer"] {
  max-width: 1120px !important;
  padding-top: var(--sp-4) !important;
}
.genai-brand-card {
  background: linear-gradient(145deg, var(--c-accent_subtle) 0%, var(--c-surface) 100%);
  border: 1px solid var(--c-border);
  border-radius: var(--r-xl);
  padding: var(--sp-8) var(--sp-6);
  text-align: center;
  min-height: 420px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.genai-brand-logo {
  width: 60px; height: 60px; border-radius: var(--r-xl);
  background: var(--c-accent_subtle); color: var(--c-accent);
  display: flex; align-items: center; justify-content: center;
  margin-bottom: var(--sp-6);
}
.genai-brand-title { font-size: 1.4rem !important; font-weight: 700 !important; margin: 0 0 var(--sp-3) !important; }
.genai-brand-sub { color: var(--c-text_secondary) !important; font-size: 0.95rem !important; margin: 0 0 var(--sp-6) !important; }
.genai-brand-badges { display: flex; flex-wrap: wrap; gap: var(--sp-2); justify-content: center; margin-bottom: var(--sp-6); }
.genai-brand-foot { border-top: 1px solid var(--c-border); padding-top: var(--sp-4); color: var(--c-text_muted) !important; font-size: 0.8rem !important; }
/* Right column auth form card */
.stApp [data-testid="stMainBlockContainer"] [data-testid="stForm"] {
  max-width: 440px;
  margin-left: auto;
  margin-right: auto;
  padding: var(--sp-6) !important;
}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stTabs"] {
  max-width: 440px;
  margin-left: auto;
  margin-right: auto;
}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stFormSubmitButton"] > button {
  width: 100% !important;
}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stTabs"] [role="tablist"] {
  border-bottom: none !important;
  background: var(--c-surface) !important;
  border: 1px solid var(--c-border) !important;
  border-radius: var(--r-lg) !important;
  padding: var(--sp-1) !important;
  gap: var(--sp-1) !important;
}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stTabs"] [role="tab"] {
  flex: 1; justify-content: center; border-bottom: none !important;
  border-radius: var(--r-md) !important; padding: var(--sp-2) !important;
}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
  background: var(--c-accent) !important;
  color: var(--c-text_on_accent) !important;
}
.stApp [data-testid="stMainBlockContainer"] [data-testid="stTabs"] .react-aria-SelectionIndicator {
  display: none !important;
}
@media (max-width: 1024px) {
  .genai-brand-card { min-height: auto; padding: var(--sp-6) var(--sp-4); }
}
"""


def apply_theme():
    """Inject centralized theme CSS + browser persistence script once.

    Called from app.main() before any page content renders.
    """
    script = _THEME_SCRIPT.replace("__DEFAULT_THEME__", config.default_theme())
    assert "<" not in script, "st.html scripts must not contain '<'"
    css = _vars_block("light") + "\n" + _vars_block("dark") + "\n" + _BASE_CSS
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    st.html("<script>" + script + "</script>", unsafe_allow_javascript=True)
    return "light"  # client-side data-theme is authoritative


def apply_login_css():
    st.markdown(f"<style>{_LOGIN_CSS}</style>", unsafe_allow_html=True)


def render_theme_toggle():
    """Accessible theme toggle button (client-side, persists to localStorage)."""
    assert "<" not in _THEME_SCRIPT
    st.html('<button type="button" class="genai-theme-toggle" data-theme-toggle '
            'aria-label="Toggle color theme" aria-pressed="false">◐ Dark</button>',
            unsafe_allow_javascript=False)


def render_password_toggle(target_id):
    """Accessible show/hide password toggle bound via script."""
    script = (
        "(function(){var b=document.getElementById('" + target_id + "');"
        "if(b&&!b.__bound){b.__bound=true;"
        "b.addEventListener('click',function(){"
        "var i=document.querySelector('input[type=password],input[data-pwd]');"
        "if(i){if(i.type==='password'){i.type='text';i.setAttribute('data-pwd','1');"
        "b.textContent='Hide';b.setAttribute('aria-pressed','true');}"
        "else{i.type='password';i.removeAttribute('data-pwd');"
        "b.textContent='Show';b.setAttribute('aria-pressed','false');}}});}}"
        "setTimeout(function(){var p=document.querySelector('input[type=password]');"
        "if(p){var b=document.getElementById('" + target_id + "');"
        "if(b&&!b.__bound){b.__bound=true;b.addEventListener('click',function(){"
        "if(p.type==='password'){p.type='text';b.textContent='Hide';}"
        "else{p.type='password';b.textContent='Show';}});}}},100);})();"
    )
    assert "<" not in script
    st.html(
        f'<button type="button" id="{target_id}" class="genai-pwd-toggle" '
        'aria-label="Show or hide password" aria-pressed="false">Show</button>'
        "<script>" + script + "</script>",
        unsafe_allow_javascript=True,
    )


def current_theme():
    """Deprecated server-side theme guess; browser data-theme is authoritative."""
    return st.session_state.get("theme") or config.default_theme()


def contrast_ratio(foreground, background):
    """WCAG 2.1 contrast ratio between two #rrggbb colours."""

    def _channel(value):
        value = value / 255.0
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    def _luminance(hex_color):
        hex_color = hex_color.lstrip("#")
        r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
        return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)

    a, b = _luminance(foreground), _luminance(background)
    if a < b:
        a, b = b, a
    return (a + 0.05) / (b + 0.05)


def verify_contrast():
    results = {}
    for name in ("light", "dark"):
        p = get_palette(name)
        for text_key in ("text_primary", "text_secondary", "text_muted"):
            for bg_key in ("surface", "bg"):
                results[f"{name}: {text_key} on {bg_key}"] = contrast_ratio(
                    p[text_key], p[bg_key])
        results[f"{name}: accent on surface"] = contrast_ratio(p["accent"], p["surface"])
        results[f"{name}: button text on accent"] = contrast_ratio(
            p["text_on_accent"], p["accent"])
    return results
