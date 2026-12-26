# FocusPilot — context pentru sesiunile de lucru

Reguli generale (v1.1; textul complet: repo `dev-framework`, GLOBAL_RULES.md):
- Răspunde în română, scurt; rezultatul primul; spune ce nu ai putut verifica.
- Lucrează în etape mici: citește doar ce trebuie (caută, apoi deschide porțiunea), scrie doar funcțiile modificate, plan de 3–5 rânduri înainte de schimbări mari.
- După fiecare etapă rulează testele proiectului și notează în CHANGELOG.md.
- Parolele și cheile stau în keyring sau variabile de mediu; documentația vizibilă omite numele angajatorului, e-mailurile de firmă, ID-urile și numerele interne.
- Aplicații Windows: Python cu `pythonw`, tray, fără `.exe`; respectă DevPilot (`DEVPILOT_MANAGED`, `DEVPILOT_SUPPRESS`).
- Git: GitHub e sursa de adevăr; un singur laptop o dată; commit și push înainte de schimbarea laptopului; lasă Drive să termine sincronizarea.

Formatare condițională vizuală peste orice suprafață de lucru: detectează text
sau valori pe ecran și desenează chenare, cercuri, highlight, săgeți și badge-uri
peste browser sau aplicații desktop. Ce face formatarea condițională în Excel,
dar peste ecran.

**Platformă:** Windows. Depinde de `pywin32`, `uiautomation` și Tkinter.
Testele rulează oriunde: modulele `win32*` și `uiautomation` sunt înlocuite cu
dubluri, iar textul „citit de pe ecran" e furnizat direct de test.

---

## Verificare — rulează asta la fiecare modificare

```bash
python tests/run_all.py          # 200 teste Python + 20 JavaScript
```

Separat, când lucrezi punctual:

```bash
python tests/test_rule_engine.py    # filtre, condiții text, geometrie
python tests/test_probe_engine.py   # câmpuri, operatori, marcaje
python tests/test_examples.py       # regulile din GHID_REGULI.md
python tests/test_interface.py      # ferestre (pe Linux cu xvfb-run) și redesenare
python tests/test_browser_injection.py  # injectarea CDP; 2 teste pe browser real
node   tests/test_userscript.js     # logica din userscript-ul generat
```

Cele 2 teste pe browser real se sar fără pachetul `playwright` sau fără
Chrome / Edge. Un browser anume se indică cu `FOCUSPILOT_TEST_CHROME=<cale>`.

`test_examples.py` trece regulile din documentație prin motorul real. Dacă
modifici schema de reguli și el cade, documentația a rămas în urmă — nu
dezactiva testul, actualizează ghidul.

---

## Hartă

| Fișier | Rol |
|---|---|
| `FocusPilot.pyw` | punct de intrare, jurnal, ciclu de viață |
| `core/rule_engine.py` | filtre de fereastră, condiții text, geometrie; **citirea arborelui de accesibilitate** |
| `core/probe_engine.py` | câmpuri numite, operatori, condiții, rezolvarea marcajelor, validare |
| `core/mark_geometry.py` | marcaj → primitive de desen; conversia regulilor clasice. **Fără importuri de interfață** — de aici testabilitatea |
| `core/monitor_engine.py` | firul de scanare, enumerarea ferestrelor, citirea URL-ului |
| `core/config_manager.py` | `config.json`, thread-safe; la prima pornire îl creează din `config.example.json` |
| `ui/shape_overlay.py` | ferestrele care desenează efectiv |
| `ui/overlay_cue.py` | orchestrarea reperelor, animația de pulsare |
| `ui/widgets.py` | stilul comun (ttk, hover, rotiță) și componentele; culorile în `ui/theme.py` |
| `ui/condition_builder.py` | panoul de câmpuri / condiții / marcaje |
| `ui/rule_editor_dialog.py` | editorul de reguli, diagnosticarea live |
| `ui/interactive_picker.py` | selectorul de pe ecran (zonă sau punct) |
| `integrations/userscript_generator.py` | generează userscript-ul Tampermonkey; `build_userscript` dă și versiunea |
| `integrations/playwright_highlighter.py` | injectează același script prin CDP, pe fir propriu (`CdpInjector`) |

