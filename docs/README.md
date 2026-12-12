# Docs — KANG / NIBIRU: Misiuni

> Documentele de aici descriu fiecare funcție a produsului: ce face, ce există azi în cod,
> ce reguli nu se încalcă, ce lipsește și cum se închide.
> **Un doc = o funcție = o sesiune de lucru.**

## Cum se folosește

1. Alegi un doc din tabel.
2. Citești „Ce face” și „Reguli”.
3. Lucrezi doar la lista „Ce lipsește”.
4. La finalul sesiunii: completezi „Jurnal de implementare”, actualizezi rândul din tabel, faci commit.

Un item e gata doar când trece de criteriul „gata când…”. Nu se marchează „gata” pe încredere.

Toate docurile au aceleași 7 secțiuni. `06-clipuri.md` și `08-demo-si-pitch.md` au secțiuni în plus (pipeline, script), fiindcă acolo încape munca lor. `04-avatar.md` are o secțiune în plus, „Arhitectura propusă”. `09-plan-de-test.md` e planul de execuție pentru testare, nu un doc de funcție.

**„Stare azi”** descrie prototipul. Build-ul de hackathon pornește de la zero, cum scrie în `00-arhitectura.md` §1: docurile spun *ce* trebuie construit și *ce s-a dovedit* deja, nu *ce cod se copiază*.

## Reguli

- Docul e sursa de adevăr pentru funcția lui. Codul care îl contrazice e bug sau docul e vechi — se rezolvă în aceeași sesiune.
- Schimbările de arhitectură (module, invariante, decizii) se propun întâi în `00-arhitectura.md`, apoi în cod.
- Datele simulate se etichetează ca simulate. Nicio cifră de tracțiune inventată.
- Fiecare doc are un singur proprietar la un moment dat. Se trece în antet.

## Tabel

| Doc | Funcție | Stare | În demo | Următorul pas |
|---|---|---|---|---|
| [01](01-misiuni.md) | Misiuni: motor, tipuri, check-in, poză, postare, offline | parțial | L1 | tipul `photo` + upload |
| [02](02-harta-si-reveal.md) | Harta orașului și reveal-ul | parțial | **momentul 1** | forma finală + testul cu 10 oameni |
| [03](03-social.md) | Prieteni, clasament, grupuri | merge | L1 | feed + constrângeri atomice |
| [04](04-avatar.md) | Cangurul | merge, dar slab; arhitectură 3D propusă | L1 | decizia pe propunerea 3D + selfie |
| [05](05-marketplace.md) | Magazinul de puncte | merge | L1 | recompense reale + stoc |
| [06](06-clipuri.md) | Clipuri și direcție artistică | merge | **momentul 2** | vezi [handover](12-handover-momentul-2.md): imaginile echipei în moodboard, credit de filmare |
| [07](07-partener.md) | Fața partenerului | merge în `mock` | L1 | modelul real |
| [08](08-demo-si-pitch.md) | Demo 4 min + Q&A 3 min | nou | — | repetiție cu cronometru |

**Legenda stării:** `merge` = funcțional în demo; `parțial` = o parte din cod există; `nou` = zero cod.

**Planul de execuție pentru testare:** [09-plan-de-test.md](09-plan-de-test.md) — fixtures, T0–T15, calendar pe 24h.

**Analiza:** [10-analiza-si-propuneri.md](10-analiza-si-propuneri.md) — propunerile P1–P11, fiecare cu dovada din cod sau din docs și cu omul care decide. Sunt propuneri, nu decizii.

## Două planuri care nu se contrazic

- Documentul HACKSTAGE are 7 pași într-o prezentare de 3 minute.
- Planul curent are 2 momente într-o prezentare de 4 minute + 3 minute Q&A.
- Docs urmează planul curent. Pașii din documentul HACKSTAGE rămân în L1/L2 ca rezervă și pentru întrebări. Același produs, altă tăiere.

## Straturi de build

Din documentul HACKSTAGE (2.9):

- **L1 — coloana demo-ului:** motorul de misiuni + puncte + clasament; misiunea cu poză verificată de AI + acord; misiunea de poveste + peretele; pagina partenerului + raportul; harta cu misiuni.
- **L2 — dacă L1 e gata:** numele artistului pe hartă, offline, harta festivalului.
- **L3 — doar pe slide:** puncte la achiziții, aglomerație pe zone, postare verificată prin Story.

## Glosar

- **KANG** — numele echipei și al demo-ului. **NIBIRU** — festivalul și numele prototipului din repo.
- **dovadă** — ce trimite fanul ca să dovedească misiunea: cod QR, locație, poză, text.
- **plafon (`cap`)** — câți oameni pot face misiunea în total; `NULL` = fără plafon.
- **interval** — `starts_at`/`ends_at`, ISO UTC; `NULL` = fără limită.
- **`city_light`** — tipul de misiune care aprinde un punct pe harta orașului.
- **Artist Bible** — lumea vizuală a artistului, construită o dată din text, imagini, video și audio.
- **Track Card** — ce știe sistemul despre piesă: bpm, tonalitate, energie, hook, versuri.
- **shot spec** — JSON-ul pe care directorul îl dă modelului de imagine: subiect, acțiune, cadru, referință.
- **L1/L2/L3** — ordinea de build din documentul HACKSTAGE.

## Găuri cunoscute (cod vs. promisiune)

- Misiunile cu poză, cu postare și offline **nu există** în cod. `server/mission_types.py:34` le numește „pașii următori”.
- Harta desenează azi un cuvânt; forma dublă (cangur → bufniță) e de construit.
- `users.avatar_image_url` e rezervat, dar nimic nu-l produce.
- `MISIUNI_AI_MODE=comfy` e doar un comentariu în `server/ai.py`; partenerul merge pe regex.
- Autentificarea e simulată (id-ul e token), iar `/stands` e public. Sunt alegeri demo-only.

## Legături

- `00-arhitectura.md` — arhitectura, invariantele I1–I10, deciziile D1–D14.
- `../README.md` — cum se pornește serverul și aplicația.
