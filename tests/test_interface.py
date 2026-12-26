"""
Teste pentru interfață și pentru desenarea formelor.

Rulare:   python tests/test_interface.py

Testele pe ferestre reale au nevoie de tkinter și de un ecran (pe Linux:
`xvfb-run -a python tests/test_interface.py`); fără ele se sar.
"""

import os
import sys
import json
import shutil
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import test_probe_engine                                   # noqa: E402,F401  (dublurile win32)

sys.modules.setdefault("winreg", types.ModuleType("winreg"))

try:
    import tkinter as tk
except ImportError:                                        # doar pentru ShapeWindow
    tk = types.ModuleType("tkinter")
    tk.Misc = tk.Canvas = tk.Label = tk.Toplevel = object
    tk.TclError = Exception
    sys.modules["tkinter"] = tk

from ui import shape_overlay                               # noqa: E402


class TestRedesenare(unittest.TestCase):
    """Bucla de pulsare nu trebuie să atingă formele care nu s-au schimbat."""

    def setUp(self):
        patches = [mock.patch.object(shape_overlay.tk, "Toplevel", mock.MagicMock()),
                   mock.patch.object(shape_overlay, "make_passthrough")]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.shape = shape_overlay.ShapeWindow(None)
        self.bar = {"kind": "solid", "rect": (10, 10, 100, 3), "color": "#FF0000"}

    def test_aceeasi_forma_se_deseneaza_o_singura_data(self):
        for _ in range(20):
            self.shape.draw(dict(self.bar))
        self.assertEqual(self.shape.window.geometry.call_count, 1)

    def test_forma_mutata_se_redeseneaza(self):
        self.shape.draw(dict(self.bar))
        self.shape.draw(dict(self.bar, rect=(10, 40, 100, 3)))
        self.assertEqual(self.shape.window.geometry.call_count, 2)

    def test_forma_ascunsa_reapare(self):
        self.shape.draw(dict(self.bar))
        self.shape.hide()
        self.shape.draw(dict(self.bar))
        self.assertEqual(self.shape.window.deiconify.call_count, 2)


def _display_available() -> bool:
    if not hasattr(tk, "TkVersion"):
        return False
    try:
        tk.Tk().destroy()
        return True
    except tk.TclError:
        return False


@unittest.skipUnless(_display_available(), "fără tkinter sau fără ecran")
class TestFerestre(unittest.TestCase):

    def setUp(self):
        from core.config_manager import ConfigManager
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        shutil.copy(os.path.join(ROOT, "config.example.json"), folder)
        self.cfg = ConfigManager(folder)
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)

    def _main_window(self):
        from ui.main_window import MainWindow
        return MainWindow(self.root, self.cfg, lambda: None, lambda r: None,
                          lambda: True, lambda: None)

    def _widgets(self, parent):
        for child in parent.winfo_children():
            yield child
            yield from self._widgets(child)

    def test_butoanele_executa_comanda_la_clic_si_dupa_schimbarea_temei(self):
        """Stilul de hover nu trebuie să strice clicul real pe buton."""
        window = self._main_window()
        window._toggle_theme()
        clicks = []
        window.btn_pause.configure(command=lambda: clicks.append(1))
        self.root.deiconify()
        self.root.update()
        base = window.btn_pause.cget("bg")
        for event, extra in (("<Enter>", {}), ("<ButtonPress-1>", {}),
                             ("<ButtonRelease-1>", {}), ("<Leave>", {})):
            window.btn_pause.event_generate(event, x=5, y=5, **extra)
            self.root.update()
        self.assertEqual(clicks, [1])
        self.assertEqual(window.btn_pause.cget("bg"), base)

    def test_pauza_de_la_pornire_se_vede(self):
        self.cfg.set_setting("global_enabled", False, auto_save=False)
        window = self._main_window()
        self.assertIn("Reia", window.btn_pause.cget("text"))
        self.assertIn("pauză", window.lbl_status.cget("text"))

    def test_schimbarea_temei_recoloreaza_toata_fereastra(self):
        from ui.theme import get_theme
        self.cfg.set_setting("theme", "dark", auto_save=False)
        window = self._main_window()
        window._toggle_theme()
        dark = get_theme("dark")
        old = {dark["bg_main"].lower(), dark["bg_card"].lower()}
        ramase = [w for w in self._widgets(self.root)
                  if "bg" in w.keys() and str(w.cget("bg")).lower() in old]
        self.assertEqual(ramase, [])

    def test_editorul_nu_taie_campurile_din_dreapta(self):
        from ui.rule_editor_dialog import RuleEditorDialog
        editor = RuleEditorDialog(self.root, "dark", self.cfg.get_rules()[0],
                                  lambda r: None)
        for _ in range(3):
            self.root.update()
        right = editor.dialog.winfo_rootx() + editor.dialog.winfo_width()
        for widget in (editor.ent_name, editor.ent_url, editor.btn_add_criterion):
            self.assertTrue(widget.winfo_ismapped())
            self.assertLessEqual(widget.winfo_rootx() + widget.winfo_width(), right)

    def test_salvarea_fara_modificari_pastreaza_regula(self):
        """Rearanjarea pe file nu trebuie să schimbe ce se salvează."""
        from ui.rule_editor_dialog import RuleEditorDialog
        with open(os.path.join(ROOT, "examples", "reguli_exemplu.json"),
                  encoding="utf-8") as handle:
            data = json.load(handle)
        for rule in (data if isinstance(data, list) else data["rules"]):
            editor = RuleEditorDialog(self.root, "light", rule, lambda r: None)
            saved = editor._get_current_rule_snapshot()
            editor.dialog.destroy()
            self.assertEqual(saved["trigger"]["search_text"],
                             rule.get("trigger", {}).get("search_text", ""))
            self.assertEqual([p["name"] for p in saved.get("probes", [])],
                             [p["name"] for p in rule.get("probes", [])])
            self.assertEqual(len(saved.get("marks", [])), len(rule.get("marks", [])))


if __name__ == "__main__":
    unittest.main(verbosity=2)
