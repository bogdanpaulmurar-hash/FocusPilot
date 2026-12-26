"""
FocusPilot — Theme & Styles
Paletă corporate Siemens modernă cu suport complet pentru Light Mode și Dark Mode.
"""

from typing import Dict

# ── Paleta Oficială Siemens ──
SIEMENS_PETROL       = "#00646E"  # Brand primary
SIEMENS_TEAL         = "#00A3A6"  # Brand accent / teal
SIEMENS_ORANGE       = "#EB780A"  # Accent contrast
SIEMENS_RED_ALERT    = "#E60000"  # Critical red / conditional formatting
SIEMENS_GREEN        = "#009966"  # Success status

THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "name": "dark",
        "bg_main": "#0F1419",          # Fundal principal închis
        "bg_card": "#1A2129",          # Carduri / panouri
        "bg_input": "#232C36",         # Câmpuri de introducere
        "bg_hover": "#2E3A47",         # Hover pe butoane/elemente
        "border": "#2F3B48",           # Linii de delimitare
        "fg_primary": "#FFFFFF",       # Text alb pronunțat
        "fg_secondary": "#A6B4C2",     # Text secundar gri-albăstrui
        "fg_muted": "#7D8D9D",         # Text dezactivat
        "accent": SIEMENS_TEAL,        # Accent principal
        "accent_hover": "#00C2C5",     # Accent hover
        "accent_subtle": "#10383C",    # Fundal subtil accent
        "primary_btn": SIEMENS_PETROL, # Buton acțiune principală
        "primary_btn_hover": "#007D8A",
        "alert_red": SIEMENS_RED_ALERT,
        "alert_red_glow": "#FF4D4D",
        "orange": SIEMENS_ORANGE,
        "green": SIEMENS_GREEN,
    },
    "light": {
        "name": "light",
        "bg_main": "#F3F5F7",          # Fundal principal deschis
        "bg_card": "#FFFFFF",          # Carduri albe curate
        "bg_input": "#F1F4F8",         # Câmpuri de text
        "bg_hover": "#E2E8F0",         # Hover gri deschis
        "border": "#D7DFE8",           # Border subtil
        "fg_primary": "#0F172A",       # Text negru/indigo
        "fg_secondary": "#475569",     # Text secundar
        "fg_muted": "#64748B",         # Text discret
        "accent": SIEMENS_PETROL,      # Accent teal închis
        "accent_hover": "#004B52",
        "accent_subtle": "#E0F2F1",    # Fundal deschis teal
        "primary_btn": SIEMENS_PETROL,
        "primary_btn_hover": "#004B52",
        "alert_red": SIEMENS_RED_ALERT,
        "alert_red_glow": "#FF1A1A",
        "orange": SIEMENS_ORANGE,
        "green": SIEMENS_GREEN,
    }
}


def get_theme(theme_name: str = "dark") -> Dict[str, str]:
    """Returnează paleta de culori pentru tema cerută."""
    return THEMES.get(theme_name.lower(), THEMES["dark"])


FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_SUBTITLE = ("Segoe UI", 11, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_BODY_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
