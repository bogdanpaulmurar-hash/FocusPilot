"""
FocusPilot — Componente și stil comun pentru interfață

Aspectul se stabilește într-un singur loc: `apply_theme` colorează toate
controalele Tk și ttk ale aplicației, iar ferestrele folosesc aceleași butoane,
carduri și zone derulabile.
"""

import tkinter as tk
from tkinter import ttk
from typing import Dict, Tuple

from ui.theme import FONT_BODY, FONT_BODY_BOLD, FONT_SMALL

Theme = Dict[str, str]


def shade(widget: tk.Misc, color: str, toward: str, amount: float) -> str:
    """Amestecă `color` cu `toward`. Folosit pentru starea de hover."""
    a = widget.winfo_rgb(color)
    b = widget.winfo_rgb(toward)
    mixed = [int((x + (y - x) * amount) / 257) for x, y in zip(a, b)]
    return "#%02x%02x%02x" % tuple(mixed)


# ── Hover pe toate butoanele ────────────────────────────────────────────────

def _on_button_enter(event) -> None:
    button = event.widget
    try:
        if str(button.cget("state")) == "disabled":
            return
        base = button.cget("bg")
        hover = shade(button, base, "#808080", 0.22)
        button._hover_pair = (base, hover)
        button.configure(bg=hover, activebackground=hover,
                         activeforeground=button.cget("fg"))
    except (tk.TclError, AttributeError):
        pass


def _on_button_leave(event) -> None:
    button = event.widget
    pair = getattr(button, "_hover_pair", None)
    if not pair:
        return
    try:
        # Butoanele de culoare își schimbă fundalul cât mouse-ul e deasupra lor;
        # culoarea nouă nu trebuie suprascrisă cu cea de dinainte de hover.
        if button.cget("bg") == pair[1]:
            button.configure(bg=pair[0])
        button._hover_pair = None
    except tk.TclError:
        pass


# ── Rotița mouse-ului ───────────────────────────────────────────────────────

def _on_mousewheel(event) -> None:
    """
    Derulează zona de sub cursor. Varianta anterioară lega rotița global de
    lista din fereastra principală, deci derularea în editor mișca și lista.
    """
    widget = event.widget
    while widget is not None and not isinstance(widget, str):
        canvas = getattr(widget, "_scroll_canvas", None)
        if canvas is not None:
            top, bottom = canvas.yview()
            if bottom - top < 1.0 and event.delta:
                canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
            return
        widget = widget.master


# ── Tema ────────────────────────────────────────────────────────────────────

def apply_theme(root: tk.Misc, theme: Theme) -> None:
    """Stil pentru controalele care nu primesc culori la creare."""
    bg, card, field = theme["bg_main"], theme["bg_card"], theme["bg_input"]
    fg, border, accent = theme["fg_primary"], theme["border"], theme["accent"]

    options = {
        "*Button.cursor": "hand2",
        "*Button.borderWidth": 0,
        "*Button.highlightThickness": 0,
        "*Checkbutton.activeForeground": fg,
        "*Checkbutton.highlightThickness": 0,
        "*Checkbutton.borderWidth": 0,
        "*Entry.highlightThickness": 1,
        "*Entry.highlightBackground": border,
        "*Entry.highlightColor": accent,
        "*Entry.disabledBackground": card,
        "*Spinbox.background": field,
        "*Spinbox.foreground": fg,
        "*Spinbox.buttonBackground": theme["bg_hover"],
        "*Spinbox.insertBackground": fg,
        "*Spinbox.relief": "flat",
        "*Spinbox.highlightThickness": 1,
        "*Spinbox.highlightBackground": border,
        "*Spinbox.highlightColor": accent,
        "*TCombobox*Listbox.background": field,
        "*TCombobox*Listbox.foreground": fg,
        "*TCombobox*Listbox.selectBackground": theme["primary_btn"],
        "*TCombobox*Listbox.selectForeground": "#FFFFFF",
    }
    for pattern, value in options.items():
        root.option_add(pattern, value)

    style = ttk.Style(root)
    # Tema nativă Windows ignoră culorile, deci în modul întunecat listele
    # rămâneau albe. „clam" le respectă.
    style.theme_use("clam")
    style.configure("TCombobox", fieldbackground=field, background=theme["bg_hover"],
                    foreground=fg, arrowcolor=fg, bordercolor=border,
                    lightcolor=field, darkcolor=field, padding=4)
    style.map("TCombobox",
              fieldbackground=[("readonly", field), ("disabled", card)],
              foreground=[("disabled", theme["fg_muted"]), ("readonly", fg)],
              selectbackground=[("readonly", field)],
              selectforeground=[("readonly", fg)],
              bordercolor=[("focus", accent)])
    style.configure("Vertical.TScrollbar", background=theme["bg_hover"],
                    troughcolor=bg, bordercolor=bg, arrowcolor=theme["fg_secondary"],
                    lightcolor=theme["bg_hover"], darkcolor=theme["bg_hover"],
                    gripcount=0)
    # Când tot conținutul încape, bara nu mai iese în evidență.
    style.map("Vertical.TScrollbar",
              background=[("disabled", bg)], arrowcolor=[("disabled", bg)],
              lightcolor=[("disabled", bg)], darkcolor=[("disabled", bg)])
    style.configure("TNotebook", background=bg, borderwidth=0,
                    tabmargins=(16, 4, 16, 0), bordercolor=border,
                    lightcolor=bg, darkcolor=bg)
    style.configure("TNotebook.Tab", background=bg, foreground=theme["fg_secondary"],
                    padding=(16, 7), font=FONT_BODY_BOLD, bordercolor=border,
                    lightcolor=bg, darkcolor=bg, focuscolor=card)
    style.map("TNotebook.Tab",
              background=[("selected", card), ("active", theme["bg_hover"])],
              foreground=[("selected", accent)],
              lightcolor=[("selected", card)],
              expand=[("selected", (0, 0, 0, 0))])

    # „+” adaugă lângă legăturile Tk: fără el se pierd cele de care depinde
    # execuția comenzii la clic. O singură dată, altfel la fiecare schimbare de
    # temă s-ar aduna încă un rând de handlere.
    if not getattr(root, "_hover_bound", False):
        root.bind_class("Button", "<Enter>", _on_button_enter, add="+")
        root.bind_class("Button", "<Leave>", _on_button_leave, add="+")
        root._hover_bound = True
    root.bind_all("<MouseWheel>", _on_mousewheel)
    # Implicit, rotița peste o listă îi schimbă valoarea în timp ce derulezi
    # formularul, fără să observi.
    root.unbind_class("TCombobox", "<MouseWheel>")


