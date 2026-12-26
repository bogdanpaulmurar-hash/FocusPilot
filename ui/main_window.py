"""
FocusPilot — Fereastra principală
Lista regulilor cu acțiunile lor, pauză, temă și setări.
"""

import logging
import tkinter as tk
from tkinter import messagebox
from typing import Dict, Any, Optional, Callable

from core import probe_engine
from core.config_manager import ConfigManager
from ui import widgets
from ui.theme import get_theme, FONT_TITLE, FONT_SUBTITLE, FONT_BODY_BOLD, FONT_SMALL
from ui.rule_editor_dialog import RuleEditorDialog
from ui.settings_dialog import SettingsDialog

logger = logging.getLogger(__name__)

ARROWS = {"right": "➔", "left": "⬅", "down": "⬇", "up": "⬆"}


def _count(number: int, one: str, many: str) -> str:
    return f"{number} {one if number == 1 else many}"


def describe_rule(rule: Dict[str, Any]) -> str:
    """O frază despre când se declanșează regula, pentru lista de reguli."""
    trigger = rule.get("trigger", {})
    parts = []
    if probe_engine.uses_conditions(rule):
        parts.append(_count(len(rule["conditions"]), "condiție", "condiții") + " pe "
                     + _count(len(rule["probes"]), "câmp", "câmpuri"))
    else:
        text = str(trigger.get("search_text", "") or "")
        if text:
            shown = text if len(text) <= 48 else text[:47] + "…"
            parts.append(f"Când apare „{shown}”")

    title = str(trigger.get("window_title_pattern", "") or "")
    if title and title != "*":
        parts.append(f"fereastra {title}")
    url = str(trigger.get("url_pattern", "") or "")
    if url and url != "*":
        parts.append(f"adresa {url}")
    process = str(trigger.get("process_name", "") or "")
    parts.append({"": "orice aplicație", "*": "orice aplicație",
                  "browser": "orice browser"}.get(process, process))
    return "  ·  ".join(parts)


