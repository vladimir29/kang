# NIBIRU: Misiuni

Planul întreg: `../Plan aplicatie Misiuni.md`. Stare: **pasul 6 din 7** (scheletul, motorul de misiuni cu misiunea la stand, fața partenerului, harta orașului, partea socială; harta festivalului din pasul 5 rămâne de făcut).

## Ce e aici

- `server/` : FastAPI + SQLite (`server/data/misiuni.db`, se creează singur). Fișierele încărcate vor sta în `server/data/files`.
- `app/` : aplicația Expo (SDK 58, React Native, TypeScript, Expo Router). Ecranele sunt în `app/src/app`, textele RO/EN în `app/src/lib/i18n.ts`.

## Pornire (două terminale)

```powershell
.\server\run.ps1   # serverul, pe portul 8000
.\app\run.ps1      # aplicația, pe portul 8081
```

- În browser: http://localhost:8081
- Pe telefon: Expo Go (versiunea pentru SDK 58, din magazin), același Wi-Fi cu laptopul, scanezi codul QR din terminalul aplicației. Aplicația găsește singură serverul la adresa laptopului, portul 8000; adresa se poate schimba din Profil sau din ecranul de intrare („Server”).
- Dacă telefonul nu ajunge la laptop: Windows Firewall trebuie să permită porturile 8000 și 8081 pe rețele private.
- Documentația serverului: http://localhost:8000/docs

## Ce face pasul 1

Intrare simulată (nume, avatar, cont de festival simulat), taburile fanului (Misiuni, Hartă, Prieteni, Profil), comutare fan/partener, comutare română/engleză, indicator că serverul răspunde, buton blocat către poveste. Sesiunea se ține minte pe telefon.

## Ce face pasul 2

- **Motorul de misiuni** (`server/engine.py`): aceleași reguli pentru orice tip. La o încercare verifică, în ordine: misiunea e publicată, e în interval, omul nu a făcut-o deja, plafonul nu e atins, apoi tipul verifică dovada. Completarea și punctele se scriu într-o singură tranzacție.
- **Tipurile de misiune** (`server/mission_types.py`): un tip nou e o funcție de verificare a dovezii, înregistrată cu `@mission_type`. Acum există `stand_qr`.
- **Misiunea la stand**: fanul scanează codul QR al standului (sau îl scrie de mână) și primește punctele.
- **Paginile standurilor**: http://localhost:8000/stands arată lista, iar fiecare stand are pagina lui cu codul QR mare și numărul de oameni care au trecut. Se deschid pe laptop și se scanează cu telefonul.
- **Misiunile de probă** (`server/seed.py`) se pun o singură dată, când tabela e goală. Coduri: `LIMO-2026`, `MERCH-2026`, `ECO-2026`, `AFTER-2026` (ultima începe abia a doua zi, ca să se vadă o misiune neîncepută).
- În aplicație: lista de misiuni, pagina unei misiuni, ecranul de scanare (`app/src/app/scan.tsx`). În browser nu se scanează, se scrie codul.
- Scanarea deschisă din pagina unei misiuni acceptă doar codul acelei misiuni (cerut de Daniel). Butonul „Scanează un cod” din listă găsește misiunea după cod.

Ca să o iei de la zero (misiuni, conturi, puncte), oprește serverul și șterge `server/data/misiuni.db`.

## Ce face pasul 3

