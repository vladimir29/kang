---
name: harta-reveal
description: Folosește acest skill pentru orice lucru la harta orașului din KANG (misiunea „Aprinde orașul”) - alegerea și mutarea punctelor de pe hartă, fișierul formei (server/shapes/kang.json), desenul trasat peste hartă (primele linii, apoi bufnița), reveal-ul în doi pași, fasciculul de lumină, sunetul de la reveal, uneltele din server/tools și verificarea lor. Se aplică și când se cere o formă nouă (alt desen, alt oraș) sau o corectură pe desen.
license: proprietar (echipa KANG, HACKSTAGE 2026)
compatibility: opencode
metadata:
  zona: server/city.py, server/city_shape.py, server/city_pages.py, server/shapes, server/tools
  limba: ro
---

# Harta orașului și reveal-ul

Acest skill descrie cum sunt alese punctele, cum se face desenul de pe hartă și cum se verifică totul.
Urmează pașii în ordine. Nu sări peste „Verificare”. Toate comenzile se rulează din folderul `server/`.

## 1. Ce face harta

- Fiecare fan primește un singur punct de pe harta Bucureștiului și îl aprinde când ajunge acolo.
- Când destule puncte sunt aprinse (pragul), echipa pornește **reveal-ul în doi pași**:
  1. **Primele linii**: câteva linii albe se trasează peste puncte. Nu spun încă ce animal e.
  2. **Forma finală**: după o numărătoare, restul liniilor completează bufnița, harta se stinge și un
     fascicul de lumină trece de la stânga la dreapta prin contur.
- Trucul: aceleași puncte susțin ambele desene. Punctele singure nu trebuie să trădeze desenul final.

## 2. Fișierele

| Fișier | Rol |
|---|---|
| `server/shapes/kang.json` | forma: puncte, nume de locuri, durate, mărime, `traces` |
| `server/shapes/kang-trasee.json` | liniile desenului (făcut de unealtă, nu se scrie de mână) |
| `server/shapes/sursa/` | desenele originale, 1600×1600 px: `puncte.png`, `intermediar.jpg`, `bufnita.png` |
| `server/city_shape.py` | încarcă forma, o așază peste oraș, calculează amprenta (digest) |
| `server/city.py` | misiunea: aprinderea punctelor, pragul, reveal-ul, simularea, cheia echipei |
| `server/city_pages.py` | pagina hărții (MapLibre), trasarea pe canvas, fasciculul, sunetul |
| `server/tools/*.py` | uneltele de mai jos |
| `docs/02-harta-si-reveal.md` | cerințe, decizii, jurnal |

Pagini: `/city` (ecranul mare), `/city/map?mode=embed` (în aplicație), `/city/control` (telecomanda echipei).

## 3. Sistemul de coordonate

- Desenul stă într-un **pătrat 0..100 pe 0..100**. `x` crește spre dreapta (est), `y` crește în jos (sud).
- Pătratul are `size_m` metri pe latură (acum 9000) și e centrat pe `MISIUNI_CITY_CENTER`
  (implicit `44.4355,26.1025`, centrul Bucureștiului). O unitate = `size_m / 100` metri (acum 90 m).
- Din unități în coordonate geografice (`city_shape.py`, funcția `place`):
  `lat = lat0 - (y - 50) * (size_m / 100) / 111320`
  `lng = lng0 + (x - 50) * (size_m / 100) / (111320 * cos(lat0))`
- Din pixelii desenelor sursă (1600 px) în unități: împarți la 16.

## 4. Strategia punctelor

Reguli după care se aleg și se judecă punctele:

1. **Fiecare punct stă pe o linie a desenului final.** Un punct care nu e pe nicio linie se scoate sau
   se mută pe linie.
2. **Punctele se pun unde țin forma**: capete de linie, colțuri, vârfuri (urechi, cioc, coadă), întâlniri
   de linii. Pe o linie lungă și dreaptă ajunge un punct la capăt și unul la mijloc.
3. **Cam jumătate din puncte stau și pe primele linii** (acum 19 din 34). Așa primele linii par un desen
   întreg, iar restul punctelor nu au încă niciun sens.
4. **Număr**: 30-40 de puncte. Mai puține dau o formă grosieră, mai multe se aglomerează. Un fan = un punct.
5. **Distanță**: ideal peste 300 m între două puncte (raza de aprindere e 150 m). Unealta de verificare
   arată perechile mai apropiate.
