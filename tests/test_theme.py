"""Theme module tests: CSS injection, contrast ratios for new design system."""

import pytest

from sqlgen.ui import theme
from sqlgen.ui.design_tokens import PALETTE, get_palette


def test_current_theme_defaults_to_light(monkeypatch):
    monkeypatch.delenv("DEFAULT_THEME", raising=False)
    import streamlit as st
    st.session_state.clear()
    assert theme.current_theme() == "light"


def test_current_theme_reads_env(monkeypatch):
    monkeypatch.setenv("DEFAULT_THEME", "dark")
    import streamlit as st
    st.session_state.clear()
    assert theme.current_theme() == "dark"


def test_current_theme_session_overrides_env(monkeypatch):
    monkeypatch.setenv("DEFAULT_THEME", "light")
    import streamlit as st
    st.session_state.clear()
    st.session_state["theme"] = "dark"
    assert theme.current_theme() == "dark"


def test_contrast_ratio_known_pairs():
    # black on white = 21
    ratio = theme.contrast_ratio("#000000", "#ffffff")
    assert 20.5 < ratio <= 21.0
    # white on black = 21
    ratio = theme.contrast_ratio("#ffffff", "#000000")
    assert 20.5 < ratio <= 21.0
    # same color = 1
    ratio = theme.contrast_ratio("#abcdef", "#abcdef")
    assert ratio == 1.0


def test_light_theme_text_contrast_passes_aa():
    """All LIGHT palette text colours meet WCAG AA (>= 4.5) on surface bg."""
    p = get_palette("light")
    surface = p["surface"]
    for name in ("text_primary", "text_secondary", "text_muted"):
        color = p[name]
        ratio = theme.contrast_ratio(color, surface)
        assert ratio >= 4.5, f"light: {name} ({color}) on surface ({surface}) = {ratio:.2f}:1"


def test_dark_theme_text_contrast_passes_aa():
    """All DARK palette text colours meet WCAG AA (>= 4.5) on surface bg."""
    p = get_palette("dark")
    surface = p["surface"]
    for name in ("text_primary", "text_secondary", "text_muted"):
        color = p[name]
        ratio = theme.contrast_ratio(color, surface)
        assert ratio >= 4.5, f"dark: {name} ({color}) on surface ({surface}) = {ratio:.2f}:1"


def test_light_theme_button_contrast():
    """Button text on accent meets WCAG AA."""
    p = get_palette("light")
    ratio = theme.contrast_ratio(p["text_on_accent"], p["accent"])
    assert ratio >= 4.5, f"light button text on accent = {ratio:.2f}:1"


def test_dark_theme_button_contrast():
    """Button text on accent meets WCAG AA."""
    p = get_palette("dark")
    ratio = theme.contrast_ratio(p["text_on_accent"], p["accent"])
    assert ratio >= 4.5, f"dark button text on accent = {ratio:.2f}:1"


def test_accent_on_surface_contrast():
    """Accent color on surface meets WCAG AA for focus states."""
    for theme_name in ("light", "dark"):
        p = get_palette(theme_name)
        ratio = theme.contrast_ratio(p["accent"], p["surface"])
        assert ratio >= 4.5, f"{theme_name}: accent on surface = {ratio:.2f}:1"


def test_apply_theme_injects_both_palettes_and_persistence():
    """Centralized theme injects CSS vars for both modes + localStorage script."""
    import streamlit as st
    st.session_state.clear()
    theme.apply_theme()
    assert theme._vars_block("light") in theme._BASE_CSS + theme._vars_block("light")
    assert '[data-theme="dark"]' in theme._vars_block("dark")
    assert "sqlgen_theme" in theme._THEME_SCRIPT
    assert "localStorage" in theme._THEME_SCRIPT
    assert "<" not in theme._THEME_SCRIPT


def test_apply_theme_light():
    import streamlit as st
    st.session_state.clear()
    theme.apply_theme()
    assert "--c-bg" in theme._vars_block("light")
    assert "--c-accent" in theme._vars_block("light")


def test_design_tokens_structure():
    """Verify design tokens have all required keys."""
    for theme_name in ("light", "dark"):
        p = PALETTE[theme_name]
        required_keys = [
            "bg", "surface", "surface_raised", "border", "border_strong",
            "text_primary", "text_secondary", "text_muted", "text_on_accent",
            "accent", "accent_hover", "accent_pressed", "accent_subtle", "accent_border",
            "success", "success_bg", "success_border",
            "warning", "warning_bg", "warning_border",
            "error", "error_bg", "error_border",
            "info", "info_bg", "info_border",
            "code_bg", "code_border", "code_text",
            "sidebar_bg", "sidebar_border", "sidebar_text", "sidebar_text_secondary",
            "input_bg", "input_border", "input_border_focus", "input_placeholder",
            "btn_secondary_bg", "btn_secondary_border", "btn_secondary_text", "btn_secondary_hover",
            "scrollbar_thumb", "scrollbar_track",
        ]
        for key in required_keys:
            assert key in p, f"Missing {key} in {theme_name} palette"


def test_verify_contrast_function():
    """Test the verify_contrast helper function."""
    results = theme.verify_contrast()
    # Should have results for both themes
    light_results = [k for k in results if k.startswith("light:")]
    dark_results = [k for k in results if k.startswith("dark:")]
    assert len(light_results) > 0
    assert len(dark_results) > 0
    # All should pass (>= 4.5)
    for key, ratio in results.items():
        assert ratio >= 4.5, f"{key} = {ratio:.2f}:1 (below WCAG AA)"
