# 12 · Handover: Momentul 2 (comentariu → clip) și misiunea „Poveste din piesă”

> **Stare:** merge de la un capăt la altul; filmarea e oprită din lipsă de credit
> **Scris la:** 2026-12-12, seara; actualizat 2026-12-13 (misiunea de postare a clipului)
> **Pentru:** agentul sau omul care continuă funcția
> **Cod:** `server/clips.py`, `server/clips_pages.py`, `server/gemini.py`, `server/omni.py`, `server/demo_comments.json`, `server/tools/seed_clips.py`, `app/src/app/story.tsx`, `app/src/app/mission/[id].tsx`
> **Doc de funcție:** `06-clipuri.md` (jurnalul din §10 are fiecare pas, cu ce a rămas)

## 1. Ce face funcția, pe scurt

Un fan ascultă piesa și scrie ce îi aduce aminte. Comentariul trece prin două filtre, regizorul scrie o scenă
în direcția artistului, un model video filmează 5 secunde, o verificare automată caută anomalii, iar artistul
aprobă clipul înainte să apară pe perete. Din aplicație, același drum e o misiune care dă puncte.

```
comentariu → filtrul 1 (merită un clip?) → filtrul 2, regizorul (direcție + moodboard → scenă + prompt)
           → filmare (Gemini Omni) → verificare automată → aprobarea artistului → perete
```

Stările unui comentariu: `received → judging → accepted → directing → queued → rendering → rendered → approved`,
sau `rejected` (cu `rejected_by`: `filter1`, `filter2`, `human`), sau `review` (așteaptă un om).

## 2. Ce există și merge

| Bucată | Unde | Stare |
|---|---|---|
| Filtrul 1 (aprobarea) | `clips.py`: `approve`, `_filter1` | merge; model `gemini-3.5-flash-lite`, reguli simple fără cheie |
| Verificarea de către om | `clips.py`: starea `review`, `comment_accept`, `comment_reject` | merge; comentariul lui Vlad ajunge de obicei aici |
| Regizorul cu moodboard | `clips.py`: `direct`, `_f2_system`, `_final_prompt` | merge; model `gemini-3.8-flash`, prag de potrivire 0,4 |
| Moodboard (până la 6 imagini pe artist) | `clips.py`: `moodboard_add`, `moodboard_remove`; pagina artistului | merge |
| Filmarea | `omni.py`: `generate_video`; `clips.py`: `_render` | merge, dar creditul e terminat (vezi §5) |
| Clip urcat de mână | `POST /api/admin/comments/{id}/clip` | merge; e rezerva când filmarea nu merge |
| Verificarea automată a clipului | `clips.py`: `check_clip`, `_check_saved` | merge; nu respinge și nu refilmează singură |
| Pagina fanului, peretele, pagina artistului | `clips_pages.py`: `/c`, `/wall`, `/artist` | merg |
| Piesa de la demo | `server/static/audio/JoshWoodward-Circles.mp3`, `CREDITS.txt` | „Circles”, Josh Woodward, CC BY 4.0, cu credit afișat |
| Comentarii pregătite | `server/demo_comments.json`; butonul „Pune comentariile pregătite” | 8 comentarii: 6 trec, 1 cade la filtrul 1, 1 la regizor |
| Misiunea din aplicație | `clips.py`: tipul `story_comment`, `_award`; `app/src/app/story.tsx` | merge în aplicația de web; pe telefon neîncercat |
| Misiunea de postare a clipului | `clips.py`: tipul `share_clip`, `_ensure_share_mission`, pagina `/clip/{id}`; `app/src/app/(fan)/missions.tsx`, `app/src/app/mission/[id].tsx` | merge pe bază de probă; seed-ul real de clipuri lipsește |

### Misiunea „Poveste din piesă”

- Misiune pe motorul comun: id `poveste-comentariu`, tip `story_comment`, dovada `comment`, 70 de puncte.
  O pune `ensure_demo_track` la pornirea serverului.
- Punctele se dau o singură dată pe om, când comentariul trece de ambele filtre (`_award`, chemat din `_filter2`).
  Filmarea și aprobarea artistului nu țin de fan, de aceea nu sunt condiție.
- `comments.user_id` leagă comentariul de contul din aplicație. Numele vine din cont.
- Aplicația deschide `/c?user_id=…` în `app/src/app/story.tsx` (WebView pe telefon, iframe pe web, prin
  `app/src/components/server-page.tsx` și `server-page.web.tsx`).