- **Fața partenerului** (din Profil, „Partener”): partenerul își scrie numele standului și o propoziție, primește misiunea completată (titlu, puncte, plafon, tip și dovadă, interval, cost maxim), poate ajusta titlul, punctele și plafonul, apoi apasă „Publică”.
- **Cine completează misiunea** (`server/ai.py`): acum niște reguli simple care prind numerele și orele din propoziție (`MISIUNI_AI_MODE=mock`). Nu e un model: nu traduce și nu înțelege fraze libere. La pasul 7 se leagă modelul de pe mașina de pe vast.ai, iar forma răspunsului rămâne aceeași.
- **Raportul** (`app/src/app/partner-mission/[id].tsx`): codul QR de arătat fanilor, câți oameni au ajuns, câți au cont de festival, punctele date, vizitele pe ore și ultimul rând, „Au ajuns la tine N oameni. Te costă X”. Se reîmprospătează singur la 3 secunde.
- **Prețul**: 0,50 EUR pe vizită verificată (`MISIUNI_PRICE_PER_VISIT_EUR`), din varianta 1 a modelului de business. E propunerea lui Claude, neconfirmată de echipă.
- Misiunea publicată apare imediat în lista fanilor și la http://localhost:8000/stands.

## Ce face pasul 4

- **Harta orașului** (fila „Hartă”): misiunea colectivă „Aprinde orașul”. 93 de puncte scriu „NIBIRU” peste centrul Bucureștiului și pornesc stinse. Un fan aprinde un singur punct și primește 100 de puncte.
- **Locația e citită o singură dată**, la apăsarea butonului, și nu se păstrează: serverul ține minte doar care punct s-a aprins. Ca locația să nu se poată ghici din hartă, un punct aprins de lângă el e anunțat fără nume („Cineva a aprins un punct”), iar harta nu spune cine a aprins care punct.
- **Modul de probă** (`MISIUNI_CITY_DEMO`, implicit pornit): cine nu e lângă un punct, sau nu dă locația, aprinde un punct stins ales la întâmplare. Cu `MISIUNI_CITY_DEMO=0` trebuie să fii la cel mult 150 m de un punct stins.
- **Timp real**: fiecare aprindere ajunge prin WebSocket (`/ws/city`) la toate hărțile deschise.
- **Pagina echipei**: `http://localhost:8000/city/control#CHEIA`. De acolo pornești simularea (durată și procent), o oprești sau stingi toată harta. Linkul întreg, cu cheia, e afișat de server la pornire; cheia stă în `server/data/admin_key.txt` (sau în `MISIUNI_ADMIN_KEY`).
- **Ecranul mare**: http://localhost:8000/city, aceeași hartă cu scris mare, pentru sală.
- Harta e o pagină a serverului (`server/city_pages.py`), desenată cu MapLibre peste OpenFreeMap, fără chei. În aplicație stă într-un WebView (`app/src/components/city-map.tsx`). Are nevoie de internet pentru fundal; fără internet, punctele se văd pe fond simplu.
- Cuvântul și locul se schimbă cu `MISIUNI_CITY_WORD` și `MISIUNI_CITY_CENTER` (`lat,lng`); punctele se refac la pornire.
- Tipul nou de misiune e `city_light` (`server/city.py`), pe același motor ca misiunea la stand.

## Unirea punctelor (reveal, 12 dec.)

