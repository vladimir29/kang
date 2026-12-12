# 06 · Clipuri și direcție artistică

> **Stare:** merge de la un capăt la altul; starea la zi și pașii următori sunt în `12-handover-momentul-2.md`
> **Demo:** **momentul 2** din prezentare (1:50–3:40)
> **Proprietar:** _de completat_
> **Ultima actualizare:** 2026-12-13
> **Cod:** `server/clips.py`, `server/clips_pages.py`, `server/gemini.py`, `server/omni.py`, `app/src/app/story.tsx`
> **Arhitectură:** `00-arhitectura.md` §3.3, §5, §6, §7, D4–D14

## 1. Ce face

Fanul scrie un comentariu la o piesă. Un judecător AI decide dacă merită un clip și de ce. Dacă merită, un director compune un cadru din comentariu, din lumea vizuală a artistului (Artist Bible) și din ce știe despre piesă (Track Card). Un model de imagine face un keyframe, un model video îl animă 5 secunde, iar ffmpeg lipește piesa și eticheta „AI generated”.

Rezultatul e un clip vertical de 5 secunde, gata de postat, care arată ca piesa, nu ca un prompt generic.

## 2. Stare azi

Fluxul există în cod: `server/clips.py` (comentariu → filtre → regizor → filmare → aprobare), `server/clips_pages.py`
(paginile `/c`, `/wall`, `/artist`), `server/gemini.py` și `server/omni.py` (modelele), plus ecranul
`app/src/app/story.tsx` din aplicație. Misiunea din piesă (`story_comment`) și misiunea de postare a
clipului aprobat (`share_clip`) sunt pe motorul comun de misiuni. `server/ai.py` face altceva: transformă
o propoziție de partener într-o misiune.

Ce rămâne de făcut e ținut în §6 și în jurnalul din §10; starea la zi, pe scurt, e în
`12-handover-momentul-2.md`.

## 3. Ce înseamnă „model specializat”

Nu e un model care se cumpără. E un sistem cu trei straturi:

| Strat | Intrare | Ieșire | Ce face |
|---|---|---|---|
| **Percepție** | text, imagini, video, audio + piesa | Artist Bible + Track Card | înțelege lumea artistului o dată, nu la fiecare clip |
| **Director** | comentariu + Artist Bible + Track Card + starea fanului | shot spec (JSON strict) | alege ce se vede, nu descrie stilul în cuvinte |
| **Condiționare** | shot spec + referințe | keyframe → 5s video → master | modelele care fac pixelii |

Regula centrală: **LLM-ul nu descrie stilul în cuvinte. Alege ce asset de referință condiționează modelul de imagine.** „În stilul lui X” e o compresie cu pierderi; pixelii din moodboard nu sunt.

## 4. Cum funcționează

### 4.1 Fluxul

```
comentariu
   │
   ├─ judge (LLM hosted mic, JSON strict) ──► accepted / rejected + reason_ro
   │
   ├─ director (LLM hosted) ──► shot spec + referință
   │
   ├─ keyframe (FLUX.1 Klein-9b sau schnell) ──► 1 imagine 9:16
   │
   ├─ i2v (LTX-2.5 22B sau LTX-2.3, 121 frames @ 24fps) ──► 5.04s
   │
   └─ master (ffmpeg: 1080×1920, piesa, watermark) ──► clip
```

Worker-ul GPU stă pe vast.ai și întreabă serverul dinspre el (long-poll outbound, 25s). Așa trece de firewall-ul sălii. Clipurile se servesc local din `media/`.

### 4.2 Stările

```
received → judging → accepted ─┬→ queued → rendering → rendered → approved
                  └ rejected    └ (rămâne pe wall, fără clip)
```

Progresul raportat e real: `judecat → compus → animat → masterizat`. Fără procente inventate.

### 4.3 Artist Bible

Construită o dată, cu un wizard de 5 întrebări plus opțional o notă vocală de 30 de secunde. Artistul poate da direcție prin text, imagini, video sau audio.

```json
{
  "world": "noapte urbană, neo-noir, 16mm",
  "palette": ["#0B0B0F", "#C6FF3D", "#FF4D6D"],
  "motifs": ["cagulă", "neoane", "asfalt ud"],
  "camera": ["slow push-in", "handheld micro-shake"],
  "do": ["fețe acoperite", "lumină practică"],
  "dont": ["sânge", "arme", "text pe ecran"],
  "refs": [{ "asset": "ref_02.jpg", "role": "palette", "weight": 0.8 }],
  "negative": "clean, studio, daylight"
}
```

