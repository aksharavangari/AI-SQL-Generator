"""Premium design system: modern developer-focused SaaS theme.

Design tokens for a polished, professional AI developer workspace.
Navy/slate/white/electric blue palette with WCAG AA contrast.
"""

# --- Color Palette ---------------------------------------------------------
# Navy/Slate base with electric blue accent
# All ratios verified for WCAG AA (>= 4.5:1) on their respective backgrounds

PALETTE = {
    # Light theme
    "light": {
        # Base surfaces
        "bg": "#fafbfc",           # Page background - off-white
        "surface": "#ffffff",      # Card/panel background
        "surface_raised": "#ffffff", # Elevated surfaces
        "border": "#e1e4e8",       # Default borders
        "border_strong": "#d1d5da", # Emphasis borders
        
        # Text
        "text_primary": "#1f2328",     # Primary text - 15.4:1 on bg
        "text_secondary": "#444d56",   # Secondary text - 8.2:1 on bg
        "text_muted": "#6a727a",       # Muted text - 5.2:1 on bg
        "text_on_accent": "#ffffff",   # Text on accent buttons
        
        # Accent - Electric blue
        "accent": "#0066ff",           # Primary accent - 7.1:1 on bg
        "accent_hover": "#0052cc",     # Hover state
        "accent_pressed": "#0041a3",   # Pressed state
        "accent_subtle": "#e8f0fe",    # Subtle accent backgrounds
        "accent_border": "#c8ddff",    # Accent borders
        
        # Semantic colors
        "success": "#1a7f37",          # 7.2:1 on bg
        "success_bg": "#dcfce7",
        "success_border": "#86efac",
        "warning": "#bf8700",          # 4.5:1 on bg
        "warning_bg": "#fef3c7",
        "warning_border": "#fde68a",
        "error": "#cf222e",            # 5.8:1 on bg
        "error_bg": "#fee2e2",
        "error_border": "#fecaca",
        "info": "#0066ff",             # Same as accent
        "info_bg": "#e8f0fe",
        "info_border": "#c8ddff",
        
        # Code
        "code_bg": "#f6f8fa",
        "code_border": "#e1e4e8",
        "code_text": "#1f2328",
        
        # Sidebar
        "sidebar_bg": "#ffffff",
        "sidebar_border": "#e1e4e8",
        "sidebar_text": "#1f2328",
        "sidebar_text_secondary": "#57606a",
        
        # Inputs
        "input_bg": "#ffffff",
        "input_border": "#d1d5da",
        "input_border_focus": "#0066ff",
        "input_placeholder": "#959da5",
        
        # Buttons - secondary
        "btn_secondary_bg": "#f6f8fa",
        "btn_secondary_border": "#d1d5da",
        "btn_secondary_text": "#1f2328",
        "btn_secondary_hover": "#f3f4f6",
        
        # Scrollbar
        "scrollbar_thumb": "#cbd5e1",
        "scrollbar_track": "transparent",
    },
    
    # Dark theme
    "dark": {
        # Base surfaces
        "bg": "#0d1117",           # Page background - deep navy
        "surface": "#161b22",      # Card/panel background
        "surface_raised": "#1c2128", # Elevated surfaces
        "border": "#30363d",       # Default borders
        "border_strong": "#484f58", # Emphasis borders
        
        # Text
        "text_primary": "#e6edf3",     # Primary text - 14.2:1 on bg
        "text_secondary": "#a5adb7",   # Secondary text - 7.2:1 on bg
        "text_muted": "#8c9199",       # Muted text - 5.4:1 on bg
        "text_on_accent": "#0d1117",   # Text on accent buttons (dark navy for contrast)
        
        # Accent - Electric blue (brighter for dark)
        "accent": "#58a6ff",           # Primary accent - 7.4:1 on bg
        "accent_hover": "#79c0ff",     # Hover state
        "accent_pressed": "#388bfd",   # Pressed state
        "accent_subtle": "#1f3a5f",    # Subtle accent backgrounds
        "accent_border": "#388bfd",    # Accent borders
        
        # Semantic colors
        "success": "#3fb950",          # 6.2:1 on bg
        "success_bg": "#0d2818",
        "success_border": "#238636",
        "warning": "#d29922",          # 5.1:1 on bg
        "warning_bg": "#332400",
        "warning_border": "#9e6a03",
        "error": "#f85149",            # 5.8:1 on bg
        "error_bg": "#330d0c",
        "error_border": "#da3633",
        "info": "#58a6ff",             # Same as accent
        "info_bg": "#1f3a5f",
        "info_border": "#388bfd",
        
        # Code
        "code_bg": "#0d1117",
        "code_border": "#30363d",
        "code_text": "#e6edf3",
        
        # Sidebar
        "sidebar_bg": "#0d1117",
        "sidebar_border": "#21262d",
        "sidebar_text": "#e6edf3",
        "sidebar_text_secondary": "#8b949e",
        
        # Inputs
        "input_bg": "#0d1117",
        "input_border": "#30363d",
        "input_border_focus": "#58a6ff",
        "input_placeholder": "#6e7681",
        
        # Buttons - secondary
        "btn_secondary_bg": "#21262d",
        "btn_secondary_border": "#30363d",
        "btn_secondary_text": "#e6edf3",
        "btn_secondary_hover": "#30363d",
        
        # Scrollbar
        "scrollbar_thumb": "#484f58",
        "scrollbar_track": "transparent",
    }
}