- Din 12 dec. harta nu mai scrie un cuvânt: punctele vin din `server/shapes/kang.json` (din 12 dec., ora 11: forma adevărată de la echipă, 34 de puncte din `shapes/sursa/puncte.png`, fără umplutură, cu nume de locuri din OpenStreetMap la 31 dintre ele). La reveal nu se mai trag linii: apare întâi vederea intermediară (liniile comune celor două desene, `kang-intermediar.png`), apoi desenul cangurului, apoi al bufniței, peste puncte (`shapes/kang-cangur.png`, `kang-bufnita.png`, făcute cu `tools/make_overlays.py`). Desenele se servesc doar după pornirea reveal-ului sau proprietarului și echipei. Forma veche cu linii: `MISIUNI_CITY_SHAPE=kang-provizoriu`. Cu `MISIUNI_CITY_SHAPE=word` revine cuvântul.
- **Forma din fișier e provizorie.** Se schimbă doar fișierul: puncte cu nume, traseele primei etape (`kangaroo`), traseele adăugate în a doua (`owl`), ochii (`eyes`), câte puncte de umplutură (`decoys`), pragul (`threshold_percent`) și duratele (`timeline_s`). După o schimbare, repornește serverul: punctele se refac singure.
- **Desfășurarea:** când se aprind destule puncte (pragul, implicit 80%; se schimbă și cu `MISIUNI_CITY_THRESHOLD`), pornește numărătoarea 10..1, apoi se trasează cangurul, urmează o pauză, se trasează liniile care închid bufnița și la urmă se aprind ochii. Toate ecranele deschise merg în aceeași clipă, după ceasul serverului.
- **Ce ține forma ascunsă:** traseele pleacă de la server abia când pornește numărătoarea, ordinea punctelor e amestecată, iar cât se vede cangurul punctele pe care le atinge doar bufnița stau stinse.
- **Pagina echipei** are două butoane noi: „Unește punctele acum” (pornește numărătoarea fără să aștepte pragul; apăsat din nou, o ia de la capăt) și „Șterge desenul”. „Stinge tot” șterge și desenul.
- **Din 12 dec., ora 14:30, reveal-ul e în doi pași și fără cangur** (`two_step` în `kang.json`): „1. Unește punctele” aduce primele linii, fără numărătoare, și ele rămân pe ecran; „2. Arată forma finală” pornește o numărătoare de 5 secunde (`final_countdown`), apoi apare bufnița. Corecturile peste desenele echipei (linii tăiate și adăugate, cele trei straturi de pe burta bufniței) sunt în `server/tools/make_overlays.py`.
- **Din 12 dec., ora 15:20, desenele se trasează, nu mai apar treptat:** `server/tools/make_traces.py` scoate din desenele corectate traseele liniilor (`server/shapes/kang-trasee.json`, cheia `traces` din `kang.json`), iar harta le desenează albe pe o pânză peste hartă, bucată cu bucată, la întâmplare (aceeași ordine pe toate ecranele). După ce bufnița e completă, harta se stinge (`fade`) și un fascicul de lumină trece de la stânga la dreapta prin contur (`beam`). Unealta cere un Python cu Pillow, numpy și scipy; se rulează doar când se schimbă desenele.
- **Sunetul reveal-ului (12 dec., 17:20), doar pe ecranul mare:** butonul „🔊 Pornește sunetul” din stânga jos (browserul cere o apăsare pe pagină). Pregătirea cântă în buclă până la a doua declanșare, pe numărătoare urcă un riser, iar dropul cade exact în clipa formei finale. Piesa e `server/static/audio/reveal-muzica.mp3` (originală, generată cu Lyria 3.5 de `server/tools/make_reveal_music.py`), iar momentele ei sunt în `server/static/audio/reveal-muzica.json`.
- Fără internet, liniile și ochii se văd și pe fondul simplu.
- Cod: `server/city_shape.py` (forma), `server/city.py` (pragul și clipa de pornire, tabela `city_state`), `server/city_pages.py` (desenul).
- **Skill pentru hartă** (pentru agenți de cod, de exemplu opencode cu DeepSeek): `.opencode/skills/harta-reveal/SKILL.md` descrie strategia punctelor, traseele desenului, reveal-ul în doi pași, sunetul și verificarea. opencode îl găsește singur când e pornit din folderul proiectului. `server/tools/check_shape.py` verifică o formă fără server și fără browser.

## Planul din 12 dec. (ziua de build)

Hotărât de Daniel la 10:28: fără vast.ai, clipurile se fac cu Google AI Studio; harta are un punct pe om; misiunile de partener vin dintr-un prompt; festivalul merge offline.

