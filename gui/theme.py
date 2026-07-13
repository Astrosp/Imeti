class Colors:
    # Backgrounds
    BG_DARK = "#09090b"
    BG_CARD = "#120f1c"
    BG_ELEVATED = "#1a1528"
    BG_INPUT = "#09090b"
    BG_HOVER = "#241b3d"
    BG_SELECTED = "#3a2a5e"

    # Accent colors
    ACCENT_PRIMARY = "#00ffcc"
    ACCENT_GREEN = "#39ff14"
    ACCENT_RED = "#ff003c"
    ACCENT_YELLOW = "#fcee0a"
    ACCENT_ORANGE = "#ff5e00"
    ACCENT_PURPLE = "#b026ff"

    # Text
    TEXT_PRIMARY = "#e0e0ff"
    TEXT_SECONDARY = "#8a8a9f"
    TEXT_MUTED = "#505066"
    TEXT_ON_ACCENT = "#050505" 

    # Borders
    BORDER = "#2a2a3f"
    BORDER_FOCUS = "#00ffcc"
    BORDER_SUBTLE = "#1c1c2a"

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
    FAMILY = "Segoe UI"
    FAMILY_MONO = "Cascadia Code"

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
    XS = 4
    SM = 8
    MD = 12
    LG = 16
    XL = 24
    XXL = 32


class Sizing:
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
    WINDOW_HEIGHT = 900
    MIN_WIDTH = 1000
    MIN_HEIGHT = 700