`refs` intră ca **condiționare de imagine**, nu ca text în prompt.

### 4.4 Track Card

| Câmp | Sursă |
|---|---|
| bpm, key | analiză locală (librosa/essentia) |
| energie pe secțiuni | analiză locală |
| `hook_start` | detectare schimbare de energie |
| versuri | Whisper |
| `mood_tags` | LLM peste versuri + energie |

Analiza e locală. Un LLM care ghicește bpm-ul e o halucinație scumpă.

### 4.5 Shot spec

```json
{
  "accepted": true,
  "reason_ro": "Are o imagine concretă și o emoție care se potrivește cu refrenul.",
  "relation": "aligned",
  "dominant": "comment",
  "treatment": null,
  "shot": {
    "subject": "o fată cu cagulă, spate la cameră",
    "action": "se întoarce încet spre lumină",
    "setting": "parcare subterană, neoane",
    "camera": "slow push-in",
    "ref": "ref_02.jpg",
    "motif": "cagulă",
    "audio_in": 42.0
  },
  "safety": { "ok": true, "flags": [] }
}
```

### 4.6 Misiunea de postare a clipului (`share_clip`)

Când artistul aprobă un clip făcut din comentariul unui fan din aplicație, fanul primește o misiune nouă:
să posteze clipul. Nu există înainte de aprobare și nu se vede la alți oameni.

- **Declanșator:** `_decide(clip_id, True)` din `server/clips.py`, în aceeași tranzacție cu aprobarea.
  Funcția `_ensure_share_mission(conn, comment_id, clip_id)` scrie misiunea cu id stabil `share-<comment_id>`,
  config `{clip_id, comment_id, user_id, track_id}`, owner NULL și bonus de grup 0.
- **Valabilitate:** 7 zile de la aprobare (`SHARE_DAYS`). Lista din aplicație o ascunde după expirare
  dacă fanul nu a postat; dacă a postat, rămâne la „făcute” și după cele 7 zile. Proprietarul o poate
  deschide în continuare și vede starea „S-a încheiat”. Respingerea clipului închide misiunea imediat
  (`ends_at = acum`).
- **Puncte:** 40 (`SHARE_POINTS`), constantă ușor de schimbat.
- **Dovada:** butonul „Am postat” trimite `{confirm: true}`. E pe încredere, ca orice misiune `confirm`,
  și se păstrează cu `unverified: true`; serverul verifică doar că clipul există, e aprobat și e al fanului.
- **Ce vede fanul:** în listă, un card întunecat cu icon de play, titlul, textul comentariului (cel mult
  două rânduri) și numărătoarea inversă. În ecranul misiunii, comentariul sursă și clipul, într-un WebView
  de 9:16, de la `GET /clip/{clip_id}` (doar clipuri aprobate; altfel 404).
- **Comentariile anonime** nu primesc misiune: nu au cont căruia să i se dea punctele.

#### 4.6.1 Seed pentru clipurile pregătite

`server/tools/seed_clips.py` pune în bază un folder de clipuri, fără să pornească serverul:

```
clipuri/
  01-ultimul-autobuz/
    clip.mp4
    comentariu.txt
  02-copilaria/
    clip.mp4
    comentariu.txt
```

`comentariu.txt` are primul paragraf comentariul, apoi opțional markerul `stadii:` sau `stages:` cu
cuvintele prin care a trecut: `received, judging, accepted, directing, queued, rendering, rendered,
approved, rejected`. Ultimul cuvânt recunoscut hotărăște starea comentariului și aprobarea clipului
(`approved` → 1, `rendered` → NULL, `rejected` → comentariu respins). Fără marker, stadiile se caută
în tot textul; fără niciun stadiu, clipul intră ca `rendered`.

```powershell
cd server
.venv/Scripts/python.exe tools/seed_clips.py ..\clipuri --user "Fan demo"
.venv/Scripts/python.exe tools/seed_clips.py ..\clipuri --db data/proba.db
```

