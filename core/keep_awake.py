"""
FocusPilot — Keep Awake Manager
Folosește Windows API SetThreadExecutionState pentru a menține mașina trează
(previne intrarea în Sleep / suspendare ecran) atunci când monitorizarea este activă.
"""

import ctypes
import logging

logger = logging.getLogger(__name__)

ES_CONTINUOUS       = 0x80000000
ES_SYSTEM_REQUIRED  = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002
ES_AWAYMODE_REQUIRED= 0x00000040


def enable_keep_awake(keep_display_on: bool = False) -> bool:
    """Menține sistemul treaz (previne sleep automat)."""
    try:
        flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        if keep_display_on:
            flags |= ES_DISPLAY_REQUIRED
        res = ctypes.windll.kernel32.SetThreadExecutionState(flags)
        return res != 0
    except Exception as exc:
        logger.warning(f"Eroare SetThreadExecutionState(enable): {exc}")
        return False


def disable_keep_awake() -> bool:
    """Revine la comportamentul normal de economisire energie din Windows."""
    try:
        res = ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
        return (res != 0)
    except Exception as exc:
        logger.warning(f"Eroare SetThreadExecutionState(disable): {exc}")
        return False