6. **Pragul** e 80% (`threshold_percent`): la 34 de puncte, 28.
7. **Nume de locuri**: fiecare punct primește numele celui mai apropiat loc cunoscut (OpenStreetMap,
   în 300 m). Se schimbă doar numele, nu poziția. Un punct fără loc în rază rămâne „Punctul N”.
8. **Testul formei**: arată doar punctele unor oameni care nu știu desenul și întreabă „ce vezi?”.
   Dacă ghicesc bufnița, punctele trădează prea mult.

### Cum se obțin punctele dintr-un desen

Punctele se desenează ca pete negre pe fond alb, în `shapes/sursa/puncte.png`, pe același pătrat cu desenele.

```bash
.venv/Scripts/python.exe tools/extract_points.py                          # doar le arată
.venv/Scripts/python.exe tools/extract_points.py --write shapes/kang.json # le scrie în formă
```

Numele ies `p01`, `p02`… de sus în jos. Cu `--write` se păstrează restul fișierului (centru, mărime, nume).

**Nu rula `--write` peste `shapes/kang.json`.** Punctele de acolo au corecturi făcute de mână după
extragere (puncte scoase, mutate pe linii, adăugate la capete de linie), iar `--write` le-ar înlocui cu
cele din imagine. `--write` e pentru o formă nouă, într-un fișier nou.

### Cum se mută, se adaugă sau se scoate un punct

Editezi `points` în `shapes/kang.json` (coordonate în unități, două zecimale). La adăugare, dai un nume
nou (`p39`), nu refolosi un nume scos. Apoi pui numele locului:

```bash
.venv/Scripts/python.exe tools/snap_points.py shapes/kang.json --dry-run   # arată ce ar scrie
.venv/Scripts/python.exe tools/snap_points.py shapes/kang.json             # scrie doar numele lipsă
```

`snap_points.py` face o singură cerere la Overpass. Dacă răspunde cu 502 sau 504, mai rulezi o dată.

**ATENȚIE, amprenta (digest):** orice schimbare la `points`, `size_m`, `decoys` sau `threshold_percent`
schimbă amprenta formei. La următoarea pornire serverul reface punctele și **harta se stinge** (punctele
aprinse se pierd). Înainte de așa ceva faci o copie a bazei `server/data/misiuni.db` și anunți echipa.
Nu schimbă amprenta: `places`, `timeline_s`, `two_step`, `traces`, `images`, `note`.

## 5. Desenul (traseele)

Harta nu afișează imagini. Trasează linii luate din `shapes/kang-trasee.json`:
`middle` = primele linii, `owl` = restul desenului final, `dots` = pete pline (pupilele, `[x, y, raza]`),
`stroke` = grosimea liniei. Totul în unități 0..100.

Traseele se fac din desenele sursă, în doi pași, cu unelte:

1. `tools/make_overlays.py`, funcția `build()`, aplică **corecturile** peste desenele sursă. Corecturile
   sunt liste la începutul fișierului, în unități:
   - `CUT`: bucăți șterse din primele linii. Fiecare e `((x1, y1), (x2, y2), raza)`, o capsulă între două puncte.
   - `ADD_FROM_OWL`: bucăți copiate din bufniță în primele linii, tot capsule.
   - `BOWL`, `LAYERS`: arcele de pe burta bufniței (curbe prin puncte date).
2. `tools/make_traces.py` scoate scheletul liniilor (subțiere Zhang-Suen), le leagă în trasee, taie
   cioturile, netezește și simplifică. Ce e sub desenul primelor linii devine `middle`, restul `owl`.

```bash
PYTHONIOENCODING=utf-8 python tools/make_traces.py ../../previzualizare-trasee.png
```

- Cere un Python cu **Pillow, numpy și scipy** (mediul serverului nu are numpy și scipy; folosește
  Python-ul sistemului sau un mediu separat). Nu adăuga numpy în `requirements.txt`.
- Argumentul e imaginea de previzualizare. Dă o cale în afara repo-ului și **uită-te la ea**: stânga
  arată primele linii, dreapta tot desenul, cu punctele și numerele lor peste.