Id-urile sunt deterministe (`seed-<numele dosarului>`), deci rularea repetată înlocuiește seed-ul vechi.
Orice video `.mp4`, `.mov`, `.m4v` sau `.webm` e acceptat; se copiază în `server/data/media/clips/` cu
extensia originală, ca browserul să-l poată reda. Pentru fiecare clip aprobat se creează și misiunea
de postare. Fără `--db`, unealta scrie în baza de lucru; pentru probă, dă `--db data/proba.db`. Folderul
de conținut real nu e încă în repo; unealta nu depinde de el.

## 5. Contradicții și siguranță

Ierarhia, de la puternic la slab:

```
siguranță > „don't”-ul artistului > comentariu > stare (mood) > obiect (prop)
```

- Comentariul decide **ce se întâmplă**.
- Starea decide **cum e filmat**.
- Obiectul decide **ce e în cadru**.
- `relation` poate fi `aligned` sau `contrast`. `contrast` e permis doar cu un `treatment` concret, într-o propoziție. Fără el, directorul cade pe `aligned`.
- Vârsta și genul nu intră niciodată ca input de generare. Doar raport agregat.
- Starea e declarată de fan, nu dedusă. Se poate șterge cu un tap.
- Fără fețe reale, fără voce clonată, fără muzică third-party fără permisiune.
- Textul brut al comentariului nu ajunge pe ecran până nu e judecat.
- Eticheta „AI generated” e arsă în fișier, nu suprapusă în player.

## 6. Ce lipsește

Ordinea de build. Fiecare item are un criteriu verificabil.

| # | Ce | Gata când |
|---|---|---|
| 1 | **Schema și endpoint-urile** — tabelele din `00-arhitectura.md` §5.1, contractul din §6 | un comentariu poate fi trimis și citit înapoi |
| 2 | **Judge hosted + fallback determinist** — JSON strict: `accepted`, `score`, `reason_ro`, `safety` | un comentariu primește verdict în sub 2s; fără net, fallback-ul dă același contract |
| 3 | **Artist Bible wizard** — 5 întrebări + notă vocală opțională | un artist complet cu 5 răspunsuri produce o Bible validă |
| 4 | **Track Card** — librosa/essentia + Whisper | bpm, key, hook și versuri apar fără intervenție manuală |
| 5 | **Director** — prompt + validare de schemă + selecție de referință | un comentariu produce un shot spec valid, cu `ref` existent |
| 6 | **Keyframe** — FLUX schnell, 9:16 | o imagine de 1080×1920 în 2–4s |
| 7 | **i2v** — LTX-2.5 22B (sau LTX-2.3), 121 frames | un clip de 5.04s în 25–40s |
| 8 | **Master** — ffmpeg: 1080×1920, piesa, watermark ars | fișierul are sunetul piesei și eticheta în pixeli |
| 9 | **Starea și WebSocket** — `received` până la `approved` | aplicația vede fiecare tranziție fără refresh |
| 10 | **Wall și coada artistului** — `GET /api/tracks/{id}/wall`, `/queue`, aprobare | artistul aprobă și exportă din același ecran |
| 11 | **Rezerve** — 3 clipuri pre-generate + 1 live | demo-ul merge și cu GPU-ul oprit |
| 12 | **Siguranță** — filtru pe comentariu și pe shot spec | un comentariu cu nume real sau amenințare e respins cu motiv |

## 7. Costuri și fallback-uri

| Ce | Cost |
|---|---|
| Un clip pe 5090 (self-host, batch) | ~0.022 USD |
| Un clip hosted, i2v ieftin (LTX-2.3-Fast + keyframe) | ~0.21 USD |
| Un clip hosted, Omni 1.2 720p | ~0.35 USD |
| 10.000 de clipuri pe 5090 | ~53–467 USD |
| 10.000 de clipuri hosted (LTX) | ~2.100 USD |
| 10.000 de clipuri hosted (Omni 720p) | ~3.480 USD |
| O placă 5090 pentru 8–12h | 4–9 USD |

- Nu ținem 5090-ul pornit 24/7. Îl încălzim doar în fereastra demo-ului.
- Dacă pică GPU-ul: comutăm pe hosted în ~30 de secunde.
- Dacă pică internetul: wall-ul rulează cu clipurile pre-generate.
- Dacă pică judge-ul: fallback determinist local, același contract JSON.
- 5 secunde la 96 bpm înseamnă exact 2 măsuri. Tăierea și loop-ul se lipesc pe bătaie.

