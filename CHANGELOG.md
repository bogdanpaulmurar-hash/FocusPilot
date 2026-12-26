# CHANGELOG — FocusPilot

## 2026-12-26
- Performanță (măsurat pe Linux cu date sintetice): evaluarea a 8 reguli pe 2500 de elemente scade de la ~200 ms la ~24 ms; marcajele fără pulsare nu se mai redesenează (0,43 → 0,12 ms procesor pe tic, cu pulsare 0,56 → 0,40).
- Interfață refăcută: fereastră principală cu carduri, editor pe file cu butoanele mereu vizibile, stil comun pentru ambele teme.
- Reparat: editorul tăia câmpurile și butoanele din dreapta; schimbarea temei recolora doar lista; pauza pornită din tray sau de la pornire apărea ca „activă”; derularea în editor mișca și lista principală; în Setări butonul de salvare putea ieși din ecran.
- Scos: butonul „Testează Repere Vizuale (Demo)” din fereastra principală (rămâne în tray și pe fiecare regulă), cod fără apelanți, setarea nefolosită `sound_alert`, fișierele `PROMPT_MASTER*` (rămân în istoricul git).
- Teste: 200 Python + 20 JavaScript, trecute.

## 2026-10-27
- Injectare directă în browser prin CDP, pornită din Setări → Browser: livrează userscript-ul generat în toate taburile Chrome / Edge, fără extensie; reaplicat în taburile noi, după navigare și după salvarea regulilor, cu stare vizibilă în setări. Userscript-ul nu se mai dublează la reinjectare. Teste: 190 Python (2 pe browser real) + 20 JavaScript, trecute.
- `config.json` și userscript-ul generat ies din repo (conțin URL-uri interne); în repo rămâne `config.example.json`, cu reguli fictive.
- Testele userscript generează un script temporar din `config.example.json`, deci trec pe o clonă curată, fără configurația locală.
- Teste: `python tests/run_all.py` — 172 Python + 20 JavaScript, toate trecute.
- `.gitignore` acoperă și jurnalele rotite (`focuspilot_log.txt.*`). Teste: 172 Python + 20 JavaScript, trecute.