Documentația pentru utilizator: `GHID_REGULI.md`. Exemple: `examples/reguli_exemplu.json`.

---

## Două modele de reguli, ambele trebuie să funcționeze

**Clasic** — `trigger.search_text` + `visual_cue`. Un text apare → se marchează.

**Pe condiții** — `probes` + `conditions` + `marks`. Modelul Excel: câmpuri
numite, condiții pe ele, marcaje pe câmpuri. `probe_engine.uses_conditions()`
decide ce cale se folosește.

Regulile existente din `config.json` sunt în format clasic. **Orice schimbare de
schemă trebuie să le lase funcționale** — sunt reguli reale, de lucru.

`config.json` e local și ignorat de git (conține URL-uri interne, repo-ul e
public); la fel userscript-ul generat din el. În repo stă `config.example.json`,
cu domenii fictive — un test verifică asta. Nu pune valori reale în exemplu, în
teste sau în documentație.

---

## Invariante — se încalcă ușor și strică lucruri

**Chenarul = patru bare opace, nu un dreptunghi transparent.** O suprafață opacă
rămâne vizibilă peste conținutul accelerat GPU din Chrome și Edge, unde
transparența DWM nu e redată corect. Vezi `mark_geometry.expand_mark`.

**Forma neschimbată nu se redesenează.** `ShapeWindow.draw` iese dacă primitiva e
aceeași și fereastra e vizibilă; bucla de pulsare o cheamă de ~7 ori pe secundă.

**Click-through cere `WS_EX_LAYERED` împreună cu `WS_EX_TRANSPARENT`.** Singur,
`WS_EX_TRANSPARENT` nu oprește testarea la click. Plus `WS_EX_NOACTIVATE`, altfel
overlay-ul fură focusul din câmpul în care scrie utilizatorul.

**Bucla de animație nu apelează `deiconify` / `lift` / `focus`.** Reaplicate la
fiecare tic pe mai multe ferestre, mută focusul și produc pâlpâire.

**UI Automation e COM și scanarea rulează pe fir de fundal.** `_ensure_com_initialized()`
trebuie apelat pe firul respectiv, altfel orice apel UIA eșuează — simptom tipic:
detecția funcționează în dialogul de diagnostic (fir principal) dar nu în
monitorizare.

**Arborele de accesibilitate se citește O DATĂ pe fereastră, cu limită de noduri
și cache.** `capture_window_text()` deservește toate regulile și toate criteriile
dintr-un ciclu. O pagină web are zeci de mii de noduri; o căutare per criteriu
saturează procesorul.

**Potrivirea de șabloane imagine e scumpă** (captură pe tot spațiul virtual +
OpenCV). Are cache propriu; nu o apela în buclă.

**Scriptul de browser există o singură dată: `USERSCRIPT_TEMPLATE`.** Injectarea
CDP livrează exact acest script, nu o copie. Scriptul se înregistrează în
`window.__focuspilot` cu versiunea regulilor; o a doua injectare cu aceeași
versiune nu face nimic, cu alta curăță marcajele vechi. CDP șterge la
dezactivare doar instanța marcată `injectedBy = 'cdp'`, nu pe cea din
Tampermonkey. Apelurile Playwright se fac doar pe firul `CdpInjector`.

**Jurnalul nu se scrie la fiecare redare.** Nivelul e INFO, cu rotație la 2 MB.
`FOCUSPILOT_DEBUG=1` ridică la DEBUG.

---

## Localizarea câmpurilor: etichetă vs coordonate

`text_near` (valoarea de lângă o etichetă) se recaută la fiecare scanare, deci
**urmărește elementul la scroll**. Asta e varianta implicită și cea recomandată
în documentație.

