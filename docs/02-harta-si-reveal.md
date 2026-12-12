# 02 · Harta orașului și reveal-ul

> **Stare:** parțial — harta, pragul, numărătoarea și unirea în două etape merg; forma din fișier e provizorie, mozaicul de poze lipsește.
> **Demo:** **momentul 1** din prezentare (0:20–1:40)
> **Proprietar:** _de completat_
> **Ultima actualizare:** 2026-12-12
> **Cod:** `server/city.py`, `server/city_shape.py`, `server/shapes/kang.json`, `server/city_pages.py`, `server/db.py`, `app/src/components/city-map.tsx`, `app/src/app/(fan)/map.tsx`
> **Arhitectură:** `00-arhitectura.md` §3.2, D2, D3

## 1. Ce face

Harta Bucureștiului pornește cu puncte stinse, aparent aruncate aleatoriu prin oraș. Fanul care ajunge lângă un punct îl aprinde o singură dată și primește 100 de puncte. Toate hărțile deschise se actualizează în timp real.

Când pragul e atins, pornește numărătoarea inversă. La zero, punctele încep să se unească. La unirea parțială, liniile desenează un cangur — forma pe care publicul o recunoaște și o crede finală. Cangurul e credibil pentru că app-ul se numește KANG și fiecare fan are un cangur; nimeni nu se așteaptă la o bufniță.

La unirea completă, desenul se închide ca o bufniță: cangurul era doar o citire incompletă. Ochii bufniței se aprind ultimii.

## 2. Stare azi

| Componentă | Unde | Ce face |
|---|---|---|
| Misiunea | `server/city.py` | `MISSION_ID = "aprinde-orasul"`, `city_light`, 100 de puncte |
| Punctele | `server/city_shape.py`, `server/shapes/kang.json` | din 12 dec. vin dintr-un fișier de formă (din 12 dec., ora 11: forma adevărată, 34 de puncte, fără umplutură; desenele cangur și bufniță apar ca imagini peste puncte). Cu `MISIUNI_CITY_SHAPE=word` revine cuvântul |
| Unirea | `server/city.py`, `server/city_pages.py` | prag (implicit 80%), numărătoare 10..1, traseele cangurului, pauză, traseele bufniței, ochii la urmă; aceeași clipă pe toate ecranele; „Unește punctele acum” și „Șterge desenul” în `/city/control` |
| Modul demo | `server/city.py` | `MISIUNI_CITY_DEMO=1` aprinde un punct aleator când nu ești lângă unul |
| Timp real | `server/city.py` | WebSocket `/ws/city`; simulare start/stop; reset |
| Pagini | `server/city_pages.py` | `/city` (ecran mare), `/city/map`, `/city/control` (cu cheie) |
| App | `app/src/components/city-map.tsx` | WebView cu harta; tabul „Hartă” în `app/src/app/(fan)/map.tsx` |
| Date | `server/db.py` | `city_points` (`lit_at`, `lit_by`, `lit_name`, `lit_avatar`, `simulated`) |

Variabile de mediu: `MISIUNI_CITY_WORD`, `MISIUNI_CITY_CENTER`, `MISIUNI_CITY_DEMO`, `MISIUNI_ADMIN_KEY`.

## 3. Reguli

1. Locația se citește o singură dată, la apăsarea butonului, și nu se păstrează. Serverul ține doar care punct s-a aprins.
2. Un punct aprins de lângă tine e anunțat fără nume („Cineva a aprins un punct”). Harta nu spune cine a aprins care punct.
3. În modul demo, punctul se alege aleator, nu „cel mai apropiat”. Altfel locația s-ar putea ghici.
4. Un fan aprinde un singur punct: regulile de „o singură dată” vin din motor.
5. Punctele se refac la pornire dacă s-a schimbat forma, centrul sau așezarea.
6. WebSocket-ul anunță după commit, nu înainte.
7. Fără internet, punctele se văd pe fond simplu; fundalul de hartă cere net.
8. Ordinea în care se aprind punctele e aleatoare; aprinderea nu trasează niciun contur.
9. Pozițiile punctelor par aleatorii, dar sunt alese ca să susțină ambele forme.
10. Forma finală nu se vede înainte de unire. Forma intermediară care pare cangur e intenționată: secretul rezistă pentru că publicul crede că a ghicit.