- Rezultatul bun de acum: 16 trasee `middle`, 34 trasee `owl`, 2 pete.

Ca să corectezi desenul (un ciot, o linie în plus, o linie lipsă): schimbi listele din
`make_overlays.py`, rulezi `make_traces.py`, te uiți la previzualizare. Nu edita `kang-trasee.json` de mână.

## 6. Reveal-ul în doi pași

Durate, în secunde, în `timeline_s` din `kang.json`:

| Cheie | Acum | Ce e |
|---|---|---|
| `countdown` | 0 | numărătoare înaintea primelor linii |
| `kangaroo` | 5 | cât durează trasarea primelor linii |
| `final_countdown` | 5 | numărătoarea dinaintea formei finale |
| `owl` | 6 | trasarea restului desenului |
| `fade` | 2 | harta se stinge |
| `beam` | 5 | fasciculul de lumină |

Server (`city.py`), toate cu antetul `X-Admin-Key`:

- `POST /api/city/reveal` pornește primele linii. Apăsat din nou, o ia de la capăt.
- `POST /api/city/reveal/final` pornește forma finală. Clipa ei:
  `final_at = max(acum + 1500 ms + final_countdown, sfârșitul primelor linii)`. Cele 1500 ms sunt răgazul
  ca mesajul să ajungă la toate ecranele.
- `POST /api/city/reveal/clear` șterge desenul și lasă punctele. `POST /api/city/reset` stinge tot.
- `POST /api/city/sim/start` cu `{"seconds": 5, "until_percent": 100}` aprinde puncte singur, pentru probe.
- Traseele `owl` și `dots` **nu se trimit** paginilor înainte de a doua declanșare (`reveal/final`). Nu
  schimba asta: altfel desenul final se poate citi din browser înainte de reveal.

Pagină (`city_pages.py`), pe canvasul `#fx` de deasupra hărții:

- `frame()` calculează faza din ceasul serverului (`Date.now() + reveal.offset`), deci toate ecranele
  sunt în aceeași clipă, și cele care intră târziu.
- `buildPieces()` taie traseele în bucăți de cel mult 9 unități. Fiecare bucată primește la întâmplare un
  sens, o clipă de pornire și o durată (20-40% din fază). Generatorul pornește din `reveal.at`, deci
  **ordinea e la întâmplare, dar aceeași pe toate ecranele**.
- `drawFx()` desenează fiecare bucată cu `setLineDash([parte, 1e5])`: așa linia „crește”. Pupilele apar
  în ultimele 20% din fază. Linii albe, capete rotunde, puțină strălucire.
- `fxProj()` duce unitățile în pixeli după trei colțuri ale pătratului, proiectate de hartă. Desenul
  rămâne lipit de hartă la mutare și zoom.
- `drawBeam()`: desenul întreg se ține pe o pânză mică (384 px). Se maschează cu un gradient radial în
  jurul sursei de lumină, care merge de la stânga la dreapta, apoi se desenează de 46 de ori, din ce în ce
  mai mare, cu `globalCompositeOperation = 'lighter'`. Asta dă razele care ies prin contur.

## 7. Sunetul

Doar pe ecranul mare (`/city`), după un click pe „Pornește sunetul” (browserul nu lasă sunet fără click).

- Piesa: `server/static/audio/reveal-muzica.mp3`. Momentele ei sunt în `reveal-muzica.json`:
  `loop_start`/`loop_end` (bucla de pregătire), `lead_at` (lovitura dinaintea dropului), `drop_at`.
- `syncSound()` pune dropul exact la `final_at`, pe ceasul audio (`AudioContext.currentTime`), nu cu
  `setTimeout`. Cine intră târziu aude direct dropul. După ștergere revine bucla.
- Dacă schimbi piesa, măsori din nou momentele și schimbi doar JSON-ul. `tools/make_reveal_music.py`
  generează o piesă nouă și **costă bani la fiecare rulare**: nu-l rula fără acordul echipei.
- Fără nume de artiști sau de piese în prompt. Piesa trebuie să fie originală.

## 8. Verificare (obligatorie înainte de commit)

1. Forma:

```bash
.venv/Scripts/python.exe tools/check_shape.py
```

Trebuie să se termine cu „gata: fără probleme”. Notează amprenta: dacă s-a schimbat, vezi ATENȚIE din §4.