# ── Componente ──────────────────────────────────────────────────────────────

def button(parent: tk.Misc, theme: Theme, text: str, command, kind: str = "secondary",
           small: bool = False, **options) -> tk.Button:
    colors = {
        "primary": (theme["primary_btn"], "#FFFFFF"),
        "secondary": (theme["bg_hover"], theme["fg_primary"]),
        "ghost": (parent.cget("bg"), theme["fg_secondary"]),
        "danger": (parent.cget("bg"), theme["alert_red"]),
    }
    bg, fg = colors[kind]
    settings = {"text": text, "command": command, "bg": bg, "fg": fg,
                "font": FONT_SMALL if small else FONT_BODY, "relief": "flat",
                "padx": 10 if small else 14, "pady": 3 if small else 6,
                "disabledforeground": theme["fg_muted"]}
    settings.update(options)
    return tk.Button(parent, **settings)


def card(parent: tk.Misc, theme: Theme, **options) -> tk.Frame:
    settings = {"bg": theme["bg_card"], "highlightthickness": 1,
                "highlightbackground": theme["border"]}
    settings.update(options)
    return tk.Frame(parent, **settings)


def chip(parent: tk.Misc, theme: Theme, text: str, dot: str = "") -> tk.Frame:
    """Etichetă scurtă, cu un punct colorat opțional (culoarea marcajului)."""
    box = tk.Frame(parent, bg=theme["bg_input"], padx=8, pady=2)
    if dot:
        # Culoarea stă într-un punct, nu în text: un roșu sau un verde aprins
        # ales pentru marcaj nu se putea citi ca text pe fundalul cardului.
        mark = tk.Canvas(box, width=9, height=9, bg=theme["bg_input"],
                         highlightthickness=0)
        try:
            mark.create_oval(0, 0, 8, 8, fill=dot, outline=dot)
        except tk.TclError:
            mark.create_oval(0, 0, 8, 8, outline=theme["fg_muted"])
        mark.pack(side="left", padx=(0, 5))
    tk.Label(box, text=text, font=FONT_SMALL, bg=theme["bg_input"],
             fg=theme["fg_secondary"]).pack(side="left")
    return box


def scroll_area(parent: tk.Misc, theme: Theme) -> Tuple[tk.Frame, tk.Frame]:
    """
    (container, conținut) derulabil vertical. Conținutul ia lățimea zonei:
    fără asta editorul de reguli tăia câmpurile și butoanele din dreapta.
    """
    outer = tk.Frame(parent, bg=theme["bg_main"])
    canvas = tk.Canvas(outer, bg=theme["bg_main"], highlightthickness=0)
    bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=theme["bg_main"])
    item = canvas.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>",
               lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfig(item, width=e.width))
    canvas.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    outer._scroll_canvas = canvas
    return outer, inner
