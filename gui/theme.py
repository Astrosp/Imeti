"""
Theme — Color palette, fonts, and styling constants for the Imate GUI.
Provides a premium dark theme with accent colors.
"""


# ─── Color Palette ────────────────────────────────────────────────────

class Colors:
    """Cyberpunk dark theme color palette."""

    # Backgrounds
    BG_DARK = "#09090b"         # Main background (Very dark purple/black)
    BG_CARD = "#120f1c"         # Card / panel background
    BG_ELEVATED = "#1a1528"     # Elevated surface (sidebar, modals)
    BG_INPUT = "#09090b"        # Input field background
    BG_HOVER = "#241b3d"        # Hover state
    BG_SELECTED = "#3a2a5e"     # Selected state

    # Accent colors
    ACCENT_PRIMARY = "#00ffcc"  # Primary accent (Neon Cyan)
    ACCENT_GREEN = "#39ff14"    # Success / safe (Neon Green)
    ACCENT_RED = "#ff003c"      # Danger / sensitive (Neon Red/Pink)
    ACCENT_YELLOW = "#fcee0a"   # Warning / identifying (Cyberpunk Yellow)
    ACCENT_ORANGE = "#ff5e00"   # Alert (Neon Orange)
    ACCENT_PURPLE = "#b026ff"   # Info / secondary (Neon Purple)

    # Text
    TEXT_PRIMARY = "#e0e0ff"    # Primary text
    TEXT_SECONDARY = "#8a8a9f"  # Secondary text
    TEXT_MUTED = "#505066"      # Muted / disabled
    TEXT_ON_ACCENT = "#050505"  # Text on accent backgrounds (dark for contrast on neon)

    # Borders
    BORDER = "#2a2a3f"          # Default border
    BORDER_FOCUS = "#00ffcc"    # Focused element border
    BORDER_SUBTLE = "#1c1c2a"   # Subtle divider

    # Status indicators
    STATUS_SAFE = "#39ff14"
    STATUS_WARNING = "#fcee0a"
    STATUS_DANGER = "#ff003c"

    # Gradients (for buttons)
    GRADIENT_START = "#ff003c"
    GRADIENT_END = "#b026ff"

    # Scrollbar
    SCROLLBAR_BG = "#120f1c"
    SCROLLBAR_FG = "#2a2a3f"


class Fonts:
    """Font configurations."""

    # Using system fonts — CustomTkinter handles font rendering
    FAMILY = "Segoe UI"         # Windows default; falls back gracefully
    FAMILY_MONO = "Cascadia Code"  # Monospace for metadata/hashes

    # Sizes
    SIZE_HEADER = 18
    SIZE_SUBHEADER = 14
    SIZE_BODY = 12
    SIZE_SMALL = 11
    SIZE_TINY = 10

    # Composite font tuples for CTk
    HEADER = (FAMILY, SIZE_HEADER, "bold")
    SUBHEADER = (FAMILY, SIZE_SUBHEADER, "bold")
    BODY = (FAMILY, SIZE_BODY)
    BODY_BOLD = (FAMILY, SIZE_BODY, "bold")
    SMALL = (FAMILY, SIZE_SMALL)
    TINY = (FAMILY, SIZE_TINY)
    MONO = (FAMILY_MONO, SIZE_SMALL)
    MONO_SMALL = (FAMILY_MONO, SIZE_TINY)


class Spacing:
    """Consistent spacing values."""
    XS = 4
    SM = 8
    MD = 12
    LG = 16
    XL = 24
    XXL = 32


class Sizing:
    """Widget sizing constants."""
    TOOLBAR_HEIGHT = 52
    BOTTOM_PANEL_HEIGHT = 220
    STATUS_BAR_HEIGHT = 30
    BUTTON_HEIGHT = 36
    BUTTON_HEIGHT_SM = 30
    INPUT_HEIGHT = 32
    ICON_SIZE = 20
    CORNER_RADIUS = 8
    BORDER_WIDTH = 1

    # Main window
    WINDOW_WIDTH = 1360
    WINDOW_HEIGHT = 860
    MIN_WIDTH = 1000
    MIN_HEIGHT = 700