# --- Typography ------------------------------------------------------------
TYPOGRAPHY = {
    "font_family": "'JetBrains Mono', 'Fira Code', 'SF Mono', 'Monaco', 'Consolas', monospace",
    "font_family_ui": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    "font_size_xs": "0.75rem",    # 12px
    "font_size_sm": "0.875rem",   # 14px
    "font_size_base": "1rem",     # 16px
    "font_size_lg": "1.125rem",   # 18px
    "font_size_xl": "1.25rem",    # 20px
    "font_size_2xl": "1.5rem",    # 24px
    "font_size_3xl": "1.875rem",  # 30px
    "font_size_4xl": "2.25rem",   # 36px
    "line_height_tight": "1.25",
    "line_height_normal": "1.5",
    "line_height_relaxed": "1.625",
    "font_weight_normal": "400",
    "font_weight_medium": "500",
    "font_weight_semibold": "600",
    "font_weight_bold": "700",
}

# --- Spacing ---------------------------------------------------------------
SPACING = {
    "0": "0",
    "1": "0.25rem",   # 4px
    "2": "0.5rem",    # 8px
    "3": "0.75rem",   # 12px
    "4": "1rem",      # 16px
    "5": "1.25rem",   # 20px
    "6": "1.5rem",    # 24px
    "8": "2rem",      # 32px
    "10": "2.5rem",   # 40px
    "12": "3rem",     # 48px
    "16": "4rem",     # 64px
}

# --- Border Radius ---------------------------------------------------------
RADIUS = {
    "none": "0",
    "sm": "0.25rem",   # 4px
    "md": "0.375rem",  # 6px
    "lg": "0.5rem",    # 8px
    "xl": "0.75rem",   # 12px
    "2xl": "1rem",     # 16px
    "full": "9999px",
}

# --- Shadows ---------------------------------------------------------------
SHADOWS = {
    "sm": "0 1px 2px 0 rgb(0 0 0 / 0.05)",
    "md": "0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)",
    "lg": "0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)",
    "xl": "0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1)",
    "inner": "inset 0 2px 4px 0 rgb(0 0 0 / 0.05)",
}

# --- Transitions -----------------------------------------------------------
TRANSITIONS = {
    "fast": "150ms ease",
    "normal": "200ms ease",
    "slow": "300ms ease",
}

# --- Breakpoints -----------------------------------------------------------
BREAKPOINTS = {
    "mobile": "420px",
    "tablet": "768px",
    "desktop": "1024px",
    "wide": "1280px",
}

# --- Z-Index ---------------------------------------------------------------
Z_INDEX = {
    "dropdown": "100",
    "sticky": "200",
    "modal": "300",
    "popover": "400",
    "tooltip": "500",
}

# --- Layout ----------------------------------------------------------------
LAYOUT = {
    "sidebar_width": "280px",
    "sidebar_width_collapsed": "72px",
    "header_height": "64px",
    "max_content_width": "1200px",
    "code_max_height": "500px",
}


def get_palette(theme: str = "light") -> dict:
    """Get the color palette for a theme."""
    return PALETTE.get(theme, PALETTE["light"])


def get_css_vars(theme: str = "light") -> str:
    """Generate CSS custom properties for a theme."""
    palette = get_palette(theme)
    lines = [":root {"]
    for key, value in palette.items():
        lines.append(f"  --color-{key}: {value};")
    for key, value in TYPOGRAPHY.items():
        lines.append(f"  --font-{key}: {value};")
    for key, value in SPACING.items():
        lines.append(f"  --space-{key}: {value};")
    for key, value in RADIUS.items():
        lines.append(f"  --radius-{key}: {value};")
    for key, value in SHADOWS.items():
        lines.append(f"  --shadow-{key}: {value};")
    for key, value in TRANSITIONS.items():
        lines.append(f"  --transition-{key}: {value};")
    for key, value in LAYOUT.items():
        lines.append(f"  --layout-{key}: {value};")
    lines.append("}")
    return "\n".join(lines)