- **Momentul 2, comentariu → clip** (`server/clips.py`, `clips_pages.py`, `omni.py`, `gemini.py`): comentariu → filtrul 1 (aprobarea) → filtrul 2 (regizorul, cu direcția artistului) → prompt → Gemini Omni Flash → aprobarea artistului → perete. Cel mult 5 comentarii pe rundă. Pagini: `/c` (telefon, din QR), `/wall` (ecranul mare), `/artist#CHEIE` (aceeași cheie ca la pagina echipei).
- **Cheia Google AI Studio** se pune în `server/data/gemini_key.txt` (sau în `GEMINI_API_KEY`). Fără ea: filtrele merg pe reguli simple, nu se filmează nimic, iar clipul se poate urca de mână din pagina artistului. Paginile spun mereu în ce mod rulează.
- **La demo nu scrie sala** (hotărât la 11:02): butonul „Pune cele 5 comentarii pregătite” din pagina artistului pornește o rundă cu textele din `server/demo_comments.json` (5 care trec, 2 menite să fie respinse). Se apasă înainte de prezentare. Peretele arată QR-ul doar cu `/wall?qr=1`.
- **Filtrul 1 și omul**: modelul hotărăște; ce i se pare suspect sau nesigur rămâne în starea `review` până îl acceptă sau îl respinge un om din pagina artistului. Cazurile de risc (om în pericol, amenințare) nu devin clip niciodată.
- **Filmarea merge doar cu o cheie de pe un proiect plătit** (la 12 dec.: cheia proiectului ComfyUI al lui Vlad, cu 5 USD credit; un clip de 5 s a ieșit în 35 s, 720×1280). Pe planul gratuit Omni răspunde 429. Până atunci: „Copiază promptul”, clip făcut în AI Studio, „Urcă un clip de mână”.
- **Probe fără Google**: `MISIUNI_AI_OFF=1` face ca serverul să nu vadă cheia; `MISIUNI_CLIPS_AUTORENDER=0` oprește doar filmarea pornită singură.
- **Costuri**: o filmare are `MISIUNI_CLIP_SECONDS` secunde (5) și cel mult `MISIUNI_CLIPS_BUDGET` filmări pe zi (30). `MISIUNI_CLIPS_AUTORENDER=0` face ca filmarea să pornească doar de mână.
- **Harta**: fiecare fan are un singur punct. Toate punctele le vede partenerul care a preluat misiunea de oraș (fila „Oraș”) și echipa (`/city#CHEIE`, `/city/control#CHEIE`). Forma o declanșează partenerul, de la prag în sus. `server/tools/snap_points.py` pune nume de locuri din București pe puncte.
- **Misiuni de partener din prompt**: tipul `custom`, cu dovadă prin cod QR, cuvânt/răspuns, variante sau „am făcut”. Cu cheie le scrie Gemini; fără, regulile vechi.
- **Festival și offline**: `GET /api/festivals`, harta festivalului în fila „Hartă”, coadă de coduri scanate fără internet. Centrul festivalului de probă: `MISIUNI_FESTIVAL_CENTER=lat,lng`, `MISIUNI_FESTIVAL_RADIUS_M`.
- **Probe fără să atingi baza de lucru**: `MISIUNI_DB=cale` pornește serverul pe altă bază de date.

Neîncercat încă: nimic din toate astea pe un telefon adevărat și nicio filmare reală (filtrele au rulat pe Gemini adevărat la 12 dec.).

## Ce face pasul 6 (partea socială)

- **Cod de prieten** (`server/db.py`, `server/social.py`): fiecare cont primește un cod de 6 caractere, fără 0/O și 1/I. Îl găsești în fila „Prieteni” și îl trimiți cu butonul de share sau ca QR. Prietenii te adaugă scriind codul, scanând QR-ul cu camera sau alegând o poză cu codul din galerie.
- **Cereri de prietenie**: o cerere stă `pending` până o acceptă cel care a primit-o. Dacă amândoi își trimit cerere, a doua o acceptă automat. Poți refuza o cerere sau scoate un prieten.
- **Clasament între prieteni**: în fila „Prieteni”, prietenii acceptați și tu, sortați după puncte. Rândul tău e evidențiat.
- **Misiuni în grup** (`server/groups.py`): din pagina unei misiuni sau din fila „Prieteni” creezi un grup. Bonusul de grup (10%, 20%, 30% sau 50% din punctele misiunii) e ales de partenerul care publică misiunea și e fix pentru toate grupurile ei; fanul nu îl poate schimba. Prietenii intră cu codul grupului sau sunt adăugați direct de organizator (doar prietenii lui).
- **Bonusul**: când fiecare membru al grupului a făcut misiunea, serverul dă bonusul o singură dată fiecăruia și marchează grupul `complete`. Un grup are nevoie de cel puțin 2 membri; un om poate fi într-un singur grup deschis pentru o misiune, ca bonusul să nu se poată lua de mai multe ori.
- **În aplicație**: `app/src/app/(fan)/friends.tsx` (cod, QR, cereri, clasament, grupuri), `app/src/app/friend-scan.tsx` (scanare cameră sau poză), `app/src/app/group-new.tsx` (creare), `app/src/app/group/[id].tsx` (membri, progres, cod, invitații). Pagina misiunii arată grupul tău sau butonul de creare, iar ecranul de scanare anunță bonusul primit.