`screen_point` / `screen_region` sunt coordonate fixe: corecte doar pentru ce stă
mereu în același loc (bare de status, panouri fixe). Dacă pagina derulează,
punctul arată spre alt element. Nu promova coordonatele ca implicite.

Toleranțele de proximitate din `_read_near_label` se leagă de **dimensiunea
etichetei**, nu de valori fixe: o toleranță fixă prinde rânduri sau coloane
vecine, iar câmpul citește valoarea greșită — cel mai rău fel de eroare aici.

---

## Unde se desenează

Prima variantă disponibilă:

1. Elementul găsit prin UI Automation — urmărește scroll-ul.
2. Șablonul imagine, dacă e pe ecran.
3. Coordonatele salvate în regulă.

Varianta 3 **doar** când potrivirea a venit din text sau titlu. Dacă regula s-a
potrivit exclusiv prin șablon și acesta nu mai e pe ecran, nu se desenează nimic:
elementul s-a mutat. Un marcaj în locul greșit e mai rău decât niciun marcaj —
același principiu în `resolve_marks`, care omite marcajele pe câmpuri nelocalizate.

---

## Convenții

**Comentarii și documentație în română.** Mesajele de commit la fel.

**Comentariile explică DE CE, nu CE.** Unde o linie repară un defect anume,
comentariul spune care era comportamentul greșit — altfel reparația se pierde la
următoarea refactorizare. Exemplu din `monitor_engine`:

```python
# Inițializat ÎNAINTE de try: în varianta anterioară `poll_interval` era
# definit în interiorul blocului try, iar `time.sleep(poll_interval)` de la
# finalul buclei era în afara lui. O excepție la prima iterație lăsa numele
# nelegat, iar UnboundLocalError — neprins — omora firul în silence.
```

**Nimic hardcodat pentru cazuri particulare.** Motorul a conținut o excepție
scrisă în cod pentru cuvântul `"status"` și o lățime implicită care depindea de
numele regulii. O regulă face exact ce spun setările ei.

**Eșecurile se raportează, nu se înghit.** `except Exception: pass` a ascuns două
dependențe lipsă, iar detecția era moartă fără niciun indiciu. Dacă o cale de
detecție nu poate funcționa, utilizatorul trebuie să afle.

**Fără numele angajatorului în documentele vizibile** (README, ghiduri, specificații)
— repo-ul e public. În codul sursă e în regulă.

**Logica separată de interfață.** `core/mark_geometry.py` nu importă tkinter, de
aceea geometria se testează fără GUI. Când adaugi ceva calculabil, pune-l în
`core/`, nu în `ui/`.

---

## Dependențe obligatorii pentru detecție

`uiautomation` și `opencv-python` nu sunt opționale: fără prima, nicio regulă pe
text sau câmpuri nu se declanșează; fără a doua, urmărirea prin șablon eșuează.
Ambele sunt verificate la pornire (`rule_engine.CAPABILITIES`) și lipsa lor e
raportată în interfață.

---

## Stare

Branch de lucru: **`main`** (din 21.10 conține tot ce era pe
`fix/detection-and-stability`, plus reparațiile din 15.10). Branch-ul fix nu mai
primește commit-uri.

De făcut, când apare nevoia:

- istoricul git încă conține `config.json` și userscript-ul cu URL-urile interne
  (scoase din arbore pe 26.10); curățarea cere rescrierea istoricului
- regulile existente referă `assets/rules/snip_*.png`, fișiere care nu există în
  repo; acum cad pe coordonatele salvate, dar merită recapturate

---

## Context comun

Prezentarea proiectelor și lista de erori/modificări sunt în două Google Docs:
**PROIECTE_CONTEXT (live)** și **MODIFICARI_PROIECTE (live)** — citește doar
secțiunea FocusPilot. Ce s-a implementat și confirmat se șterge din MODIFICARI.

## Când se actualizează fișierul

În același commit, când se schimbă comenzile de test, harta fișierelor, schema
regulilor sau când un defect scoate la iveală o invariantă nouă. Nu pentru
funcții obișnuite.
