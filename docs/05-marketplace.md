# 05 · Marketplace — magazinul de puncte

> **Stare:** merge în demo: cosmetice pentru cangur și o vitrină de oferte de la parteneri (mock, doar în UI).
> **Demo:** L1 (punctele se cheltuie pe cangur)
> **Proprietar:** _de completat_
> **Cod:** `server/avatar.py`, `server/db.py`
> **Ecrane:** `app/src/app/shop.tsx`, `app/src/app/avatar.tsx`

## 1. Ce face

Fanul strânge puncte din misiuni și le cheltuie pe lucruri pentru cangur: blănițe, haine, pălării, ochelari și obiecte. Ce cumpără rămâne al contului. Punctele sunt aceeași monedă pentru magazin și pentru clasament.

## 2. Stare azi

| Componentă | Unde | Ce face |
|---|---|---|
| Catalogul | `server/avatar.py` | 27 de lucruri, 5 categorii, prețuri între 0 și 130 de puncte |
| Cumpărarea | `server/avatar.py` | `POST /api/avatar/{user_id}/buy` |
| Echiparea | `server/avatar.py` | `POST /api/avatar/{user_id}/equip` |
| Portofelul | `server/db.py` | `users.points`, scăzut la cumpărare |
| Proprietatea | `server/db.py` | `user_items (user_id, item_id, acquired_at)` |
| Ecrane | `shop.tsx`, `avatar.tsx` | listă, preț, „cumpără”, „echipează”, link la itemii blocați |
| Ofertele partenerilor | `app/src/lib/offers.ts`, `app/src/components/shop-offers.tsx` | vitrina „Parteneri” din `shop.tsx`: 10 oferte statice, filtru pe categorii, cod demonstrativ generat local; fără server, fără scădere de puncte |

Economia de puncte:

- Misiunile dau `missions.points`; partenerul poate alege până la 500 (`MAX_POINTS` în `server/ai.py`).
- Orașul dă 100 de puncte pentru un punct aprins.
- Bonusul de grup este 10–50% din punctele misiunii, fix pe misiune.
- Itemii plătiți costă între 25 și 130 de puncte; blănițele de bază sunt gratuite.

## 3. Reguli

1. Prețul se scade o singură dată. Al doilea buy întoarce `already_owned`.
2. Nu poți cumpăra fără destule puncte: `not_enough_points`.
3. Cumpărarea echipează imediat lucrul.
4. Blănițele gratuite nu se cumpără (`item_free`).
5. Punctele sunt globale: aceleași puncte pentru magazin, clasament și bonusuri.
6. Lucrurile cumpărate rămân ale contului; nu expiră.

## 4. Ce lipsește

| # | Ce | Gata când |
|---|---|---|
| 1 | **Recompense reale** — voucher, băutură, merch, cu stoc și cod de redemption | un item are stoc, iar cumpărarea dă un cod unic care se poate valida la stand |
| 2 | **Istoric de tranzacții** — acum doar `user_items.acquired_at` | se poate vedea ce a cumpărat, când și cu ce puncte |
| 3 | **Refund sau restore** — un item cumpărat din greșeală | există o regulă clară, nu doar „nu se poate” |
| 4 | **Prețuri per festival sau partener** — acum catalogul e global | un sponsor poate avea propriul item și preț |
| 5 | **Puncte câștigate vs. puncte curente** — acum cumpărăturile te coboară în clasament | decizia e luată și scrisă în `03-social.md` |
| 6 | **Cumpărare atomică** — acum se citește `points`, apoi se scade; două cereri simultane pot duce punctele sub zero | `UPDATE ... WHERE points >= ?` sau `CHECK (points >= 0)` plus test de concurență |
| 7 | **UI de confirmare** — „sigur cumperi?”, „nu ai destule puncte”, link la misiuni | niciun buy accidental |
| 8 | **Cadou** — un item cumpărat pentru altcineva | se poate, cu limită și jurnal |
| 9 | **Itemi finanțați de partener** — sponsorul plătește, fanul primește | se vede în raportul partenerului |

**Propuneri `[PROPUS]`** (detalii în `10-analiza-si-propuneri.md`, P5, și în `04-avatar.md` §3.6):

- **Itemii 5 și 6 împreună.** `users.points_earned` doar crește și e citit de clasament și de bonusul de grup. `users.points` rămâne portofelul, cu `CHECK (points >= 0)`. Cumpărarea scade cu `UPDATE ... WHERE points >= ?` și verifică faptul că s-a schimbat un rând. Am verificat în cod că ambele probleme sunt reale.
- **Itemul 9.** Dacă trece cangurul 3D, un lucru de partener e o piesă existentă cu altă textură (șapca sponsorului). Nu cere geometrie nouă.
- **Catalogul.** Cu cangurul 3D, pălăriile, ochelarii și obiectele nu mai pot fi emoji. Propunerea pornește cu 17 lucruri în loc de 27.

## 5. Decizii deschise

| Întrebare | De ce contează | Cui |
|---|---|---|
| Clasamentul folosește punctele curente sau totalul câștigat? | acum cumpărăturile te coboară; poate descuraja cumpărarea | Daniel |
| Recompense reale în demo sau doar pe slide? | stoc, logistică, partener | Daniel |
| Un item se poate cumpăra cadou? | social, dar și abuz | Vlad |
| Prețurile rămân în puncte sau se exprimă și în euro? | pentru sponsor, euro e limba lui | Daniel |
| Catalogul se schimbă per festival? | NIBIRU vs. Beach, Please! | Vlad |

## 6. Scop la hackathon

- **L1:** ce există deja — cosmetice, cumpărare, echipare.
- **L2:** vouchere cu stoc și cod, dacă un partener le dă la timp.
- **L3:** piață de itemi per partener, cadouri.
- **Nu se construiește:** plăți reale, integrare Festipay, facturare.

## 7. Jurnal de implementare

| Data | Commit | Funcție | Ce s-a schimbat | Ce a rămas | Conversația sursă |
|---|---|---|---|---|---|
| — | — | catalog + prețuri | — | — | pasul 7 |
| — | — | cumpărare + echipare | — | — | pasul 7 |
| 2026-12-13 | — | două taburi în magazin | comutator „Cangur / Parteneri” în `shop.tsx` (și `?section=partners`); vitrină de 10 oferte mock în `offers.ts` și `shop-offers.tsx`, filtru pe categorii, cod demonstrativ generat local; titlul devine „Magazin” | redeem real, stoc, cod validabil; ofertele nu ating serverul și nu scad puncte | — |
| — | — | recompense reale | — | — | — |
| — | — | istoric + refund | — | — | — |
| — | — | cumpărare atomică | — | — | — |