## Partea socială: de ce o construim

- **Recompensa vizibilă**: cine termină misiunile primește un skin special pentru cangur, desenat ca în grafica reveal-ului (hanorac, adidași, atitudinea din desen). Nu e doar un cadou: skin-ul se vede în profil, în clasament și în feed, deci arată și celorlalți că omul a fost acolo.
- **Comentariile ca loc sigur de exprimare**: o parte din comentarii pot fi anonime. Pentru mulți, e mai ușor să spună ce simt fără nume — despre singurătate, presiune, bucurie sau despre o melodie care i-a atins. Feed-ul devine astfel și un loc de descărcare emoțională, nu doar o vitrină.
- **Feed-ul apropie fanii de artist și între ei**: oamenii se regăsesc în aceleași lucrări și în aceleași comentarii, iar opera artistului devine subiectul comun. Legătura se face prin munca lui — exact ce își dorește un artist: ca opera lui să adune oamenii la un loc.
- **Momentul live**: la reveal sunt spectatori în sală. Le putem oferi un vlog despre cum a fost închis dealul (culisele, efortul, echipa) și o sesiune scurtă de întrebări și răspunsuri. Conținutul îi ține aproape și după momentul principal.
- **Retenția**: componenta socială nu e un adaos. Ea face aplicația un loc în care revii: vezi ce au mai postat prietenii, ce a răspuns artistul, ce s-a schimbat în feed. Cu cât legăturile dintre oameni sunt mai puternice, cu atât rămân mai mult în aplicație.

Direcția pe scurt: fiecare misiune terminată lasă o urmă vizibilă (skin), fiecare sentiment poate fi spus în siguranță (comentariu anonim), iar fiecare lucrare a artistului devine un motiv de întâlnire — în aplicație și la eveniment.

## Ce face cangurul (avatarul și magazinul)

- **Cangurul fiecăruia** e desenul 2D al lui Daniel (`server/shapes/sursa/cangur.png`), cu liniile lui originale: `app/scripts/trace_kangaroo.py` le scoate din poză și le împarte pe straturi (`app/src/constants/kangaroo-paths.ts`), iar `app/src/lib/kangaroo-svg.ts` pune peste ele ce se schimbă: culoarea blănii, expresia, hainele, adidașii, un accesoriu, ochelarii și pălăria. Componenta `app/src/components/kangaroo.tsx` îl arată cu `react-native-svg`. La intrare alegi una dintre cele patru blănițe gratuite.
- **Modul de probă** (`MISIUNI_AVATAR_DEMO`, implicit pornit): toate lucrurile din catalog sunt deblocate pentru toate conturile, ca la demo să se poată arăta orice ținută. Cu `MISIUNI_AVATAR_DEMO=0` se cumpără cu puncte, ca înainte.
- **Butonul „Amestecă ținuta”** din ecranul cangurului (`POST /api/avatar/{id}/shuffle`) îmbracă la întâmplare cangurul cu lucruri pe care contul le are.
- **Magazinul** (`server/avatar.py`, `app/src/app/shop.tsx`): restul blănițelor, hainelor și accesoriilor se cumpără o singură dată cu punctele din misiuni. Ce cumperi rămâne al contului; cumpărarea pune lucrul imediat pe cangur. Din `app/src/app/avatar.tsx` schimbi ce poartă sau scoți un lucru.
- **Ce ține serverul**: catalogul și prețurile stau în `server/avatar.py`; `users.avatar_config` (JSON) ține ce poartă acum, iar `user_items` ține ce a cumpărat. Blănițele de bază nu se trec în `user_items`, fiindcă sunt gratuite.
- **Cangurul din selfie**: `users.avatar_image_url` e rezervat pentru imaginea făcută de AI. Când va exista, componenta o arată automat în locul desenului; acum câmpul e gol.
- **Cangurul 3D**: `http://localhost:8000/avatar/scene?edit=1` arată un cangur 3D făcut din forme, cu reglaje pentru trăsăturile feței (`server/avatar_pages.py`; planul e în `docs/04-avatar.md`). three.js stă în `server/static/vendor/three`, nu pe un CDN. Deocamdată e doar pagina: aplicația arată în continuare desenul plat.
- Profilul are butoanele „Personalizează cangurul” și „Magazin”; cangurul apare și în lista de prieteni, clasament, grupurile și antetul misiunilor.