### 7.1 Self-host la scară

Un singur 5090 ține tot lanțul. LTX-2.5 (22B, open weights) încape în 32GB în varianta `nvfp4`: transformer 18.7GB + VAE video și audio 1.8GB ≈ 20.5GB în sampling. Text encoder-ul Gemma 4 12B (15.4GB int8) se încarcă doar pentru encode și se descarcă înainte de sampling, deci nu stau niciodată simultan în VRAM. Varianta bf16 (42GB) nu încape — acolo se folosește `--quantization fp8-cast --offload cpu`, mult mai lent.

| | 5090 self-host | Omni 1.2 API (720p) |
|---|---|---|
| Demo (5 clipuri) | ~0 + o zi de setup | 1.74 USD |
| 10.000 clipuri/lună, doar orele de calcul | ~53 USD | 3.480 USD |
| 10.000 clipuri/lună, placă ținută caldă | ~467 USD | 3.480 USD |
| Consistență de personaj (6 referințe) | nu | da |
| Latență la 5s/720p | 30–90s (estimat) | necunoscută |
| Download modele | ~65 GB | 0 |

La scară, un singur GPU acoperă volumul: 10.000 × 30s = 83 de ore de calcul într-o lună de 720. Licența LTX-2.x e gratuită pentru entități sub 10 milioane USD venit anual; peste, se plătește licență comercială.

Pentru demo nu self-hostăm. Cinci clipuri costă 1.74 USD prin API, iar setup-ul ar consuma o zi din cele 24.

### 7.2 Note `[PROPUS]`

Detalii în `10-analiza-si-propuneri.md`, P3 și P4.

- **Fraza de mai sus contrazice alte trei locuri:** `00` D8 („5090 pentru live”), `00` §9 (ora 0–1: „instanță GPU pornită”) și `08` T-60 („Pornește 5090-ul”). Trebuie aleasă o singură cale.
- **Mașina 5090 închiriată nu mai există** în contul vast.ai (credit rămas 0.80 USD). Echipa a confirmat că a șters-o ea. Self-host înseamnă închiriere și instalare de la zero.
- **Rezervă măsurată**, pe acea mașină, text → video cu LTX-2.5 și scena scrisă de Gemma 4 12B: 9 clipuri din același comentariu în 72 s; scena scrisă în 2–5 s; primul clip după repornire în circa 26 s. Erau setările de test de atunci, nu 1080×1920 și nu keyframe → video, deci cifrele nu înlocuiesc „30–90s (estimat)” din tabel. Calea asta nu respectă regula centrală (stilul din referință), deci e doar rezervă pentru regula de tăiere de la ora 6.
- **Aceeași mașină ar măsura și selfie-ul pentru cangur** (`04-avatar.md` §3.4, varianta `gpu`). Asta cere un serviciu separat de coada de clipuri și memorie video rămasă liberă lângă modelele de clip. `[DE VERIFICAT]` cât ocupă.

## 8. Decizii deschise

| Întrebare | De ce contează | Cui |
|---|---|---|
| Judge-ul final: de confirmat (Gemini 3 Flash, Qwen3.8-Omni-Flash sau altul)? | cost per comentariu vs. calitate | Vlad |
| Keyframe: FLUX.1 Klein-9b sau schnell? | consistența cu moodboard-ul | Vlad |
| i2v: LTX-2.5 22B local sau LTX-2.3-Fast hosted? | timp, cost, control | Vlad |
| Live la 720p sau 1080p? | 720p e mai rapid, 1080p arată mai bine pe LED | Vlad |
| Câte referințe intră într-un clip? | prea multe = model confuz | Daniel |
| LoRA per artist acum sau doar pe slide? | la demo nu se antrenează | Daniel |
| YouTube: share sheet sau API? | API real cere OAuth și review | Daniel |
| Comentariile se strâng din app sau dintr-o pagină web? | QR-ul din sală duce undeva | Vlad |

## 9. Scop la hackathon

- **L1:** judge, director, un clip live, 3 pre-generate, wall, aprobare.
- **L2:** Artist Bible wizard, Track Card automat.
- **L3:** LoRA per artist, upload YouTube, mai multe preseturi.
- **Nu se construiește:** platformă de streaming, upload real pe TikTok/YouTube, fețe reale, voce clonată, generare de muzică.