class MainWindow:
    """Fereastra principală a aplicației FocusPilot."""

    def __init__(self, root: tk.Tk, config_manager: ConfigManager,
                 on_rules_changed: Callable[[], None],
                 on_test_cue: Callable[[Dict[str, Any]], None],
                 on_toggle_pause: Callable[[], bool],
                 on_quit: Callable[[], None],
                 on_settings_changed: Optional[Callable[[], None]] = None,
                 browser_status: Optional[Callable[[], Any]] = None):
        self.root = root
        self.on_settings_changed = on_settings_changed
        self.browser_status = browser_status
        self.cfg = config_manager
        self.on_rules_changed = on_rules_changed
        self.on_test_cue = on_test_cue
        self.on_toggle_pause = on_toggle_pause
        self.on_quit = on_quit

        self.theme_name = self.cfg.get_setting("theme", "dark")
        self.theme = get_theme(self.theme_name)
        self.body: Optional[tk.Frame] = None

        self.root.title("FocusPilot")
        self.root.geometry("900x640")
        self.root.minsize(760, 500)
        # La închiderea ferestrei, doar o ascundem în Tray (nu oprim aplicația)
        self.root.protocol("WM_DELETE_WINDOW", self.hide)

        self._build_ui()
        self.refresh_rules_list()

    # ── Construcție ──────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        """
        Construiește (sau reconstruiește) tot conținutul. La schimbarea temei
        varianta anterioară recolora doar lista, iar antetul, bara de butoane
        și bara de stare rămâneau în tema veche.
        """
        theme = self.theme
        widgets.apply_theme(self.root, theme)
        self.root.configure(bg=theme["bg_main"])
        # Un cadru propriu: root mai are copii (ferestrele overlay și
        # dialogurile), care nu trebuie distruși la reconstruire.
        if self.body is not None:
            self.body.destroy()
        self.body = tk.Frame(self.root, bg=theme["bg_main"])
        self.body.pack(fill="both", expand=True)

        header = tk.Frame(self.body, bg=theme["bg_main"], padx=20, pady=14)
        header.pack(fill="x")
        widgets.button(header, theme, "Setări", self._open_settings).pack(side="right")
        widgets.button(header, theme,
                       "Temă deschisă" if self.theme_name == "dark" else "Temă întunecată",
                       self._toggle_theme).pack(side="right", padx=8)
        self.btn_pause = widgets.button(header, theme, "", self._handle_toggle_pause)
        self.btn_pause.pack(side="right")
        tk.Label(header, text="FocusPilot", font=("Segoe UI", 17, "bold"),
                 bg=theme["bg_main"], fg=theme["fg_primary"]).pack(side="left")
        tk.Frame(self.body, bg=theme["accent"], height=2).pack(fill="x")

        toolbar = tk.Frame(self.body, bg=theme["bg_main"], padx=20, pady=12)
        toolbar.pack(fill="x")
        tk.Label(toolbar, text="Reguli", font=FONT_TITLE, bg=theme["bg_main"],
                 fg=theme["fg_primary"]).pack(side="left")
        self.lbl_count = tk.Label(toolbar, text="", font=FONT_SMALL, bg=theme["bg_main"],
                                  fg=theme["fg_secondary"])
        self.lbl_count.pack(side="left", padx=10)
        widgets.button(toolbar, theme, "+ Regulă nouă", self._add_rule, "primary",
                       font=FONT_BODY_BOLD).pack(side="right")

        # Bara de stare se împachetează înaintea listei, ca să nu fie împinsă
        # în afara ferestrei când aceasta e micșorată.
        status = tk.Frame(self.body, bg=theme["bg_card"], padx=20, pady=6)
        status.pack(side="bottom", fill="x")
        self.lbl_status = tk.Label(status, text="", font=FONT_SMALL, bg=theme["bg_card"])
        self.lbl_status.pack(side="left")

        area, self.rules_frame = widgets.scroll_area(self.body, theme)
        area.pack(fill="both", expand=True, padx=(20, 6))

        self.sync_pause()

    def sync_pause(self) -> None:
        """
        Butonul și bara de stare arată starea reală. Varianta anterioară le
        schimba doar la clic aici: o pauză din tray sau de la pornire rămânea
        afișată ca „Monitorizare activă".
        """
        paused = not self.cfg.get_setting("global_enabled", True)
        self.btn_pause.configure(
            text="Reia monitorizarea" if paused else "Pauză",
            bg=self.theme["orange"] if paused else self.theme["bg_hover"],
            fg="#FFFFFF" if paused else self.theme["fg_primary"])
        self.lbl_status.configure(
            text="● Monitorizare în pauză" if paused
            else "● Monitorizare activă pe toate monitoarele",
            fg=self.theme["orange"] if paused else self.theme["green"])

    # ── Lista de reguli ──────────────────────────────────────────────────────

    def refresh_rules_list(self) -> None:
        """Reconstruiește lista de carduri pentru regulile din configurație."""
        for child in self.rules_frame.winfo_children():
            child.destroy()

        rules = self.cfg.get_rules()
        active = sum(1 for r in rules if r.get("enabled", True))
        self.lbl_count.configure(text=f"{active} active din {len(rules)}")

        if not rules:
            box = widgets.card(self.rules_frame, self.theme, padx=20, pady=36)
            box.pack(fill="x", pady=8, padx=(0, 8))
            tk.Label(box, text="Nicio regulă încă", font=FONT_SUBTITLE,
                     bg=self.theme["bg_card"], fg=self.theme["fg_primary"]).pack()
            tk.Label(box, text="Apasă „+ Regulă nouă” și alege ce text sau câmp "
                               "vrei să nu-ți scape.",
                     font=FONT_SMALL, bg=self.theme["bg_card"],
                     fg=self.theme["fg_secondary"]).pack(pady=(6, 0))
            return

        for index, rule in enumerate(rules):
            self._render_rule_card(rule, index, len(rules))

    def _render_rule_card(self, rule: Dict[str, Any], index: int, total: int) -> None:
        theme = self.theme
        rule_id = rule.get("id", "")
        enabled = rule.get("enabled", True)

        card = widgets.card(self.rules_frame, theme, padx=14, pady=10)
        card.pack(fill="x", pady=5, padx=(0, 8))

        top = tk.Frame(card, bg=theme["bg_card"])
        top.pack(fill="x")

        pill = widgets.button(
            top, theme, "● Activă" if enabled else "○ Oprită",
            lambda: self._toggle_rule(rule_id), small=True, width=8,
            bg=theme["green"] if enabled else theme["bg_hover"],
            fg="#FFFFFF" if enabled else theme["fg_secondary"])
        pill.pack(side="left", padx=(0, 10))

        # Acțiunile se împachetează înaintea numelui: un nume lung se
        # trunchiază, nu mai împinge butoanele în afara cardului.
        actions = tk.Frame(top, bg=theme["bg_card"])
        actions.pack(side="right")
        widgets.button(actions, theme, "Testează", lambda: self.on_test_cue(rule),
                       small=True, fg=theme["accent"]).pack(side="left")
        widgets.button(actions, theme, "Editează", lambda: self._edit_rule(rule),
                       small=True).pack(side="left", padx=6)
        for text, command, allowed in (
                ("▲", lambda: self._move_rule_up(rule_id), index > 0),
                ("▼", lambda: self._move_rule_down(rule_id), index < total - 1)):
            widgets.button(actions, theme, text, command, "ghost", small=True, padx=5,
                           state="normal" if allowed else "disabled").pack(side="left")
        widgets.button(actions, theme, "✕", lambda: self._delete_rule(rule_id),
                       "danger", small=True, padx=8).pack(side="left", padx=(6, 0))

        name = tk.Label(top, text=rule.get("name", "Fără nume"), font=FONT_BODY_BOLD,
                        bg=theme["bg_card"], anchor="w",
                        fg=theme["fg_primary"] if enabled else theme["fg_muted"])
        name.pack(side="left", fill="x", expand=True)

        info = tk.Label(card, text=describe_rule(rule), font=FONT_SMALL, anchor="w",
                        justify="left", bg=theme["bg_card"], fg=theme["fg_secondary"])
        info.pack(fill="x", pady=(6, 0))
        info.bind("<Configure>",
                  lambda e: e.widget.configure(wraplength=max(200, e.width - 4)))

        chips = tk.Frame(card, bg=theme["bg_card"])
        chips.pack(fill="x", pady=(6, 0))
        for text, dot in self._chips(rule):
            widgets.chip(chips, theme, text, dot).pack(side="left", padx=(0, 6))

        for widget in (card, top, name, info, chips):
            widget.bind("<Double-Button-1>", lambda _e, r=rule: self._edit_rule(r))

    @staticmethod
    def _chips(rule: Dict[str, Any]):
        """(text, culoare) pentru ce desenează regula."""
        chips = []
        cue = rule.get("visual_cue", {})
        if probe_engine.uses_conditions(rule):
            # Regulile pe câmpuri desenează marcajele lor, nu reperul clasic.
            for mark in (rule.get("marks") or [])[:4]:
                shape = probe_engine.SHAPES.get(mark.get("shape", "box"), "Marcaj")
                chips.append((f"{shape.split(' (')[0]} pe {mark.get('target') or 'fereastră'}",
                              mark.get("color", "#E60000")))
        else:
            if cue.get("box_enabled", True):
                chips.append(("Chenar", cue.get("border_color", "#FF0000")))
            if cue.get("arrow_enabled", True):
                symbol = ARROWS.get(cue.get("arrow_direction", "down"), "⬇")
                chips.append((f"Săgeată {symbol}", cue.get("arrow_color", "#FF0000")))
            badge = str(cue.get("badge_text", "⚠️ ATENȚIE"))
            if cue.get("badge_enabled", True) and badge:
                chips.append((badge[:32], cue.get("badge_bg", "#D90429")))

        if rule.get("steps"):
            chips.append((_count(len(rule["steps"]), "pas", "pași") + " în timp", ""))
        duration = cue.get("duration_sec", 0)
        chips.append((f"{duration} s" if duration > 0 else "Permanent", ""))
        return chips

    # ── Acțiuni ──────────────────────────────────────────────────────────────

    def _move_rule_up(self, rule_id: str) -> None:
        """Mută o regulă mai sus în ordinea de execuție."""
        if self.cfg.move_rule_up(rule_id):
            self.on_rules_changed()
            self.refresh_rules_list()

    def _move_rule_down(self, rule_id: str) -> None:
        """Mută o regulă mai jos în ordinea de execuție."""
        if self.cfg.move_rule_down(rule_id):
            self.on_rules_changed()
            self.refresh_rules_list()

    def _toggle_rule(self, rule_id: str) -> None:
        self.cfg.toggle_rule(rule_id)
        self.on_rules_changed()
        self.refresh_rules_list()

    def _add_rule(self) -> None:
        RuleEditorDialog(self.root, self.theme_name, None, self._on_rule_saved, on_test_cue=self.on_test_cue)

    def _edit_rule(self, rule: Dict[str, Any]) -> None:
        RuleEditorDialog(self.root, self.theme_name, rule, self._on_rule_saved, on_test_cue=self.on_test_cue)

    def _on_rule_saved(self, rule: Dict[str, Any]) -> None:
        rule_id = rule.get("id")
        if not rule_id or not self.cfg.get_rule_by_id(rule_id):
            self.cfg.add_rule(rule)
        else:
            self.cfg.update_rule(rule_id, rule)
        self.on_rules_changed()
        self.refresh_rules_list()

    def _delete_rule(self, rule_id: str) -> None:
        if messagebox.askyesno("Confirmare", "Sigur doriți să ștergeți această regulă?", parent=self.root):
            self.cfg.delete_rule(rule_id)
            self.on_rules_changed()
            self.refresh_rules_list()

    def _open_settings(self) -> None:
        SettingsDialog(self.root, self.cfg, self._on_settings_updated,
                       browser_status=self.browser_status)

    def _on_settings_updated(self) -> None:
        if self.on_settings_changed:
            self.on_settings_changed()
        new_theme = self.cfg.get_setting("theme", "dark")
        if new_theme != self.theme_name:
            self.theme_name = new_theme
            self.theme = get_theme(new_theme)
            self._build_ui()
            self.refresh_rules_list()

    def _toggle_theme(self) -> None:
        new_theme = "light" if self.theme_name == "dark" else "dark"
        self.cfg.set_setting("theme", new_theme, auto_save=True)
        self._on_settings_updated()

    def _handle_toggle_pause(self) -> None:
        self.on_toggle_pause()
        self.sync_pause()

    def show(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide(self) -> None:
        self.root.withdraw()