## 4. Ce lipsește

| # | Ce | Gata când |
|---|---|---|
| 1 | **Forma dublă** — un singur set de puncte care, unit parțial, arată ca un cangur și, unit complet, ca o bufniță | la oprirea intermediară majoritatea zic „cangur”; la final, „bufniță” |
| 2 | **Ordinea unirii** — liniile se desenează în ordinea care produce întâi cangurul, apoi închid bufnița | trecerea de la o formă la alta se vede fără explicație |
| 3 | **Prag și countdown** — bara se umple; la prag pornește numărătoarea 10..1 | countdown-ul pornește singur la prag și se vede și pe `/city`, și în app |
| 4 | **Reveal** — liniile se desenează, pozele umplu forma ca mozaic | reveal-ul complet în mai puțin de 2 secunde, fără refresh |
| 5 | **Ochii ultima dată** — ochii se aprind după ce forma e completă, cu strălucire | ochii nu se aprind înainte de restul; după ei, 3 secunde de tăcere |
| 6 | **Pozele** — fiecare punct aprins are opțional poza fanului | depinde de `01-misiuni.md`, itemul 1 |
| 7 | **„Reveal now” în admin** — pentru repetiții, fără să aștepți toate punctele | un buton în `/city/control` pornește reveal-ul |
| 8 | **Offline** — țigla Protomaps descărcată pentru zona demo | harta se încarcă în mod avion |
| 9 | **Harta festivalului** — sala ca poligon sau listă de zone | o misiune de festival apare pe harta sălii, nu pe oraș |
| 10 | **Numele artistului / logo-ul** — în loc de cuvânt, simbolul campaniei | se schimbă dintr-o variabilă, fără cod |

**Stare la 12 dec.** (încercat în browser pe PC, la mărimea ecranului mare și a telefonului; neîncercat pe telefoane adevărate):

- Itemii 2, 3, 5 și 7 sunt făcuți.
- Itemul 1: mecanismul e făcut, forma e provizorie. `[DE VERIFICAT]` testul cu 10 oameni.
- Itemul 4: liniile se desenează fără refresh; mozaicul de poze lipsește (depinde de `01-misiuni.md`, itemul 1).
- Itemul 10: forma se schimbă din fișier, fără cod.
- Itemii 6, 8 și 9: neîncepuți.

## 5. Decizii deschise

| Întrebare | De ce contează | Cui |
|---|---|---|
| Câte puncte trebuie ca ambele forme să se citească? | prea puține = formă grosieră; prea multe = aglomerate | Vlad |
| Cum se construiește cangurul intermediar din aceleași puncte? | e trucul demo-ului; nu poate fi desenat separat | Vlad |
| Cât stă forma în starea de cangur? | publicul trebuie să apuce să creadă că a ghicit | Daniel |
| Care linii se adaugă la final ca să apară bufnița? | diferența dintre cele două forme | Vlad |
| Poze la toate punctele sau doar la contur? | încărcare și timp de reveal | Daniel |
| Pozele umplu cangurul, bufnița, sau ambele? | la cangur întărește pista falsă; la bufniță întărește reveal-ul | Daniel |
| Pe ce ecran rulează `/city` și la ce rezoluție? | LED-ul sălii | Mihai |
| Sunet sau muzică la reveal? | momentul are nevoie de tăcere sau de impact | Daniel |
| Date reale sau simulate în pitch? | invariantul I10 | Daniel |

## 6. Scop la hackathon

- **L1:** forma dublă (cangur → bufniță), countdown, reveal, ochii ultimii.
- **L2:** numele artistului, offline, harta festivalului.
- **L3:** mozaic de poze dacă upload-ul intră la timp.
- **Nu se construiește:** harta reală a festivalului din date NIBIRU, dacă nu le primim.

## 7. Jurnal de implementare