2. Codul: `.venv/Scripts/python.exe -m py_compile city.py city_shape.py city_pages.py`

3. Server de probă, pe alt port și cu altă bază (nu atinge serverul de lucru de pe 8000 și baza lui):

```bash
MISIUNI_AI_OFF=1 MISIUNI_CLIPS_AUTORENDER=0 MISIUNI_ADMIN_KEY=proba-locala MISIUNI_DB="$TEMP/harta-proba.db" \
  .venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8010
```

În PowerShell pui variabilele cu `$env:MISIUNI_AI_OFF = '1'` etc. Pe macOS/Linux e `.venv/bin/python`.

4. Mersul complet, din alt terminal (deschide întâi `http://127.0.0.1:8010/city` în browser):

```bash
K="X-Admin-Key: proba-locala"; U=http://127.0.0.1:8010/api/city
curl -s -X POST $U/sim/start -H "$K" -H "Content-Type: application/json" -d '{"seconds":3,"until_percent":100}'
curl -s -X POST $U/reveal -H "$K"          # primele linii se trasează în 5 s
curl -s -X POST $U/reveal/final -H "$K"    # numărătoare 5..1, bufnița, stingere, fascicul
curl -s -X POST $U/reveal/clear -H "$K"    # desenul dispare, punctele rămân
```

Ce trebuie să vezi: liniile trec prin puncte; fără cioturi; înainte de `reveal/final` nu apare nimic din
bufniță; la final desenul e alb pe fond întunecat. `curl -s $U -H "$K"` arată starea: înainte de
`reveal/final`, `reveal.traces` are doar `corners`, `middle` și `stroke`; după, apar și `owl` și `dots`.
Fără antetul cu cheia, comenzile răspund 403.

5. Ca să oprești animația într-o clipă anume (pentru o captură), în consola browserului:

```js
const t0 = Date.now(); Date.now = () => t0;   // îngheață ceasul paginii
lastKey = ''; clearTimeout(timer); timer = 0; frame();
```

6. Oprești serverul de probă și ștergi previzualizările și capturile făcute. Dacă ai umblat la aplicația
   Expo: `npx tsc --noEmit` și `npx expo lint` în `app/`.

## 9. Reguli de lucru

- Lucrează pe o ramură a ta (`harta/<ce-faci>`), cu commituri mici, apoi cere unirea în `main`. Comiți doar
  fișierele tale, cu `git add <fișier>`, niciodată `git add -A`.
- Mesajele de commit: în română, fără diacritice, încep cu „Harta: ”.
- Nu comite nimic din `server/data/` (baza, cheile). Nu scrie chei în cod, în docs sau în chat.
- Nu genera clipuri și nu chema modele plătite în probe: `MISIUNI_AI_OFF=1` și `MISIUNI_CLIPS_AUTORENDER=0`.
- După o schimbare, adaugi un rând în jurnalul din `docs/02-harta-si-reveal.md` (§7). Nu schimba ce e
  marcat `[DECIS]`; propunerile se scriu cu `[PROPUS]`.
- MapLibre e servit din `server/static/vendor`, nu de pe un CDN. Nu muta asta: în sală internetul poate pica.
- Spune ce ai verificat și ce nu. „Am încercat doar în browser pe PC” e un răspuns bun; „merge” fără probă nu e.

## 10. Capcane cunoscute

- Punct mutat = amprentă nouă = hartă stinsă la repornire. Fă copia bazei înainte.
- `make_traces.py` cu Python-ul serverului dă eroare de import (lipsește numpy). Folosește alt Python.
- Pe Windows, fără `PYTHONIOENCODING=utf-8` uneltele pot crăpa la afișarea diacriticelor.
- Linia pare ruptă la o întâlnire: e o bucată scurtă trecută greșit la `owl` sau `middle`. Se repară din
  corecturi (`CUT`, `ADD_FROM_OWL`), nu din JSON.
- Pagina ține desenul în memorie după `reveal.at`. După ce schimbi traseele, reîncarcă pagina.
- Locația în browser merge doar pe https sau pe `localhost`. În modul demo (`MISIUNI_CITY_DEMO`, implicit
  pornit) punctul se aprinde și fără locație.
- Numărul mare al numărătorii stă peste desen. E cunoscut și nerezolvat.