- `GET /api/tracks/{id}/mine?user_id=` întoarce comentariile contului doar ca pe perete. Textul respins și
  mesajul de sprijin se văd numai cu dovada per comentariu (`X-Comment-Token`), ținută pe telefonul de pe care s-a scris.

### Misiunea de postare a clipului (`share_clip`)

- Se deschide numai când artistul aprobă clipul (`_decide(clip_id, True)`), în aceeași tranzacție.
  Id stabil `share-<comment_id>`, 40 de puncte (`SHARE_POINTS`), valabilă 7 zile (`SHARE_DAYS`).
- Dovada e butonul „Am postat” (`{confirm: true}`), pe încredere, cu `unverified: true`. Serverul verifică
  doar că clipul există, e aprobat și e al fanului; comentariile anonime nu primesc misiune.
- `GET /api/missions` o arată doar proprietarului și numai cât e valabilă; `GET /api/missions/{id}` îi dă
  proprietarului și versiunea expirată, cu `state = "ended"`. Respingerea clipului o închide imediat.
- În listă, secțiunea „Povești din piesă” are un card întunecat cu play, comentariul pe două rânduri și
  numărătoarea inversă. Ecranul misiunii arată comentariul sursă și clipul la `${serverUrl}/clip/{clip_id}`,
  într-un WebView de 9:16; pagina are fundal negru, fără derulare, și servește doar clipuri aprobate.
- `server/tools/seed_clips.py` încarcă un folder de clipuri pregătite (un video + un `.txt` pe subdosar,
  cu markerul `stadii:`/`stages:`); id-urile sunt deterministe, deci rularea se poate repeta. Formatul
  complet e în `06-clipuri.md` §4.6.1.

## 3. Cum se pornește și cum se încearcă

- Serverul: `server/run.ps1` (uvicorn pe portul 8000). Aplicația: `app/run.ps1` (Expo, portul 8081).
- **Atenție:** `server/run.ps1` nu pune `MISIUNI_CLIPS_AUTORENDER=0`. Pornit așa, serverul filmează singur fiecare
  comentariu care trece de filtre. Pune variabila înainte de pornire dacă nu vrei filmări.
- Cheile stau în fișiere care nu se urcă în git: `server/data/gemini_key.txt` (model) și
  `server/data/admin_key.txt` (cheia echipei). Nu se scriu în chat, în docs sau în commituri.
- Paginile echipei se deschid cu cheia după `#`: scurtăturile `server/data/Pagina artistului.url` și
  `server/data/Pagina echipei.url`.
- Probe fără să atingi baza reală: alt port, cu `MISIUNI_DB=<fișier temporar>`, `MISIUNI_ADMIN_KEY=<orice>`,
  `MISIUNI_CLIPS_AUTORENDER=0`. Cu `MISIUNI_AI_OFF=1` filtrele merg pe reguli simple, fără cost.

Variabile de mediu ale funcției:

| Variabilă | Implicit | Ce face |
|---|---|---|
| `MISIUNI_CLIPS_AUTORENDER` | pornit | filmează singur ce trece de filtre; **pe portul 8000 rulează cu 0** |
| `MISIUNI_CLIPS_PER_ROUND` | 0 | câte comentarii primește o rundă; 0 = fără limită |
| `MISIUNI_WALL_SLOTS` | 5 | locurile de pe perete și plafonul filmării automate pe rundă |
| `MISIUNI_CLIPS_BUDGET` | 30 | filmări pe zi |
| `MISIUNI_COMMENTS_DAILY` / `MISIUNI_COMMENTS_DAILY_EACH` | 300 / 60 | comentarii pe zi în total și de la aceeași adresă |
| `MISIUNI_MOODBOARD_MIN` | 0.4 | sub potrivirea asta regizorul respinge |
| `MISIUNI_DIRECTOR_MODEL` | `gemini-3.8-flash` | modelul regizorului și al verificării clipului |
| `MISIUNI_OMNI_MODEL` | `gemini-omni-1.2-flash` | modelul video |

## 4. Starea datelor pe portul 8000 (baza reală)

- Runda 1: cele 8 comentarii pregătite, 6 cu clip (`rendered`, neaprobate). Nu mai apar pe perete.
- Runda 2 (cea curentă): un comentariu, „Îmi amintește de copilărie”, cu clip (`rendered`, neaprobat).
- Moodboard-ul artistului de probă are 3 cadre de probă, scoase dintr-un clip mai vechi. **Nu sunt imaginile echipei.**
- Direcția artistului de probă: „nostalgie pop, oraș noaptea și în amurg, neoane calde, peliculă 16mm”.
- Clipurile: `server/data/media/clips/`. Copii pe dosare, cu comentariul fiecăruia:
  `capturi/clipuri-m2/NN-autor-subiect/clip.mp4` și `comentariu.txt` (7 dosare, neurcate în git).