## 10. Jurnal de implementare

| Data | Commit | Funcție | Ce s-a schimbat | Ce a rămas | Conversația sursă |
|---|---|---|---|---|---|
| — | — | judge | — | — | — |
| — | — | director | — | — | — |
| — | — | keyframe | — | — | — |
| — | — | i2v | — | — | — |
| — | — | master | — | — | — |
| — | — | Artist Bible | — | — | — |
| — | — | Track Card | — | — | — |
| — | — | wall + aprobare | — | — | — |
| 2026-12-12 | — | fluxul nou (hotărât de Daniel, 12 dec. 10:28) | comentariu → filtrul 1 (aprobarea) → filtrul 2 (regizorul, cu direcția artistului) → prompt → Gemini Omni Flash → aprobarea artistului → perete; cel mult 5 comentarii pe rundă; fără vast.ai și fără worker (`server/clips.py`, `omni.py`, `gemini.py`) | niciun apel real la Google până nu există cheia: filtrele rulează pe reguli, filmarea e doar cu clip urcat de mână; durata unui clip e nemăsurată | firul „Build fan app rehearsal” |
| 2026-12-12 | — | wall + aprobare | `/c` (telefon, din QR), `/wall` (ecranul mare), `/artist#CHEIE` (aprobare, direcție, prompt editabil, clip urcat de mână, rundă nouă) | eticheta „Generat cu AI” e pusă peste clip în pagină, nu arsă în fișier (I9 neîndeplinit: nu avem ffmpeg) | firul „Build fan app rehearsal” |
| 2026-12-12 | — | Artist Bible | direcția se editează din pagina artistului și o citește regizorul; lista „nu” respinge și comentariul, și promptul scris de model | fără model, lista „nu” prinde doar cuvântul exact | firul „Build fan app rehearsal” |
| 2026-12-12 | — | comentarii pregătite + om la filtrul 1 (hotărât de Daniel, 11:02) | runda de demo din `demo_comments.json`; starea `review` pentru ce e suspect; filtrele au rulat pe Gemini adevărat (cam 1 s filtrul 1, 2,6 s ambele) | filmarea: cheia e pe planul gratuit și Omni răspunde 429; nicio filmare reală încă | firul „Build fan app rehearsal” |
| 2026-12-12 | — | prima filmare reală | cu cheia proiectului plătit: 5 s, 720×1280, 3,9 MB, gata în 35 s; cadrul privit arată scena cerută | modelul a pus firme de neon cu semne, deși promptul cerea fără text: am adăugat interdicția și pentru firme, neîncercată încă; prețul pe clip nu e citit din factură | Daniel, 11:25: „încearcă așa” |
| 2026-12-12 | — | moodboard-ul regizorului (cerut de Daniel, 11:42) | până la 6 imagini pe artist, urcate din `/artist#CHEIE` (`POST/DELETE /api/admin/directions/{artist}/moodboard`, păstrate în `server/data/media/moodboard/`, micșorate la 1024 px); regizorul primește imaginile lângă comentariu, dă o potrivire 0..1 cu motiv și respinge sub 0,4 (`MISIUNI_MOODBOARD_MIN`); aceleași imagini pleacă la Omni ca referință de stil; runda pregătită are 8 comentarii: 5 trec, 1 merge la om (nume de persoană), 1 cade la filtrul 1, 1 la regizor; verdictele au ieșit la fel la două rulări (temperatură 0,1) | nicio filmare cu imagini de referință încă (costă); moodboard-ul de probă e din 3 cadre ale clipului `proba-omni.mp4`, de înlocuit cu imaginile echipei; cu imagini prea asemănătoare regizorul devine strict pe subiect | Daniel, 11:42 |
| 2026-12-12 | — | comentarii ca amintiri (cerut de Daniel, 11:56) | cele 5 comentarii bune din `demo_comments.json` sunt acum amintiri și stări, cum se scrie sub o piesă, nu scene gata făcute; filtrul 1 acceptă ce e trăit (și scenele inspirate de piesă), respinge laudele goale și ce sună a bot; regizorul alege un moment din amintire și păstrează locul și gestul din comentariu, din moodboard ia doar lumina, culorile și textura; promptul cere un singur sens de mers pe tot cadrul | nicio filmare până nu sunt comentariile bătute în cuie (Daniel); sensul de mers constant e neîncercat pe un clip | Daniel, 11:56 |
| 2026-12-12 | — | piesa de la demo (aleasă de echipă, 12:58) | „Circles” de Josh Woodward, CC BY 4.0 (https://www.joshwoodward.com/song/Circles), în `server/static/audio/` cu `CREDITS.txt`; player și credit pe `/c` și `/wall`; pagina fanului întreabă acum „Ce îți aduce aminte piesa asta?”; cele două comentarii reformulate de Daniel | fără nume de familie, comentariul cu Andrei trece direct de filtrul 1: runda pregătită nu mai are exemplu trimis la om; rolul artistului îl joacă echipa, Josh Woodward nu e parte din proiect | Daniel, 12:45 și 12:59 |
| 2026-12-12 | — | comentarii mai vesele, regizor mai bun, primele 3 filmări cu moodboard (Daniel, 13:08: „da”) | o singură despărțire (336), un comentariu anacronic (scena de film cu încetinitorul), restul mai vesele; direcția de probă e acum „nostalgie pop, oraș noaptea și în amurg, neoane calde, peliculă 16mm”, fără „cagulă” la motive; regizorul rulează pe `gemini-3.8-flash` (`MISIUNI_DIRECTOR_MODEL`, 12–15 s pe comentariu în loc de 2 s) și păstrează locul din amintire; 3 clipuri filmate cu imaginile ca referință, 27–31 s fiecare: scuterul, autobuzul, mașina la gară; sensul de mers a rămas constant | firmele de neon cu semne care par scris apar în continuare (vin din cadrele de moodboard); pe scuter e un om, nu doi; comentariile Anei, al lui Radu și al Biancăi așteaptă confirmarea textului înainte de filmare | Daniel, 13:08 |
| 2026-12-12 | — | protecție la anomalii (cerută de Daniel, 14:30) | reguli de plauzibilitate la regizor (un singur punct de vedere, o acțiune simplă, vehiculele pe carosabil) și în fiecare prompt de filmare (Omni nu primește instrucțiuni de sistem); după filmare, `gemini-3.8-flash` se uită la clip și scrie anomaliile găsite, pe care le vede doar echipa în pagina artistului (`check` în `clips.prompt_json`, `POST /api/admin/clips/{id}/check`); pe cele 6 clipuri a prins tăietura și mașina de pe peron (Ioana), un om în loc de doi pe scuter (Vlad), text lizibil (Bianca) | verificarea nu respinge și nu refilmează singură (costă); regulile din prompt nu garantează nimic, verificarea e plasa | Daniel, 14:30 |
| 2026-12-12 | — | misiunea de comentarii deblocată în aplicație (cerută de Daniel, 19:33) | „Poveste din piesă” e misiune pe motorul comun: tipul `story_comment` (dovada `comment`), id `poveste-comentariu`, 70 de puncte, date de server când comentariul trece de ambele filtre (`_award` în `server/clips.py`); `comments.user_id` leagă comentariul de contul din aplicație, numele vine din cont; `GET /api/tracks/{id}/mine?user_id=` dă comentariile omului; aplicația deschide `/c?user_id=…` în ecranul `app/src/app/story.tsx` (WebView, iframe pe web); cardul blocat a dispărut; verificat pe o bază de probă: comentariu trimis, 70 de puncte, misiunea bifată, ecranul deschis în aplicația de web | punctele se dau o singură dată pe om; pagina de comentarii e doar în română; pe telefon (WebView) neîncercat, doar în browser | Daniel, 19:33 |
| 2026-12-12 | — | runda fără limită de comentarii (Daniel, 19:57: „golește și elimină limita”) | `MISIUNI_CLIPS_PER_ROUND` e implicit 0, adică fără limită; peretele păstrează 5 locuri (`MISIUNI_WALL_SLOTS`): întâi comentariile cu clip, apoi cele mai noi; filmarea pornită singură se oprește tot la 5 clipuri pe rundă; runda de pe portul 8000 a fost schimbată (runda 2), cele 6 comentarii pregătite cu clipuri au rămas în baza de date, în runda 1 | cu filmarea automată pornită, paza de cost e doar 5 clipuri pe rundă și 30 pe zi | Daniel, 19:57 |