| Data | Commit | Funcție | Ce s-a schimbat | Ce a rămas | Conversația sursă |
|---|---|---|---|---|---|
| — | — | puncte + cuvânt | — | — | pasul 4 |
| — | — | WebSocket | — | — | pasul 4 |
| — | — | simulare + reset | — | — | pasul 4 |
| 2026-12-12 | „Harta: unirea punctelor” | formă dublă (cangur → bufniță) | forma se citește din `shapes/kang.json`; formă provizorie făcută de Claude | forma finală (Vlad); testul cu 10 oameni din `00` §3.2 | firul „Build fan app rehearsal version”, 12 dec. |
| 2026-12-12 | „Harta: unirea punctelor” | prag + countdown | pornește singur la prag, se vede pe `/city` și în aplicație; buton de pornire în pagina echipei | sunet; încercare pe telefoane adevărate | același fir |
| — | — | mozaic de poze | — | — | — |
| 2026-12-12 | „Harta: unirea punctelor” | ochii ultimii | se aprind la 1,5 s după ce se închide bufnița | cele 3 secunde de tăcere țin de regie, nu de cod | același fir |
| 2026-12-12 | — | un punct pe om | fiecare fan primește un singur punct și vede doar punctul lui; toate punctele le vede partenerul care deține misiunea (fila „Oraș” de pe fața de partener) și echipa, cu cheia | schema de puncte finală și locurile din București (`server/tools/snap_points.py` e gata); misiuni pentru 5 telefoane; neîncercat pe telefon | firul „Build fan app rehearsal” |
| 2026-12-12 | — | declanșarea formei | nu mai pornește singură la prag (`MISIUNI_CITY_AUTO_REVEAL=1` o repune); o pornește partenerul, de la prag în sus | animația e regândită de Vlad; codul de azi-dimineață a rămas neschimbat | firul „Build fan app rehearsal” |
| 2026-12-12 | — | forma adevărată (imaginile trimise de Daniel la 11:02) | 34 de puncte scoase din `puncte.png` cu `tools/extract_points.py`, puse pe un pătrat de 9 km centrat pe 44.4355, 26.1025; 31 au nume de loc; la reveal apar desenele cangur și bufniță, aliniate pe puncte (capturi `harta-reala-*.png`); un fan vede un singur punct, desenele răspund 404 înainte de reveal | pe telefon; trecerea dintre cele două desene nu a fost privită cadru cu cadru; 3 puncte fără nume | Daniel, 11:02: „pune-le unde ar trebui” |
| 2026-12-12 | — | vederea intermediară (imaginea trimisă de Daniel la 11:25) și randarea punctelor | etapele sunt acum: puncte, liniile comune (albe), cangur, bufniță; `kangaroo` ține 8 s, din care primele 45% sunt vederea intermediară; MapLibre e servit din `static/vendor` (CDN-ul a picat o dată la probă); în fondul simplu punctele nu mai intră sub caseta cu titlul; capturi `harta-reala-1..5-*.jpg`, inclusiv vederea fanului pe ecran de telefon | pe telefon adevărat; 4–5 puncte din schemă nu stau pe nicio linie a desenelor (de întrebat echipa) | Daniel, 11:25: „trebuie să unești doar punctele alea” |
| 2026-12-12 | — | linii pe burta bufniței (Daniel, 11:42) | cele 5 puncte care nu stăteau pe nicio linie, plus p19 care nu stătea pe bufniță, au acum câte un arc în U (penele de pe piept și de pe aripă), desenat de `tools/make_overlays.py`; la cangur se vede un singur arc, pe burtă, ca marsupiu; adresa imaginilor ține și de data fișierului | privit doar ca imagine cu punctele deasupra, nu pe hartă și nu pe telefon; forma și locul marsupiului sunt alegerea mea | Daniel: „generează linii pe burta bufniței, inițial vom arăta una singură care va arăta ca un marsupiu de cangur” |
| 2026-12-12 | — | telecomanda nu răspundea (Daniel, 11:56) | pagina lua cheia doar din partea de după # a linkului; acum are câmp pentru cheie, o ține minte în browser și spune pe loc dacă e bună; `deschide-telecomanda.bat` deschide pagina cu cheia pusă; butoanele încercate în browser pe serverul de probă: simulare 34/34, unirea pornită, desenul șters | pe serverul de lucru nu am apăsat butoanele, ca să nu schimb harta echipei | Daniel: „când dăm click pe Pornește simularea nu se întâmplă nimic” |
| 2026-12-12 | — | reveal în doi pași, fără cangur la mijloc (Daniel, 12:07) | `two_step` în `shapes/kang.json`: prima declanșare aduce numărătoarea și primele linii (albe, cu marsupiul), care rămân; a doua (`POST /api/city/reveal/final`, `/api/city/owner/final`) aduce bufnița. Desenul final nu se dă nici ca adresă până la a doua declanșare. Buton nou în telecomandă și pe ecranul partenerului din aplicație. Amprenta formei nu mai numără duratele și desenele | în browser pe serverul de probă: a doua declanșare înainte de prima refuzată (409), primele linii rămân (opacitate 1, bufnița 0), fanul primește 404 la desenul final până la pasul al doilea, apoi bufnița la 1; `tsc` și `expo lint` curate. Nu pe telefon | Daniel: „cangurul nu trebuie să apară intermediar, și mai fă un pas de declanșare după ce apar primele linii” |
| 2026-12-12 | — | corecturile lui Daniel de la 14:21, din două poze cu marcaje | fără numărătoare la primele linii, 5 secunde înaintea formei finale (`final_countdown`); penele în U scoase, în locul lor trei straturi pe burta bufniței (cel de jos e arcul burtă plus pulpă din primele linii, celelalte două trec prin p19 și p16); p17, p18, p23, p24 scoase; p21 mutat pe pulpă; p35–p38 adăugate la capetele liniilor; la primele linii două bucăți tăiate (lângă p25 și p26) și două adăugate (până la p11 și p22) | în browser pe serverul de probă: primele linii apar fără număr, apoi 5, 4, 3, 2, 1 și bufnița; toate punctele rămase stau pe o linie a bufniței (măsurat pe desen). Nu pe telefon | Daniel a ales; punctul alb mic de lângă ochiul stâng al bufniței nu era pe niciun punct și l-am lăsat deoparte |
| 2026-12-12 | — | cererea lui Daniel de la 15:00, cu o poză cu marcaje | liniile se trasează la întâmplare în loc să apară treptat; bufnița e albă, ca primele linii; după completare harta se stinge și trece un fascicul de lumină de la stânga la dreapta prin contur; liniile sunt refăcute ca trasee curate (`tools/make_traces.py` → `shapes/kang-trasee.json`), fără cioturi; adăugat vârful cozii de la p32, scos vârful de deasupra lui p14, p20 mutat pe capătul liniei piciorului | în browser pe serverul de probă, pe ecranul mare și pe vederea fanului: primele linii trasate fără numărătoare, restul bufniței nu pleacă de la server înainte de a doua declanșare, 5..1, trasare, stingere, fascicul; fără erori în consolă. Nu pe telefon | Daniel a ales; punctele verzi se sting odată cu harta (pânza e deasupra lor) |
| 2026-12-12 | — | cererea lui Daniel de la 17:04: instrumental trap de pregătire și drop sincronizat cu reveal-ul final, fără piesa de referință (drepturi de autor) | sunet pe ecranul mare (`/city`): piesă originală generată cu Lyria 3.5 (`tools/make_reveal_music.py` → `static/audio/reveal-muzica.mp3`, momentele în `reveal-muzica.json`); pregătirea în buclă, riser făcut pe loc cât ține numărătoarea, lovitura piesei cu două măsuri înainte, dropul programat pe ceasul audio la `final_at` | în browser pe serverul de probă, cu nivelul măsurat la ieșire: bucla merge, la a doua declanșare momentul programat = timpul serverului (6,39 s), liniște 0,1 s, apoi dropul; ecran deschis târziu intră în drop; după ștergere revine pregătirea; butonul mut/sunet. Nu a fost ascultat de un om și nu pe boxele sălii | două generări plătite din cheia Google (a doua variantă, cu intro mai scurt, a fost ștearsă); telefoanele nu cântă |
| 2026-12-12 | — | skill pentru hartă (Daniel, 23:02: metodele hărții ca skill, de folosit în opencode cu DeepSeek) | `.opencode/skills/harta-reveal/SKILL.md`: strategia punctelor, traseele, reveal-ul în doi pași, sunetul, verificarea și capcanele; unealtă nouă `server/tools/check_shape.py`, care verifică o formă fără server și fără browser; comenzile din skill rulate pe un server de probă | skill-ul nu a fost încercat în opencode cu DeepSeek | firul „reveal”, 12 dec. |