## Verificări înainte de a spune „gata”

```powershell
cd app; npx tsc --noEmit; npx expo lint
```

## De ținut minte

- `MISIUNI_AI_MODE` (implicit `mock`) alege între regulile simple și modelul de pe mașina de pe vast.ai (legat la pasul 7).
- Un grup de rute (de exemplu `(partner)`) are nevoie de propriul `_layout.tsx`, altfel paza din layoutul rădăcină nu i se aplică.
- Taburile vin din `expo-router/js-tabs` (în SDK 58, `Tabs` din `expo-router` e marcat ca învechit).
- Codul QR al standului conține `MISIUNI:<cod>`. Se generează cu `micro=False`: pentru texte scurte, biblioteca ar face altfel un „Micro QR”, pe care camerele de telefon nu îl citesc.
- Dacă serverul nu se reîncarcă singur după o modificare de cod, oprește-l cu Ctrl+C și pornește-l din nou.
- Pentru APK (pasul 7): adresele `http://` au nevoie de permisiune explicită pe Android în afara Expo Go.

## Limite cunoscute

Sunt alegeri făcute ca demo-ul să fie simplu. Trebuie închise înainte de orice folosire reală.

- **Autentificarea e simulată**: id-ul utilizatorului ține loc de token. Cine știe un id poate acționa în numele acelui cont. De aici vin și două limite ale hărții: oricine își alege fața de partener poate prelua misiunea de oraș cât timp nu are proprietar (echipa o preia la pregătire; `POST /api/city/owner/release` cu cheia echipei o eliberează), iar cine știe id-ul altcuiva îi poate afla punctul primit.
- **Paginile `/stands` și `/stands/{id}` sunt publice** și arată codurile tuturor standurilor. Sunt gândite ca ecranul standului la demo. La festival trebuie puse după autentificarea partenerului, ca `/api/partner/missions/{id}/qr.png`.
- **Codurile de stand sunt scurte** (de exemplu `LIMO-4821`), ca să poată fi scrise de mână, deci pot fi ghicite. La festival: cod lung și aleator în QR, cod scurt separat pentru scris de mână și limită de încercări pe `/api/scan` și `/api/missions/{id}/complete`.
- **Codurile de prieten și de grup sunt scurte** (6 caractere) și nu sunt secrete: cine are codul poate trimite cerere sau intra în grup. La festival: coduri mai lungi, expirare și aprobare.
- **Grupurile sunt demo**: „un singur grup deschis pe misiune” și „bonusul se dă o dată” sunt verificate în cod, nu printr-o constrângere atomică în bază. Pentru festival, regulile trebuie mutate în schemă și acoperite de teste de concurență. Nu există încă blocare sau raportare a unui utilizator.