Ca să pui la loc comentariile pregătite pe perete fără nicio filmare: rundă nouă, „Pune comentariile pregătite”
în pagina artistului, accepți comentariul lui Vlad dacă ajunge la om, apoi urci fiecare `clip.mp4` din dosare
la comentariul lui (`POST /api/admin/comments/{id}/clip` sau butonul de urcare din pagina artistului).

## 5. Probleme cunoscute, în ordinea importanței

1. **Creditul de filmare e terminat.** S-au cheltuit cam 4,50 USD din 5 (estimare, necitită din factură), cam
   0,50 USD pe clip. Fără reîncărcare, filmarea întoarce eroare, iar drumul rămâne la „așteaptă filmarea”.
   Clipul urcat de mână merge oricând.
2. **Cadrele de moodboard sunt copiate de modelul video.** Cu cele 3 cadre de probă ca referință, clipurile
   primesc firme de neon cu caractere lizibile, iar o scenă a ieșit cu totul alta decât cea cerută (aleea în
   loc de leagăn). Fără referințe, scena a ieșit corect de două ori din două.
3. **Codurile de culoare din prompt pot apărea ca text.** Regizorul scrie paleta în coduri hex, iar o firmă
   din clipul cu leagănul arată „#FF4D6D”.
4. **Verificarea automată greșește uneori la „scena se potrivește”.** A spus că se potrivește la clipul cu
   aleea. La anomalii vizibile (tăieturi, text, obiecte imposibile) a fost de încredere.
5. **Fără autentificare.** Id-ul contului e singura dovadă în toată aplicația, deci cine îl știe poate comenta
   în numele contului. E o limită a aplicației, nu doar a acestei funcții.
6. **Pagina de comentarii e doar în română**, chiar când aplicația e pe engleză.
7. **Pe telefon (WebView) neîncercat.** De verificat mai ales redarea piesei și a clipului în ecranul misiunii.
8. **Seed-ul real de clipuri lipsește.** `server/tools/seed_clips.py` e gata și documentat, dar folderul cu
   clipurile echipei (video + comentariu + stadii) nu e încă în repo; până atunci misiunile de postare se
   pot proba doar pe o bază temporară.

## 6. Ce ar urma, cu „gata când…”

| # | Pas | Gata când |
|---|---|---|
| 1 | Imaginile echipei în moodboard, fără nimic scris în ele | cele 3 cadre de probă sunt înlocuite din pagina artistului |
| 2 | Comutator: imaginile de moodboard merg doar la regizor, nu și la filmare | o filmare cu moodboard plin urmează scena regizorului, fără firme |
| 3 | Regizorul scrie culorile în cuvinte, nu în coduri hex | promptul unui comentariu nou nu mai conține „#” |
| 4 | Proba pe telefon a misiunii | comentariu trimis din Expo Go, 70 de puncte primite, piesa și clipul se redau |
| 5 | Refilmare automată, o singură dată, când verificarea găsește anomalii | hotărâre a echipei întâi: costă încă o filmare pe clip greșit |
| 6 | Repetiția demo-ului cu clipuri aprobate dinainte | peretele are 5 clipuri aprobate, iar live se filmează cel mult un comentariu, cu clip de rezervă |
| 7 | Conținutul real pentru misiunea de postare | folderul de clipuri e pus, `seed_clips.py` creează clipurile și misiunile, iar un cont de probă le vede în „Povești din piesă” |

Pașii 2 și 3 sunt schimbări mici în `server/clips.py` (`_render`, `_f2_system`). Efectul lor se vede doar la o
filmare nouă, deci cer credit.

## 7. Reguli de lucru care au contat

- Nicio filmare fără acordul echipei: fiecare costă bani. Filmarea automată stă oprită pe portul 8000.
- Portul 8000 e pornit de sesiunea care lucrează la reveal. Codul nou intră acolo doar la o repornire cerută ei.
- Nu se ating fișierele de reveal și de avatar din această funcție (`server/city*.py`, `server/shapes/`,
  `server/avatar_pages.py`, `docs/04-avatar.md`).
- În commituri se adaugă doar fișierele funcției, cu `git add` pe nume.
- Lecții despre scene care ies bine din prima: un singur loc, cameră fixă și în afara obiectelor, o singură
  acțiune, un subiect principal; fără interioare de mașină văzute din mai multe locuri.
