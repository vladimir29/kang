"""Scoate traseele formei `kang-graduation` din desenele din `shapes/sursa/`.

Rezultatul e `shapes/kang-graduation-trasee.json`: `middle` = traseele primelor linii
(corpul de sub jacheta: coada, picioarele si adidasii, taiate din `graduation.png` dupa
regiune), `owl` = restul desenului (capul, jacheta, mainile, ochiul din stanga doar cu
contur), `dots` = petele pline (nasul, nasturii mici), `fills` = irisul plin al ochiului
din dreapta si `holes` = sclipirile lui (gauri in iris), `stroke` = grosimea de referinta
a conturului si `widths` = grosimea fiecarui traseu, in aceeasi ordine ca traseele. Totul
e in coordonatele formei (0..100), cu y in jos.

Desenele sunt negru pe alb, 1600x1600. Nu mai curatam liniile: toate detaliile (nasturi,
gaici, nervuri, sireturi, cusaturi) raman in trasee, cu grosimea lor reala; harta le
deseneaza mai subtiri decat conturul, ca sa se citeasca. `middle` se taie din desenul
final dupa regiune, nu prin filtrarea componentelor: aproape tot desenul e o singura
componenta. Petele pline mici (nasul, nasturii) se scot din linii si se pun in `dots`, ca
sa nu iasa ca niste noduri; irisul plin se pune in `fills`, iar sclipirile lui se taie ca
`holes`, ca sa se vada ca in desen.

Unealta de dezvoltare: cere numpy si scipy, pe care mediul serverului nu le are. Din `server/`:
    python tools/make_traces_graduation.py [previzualizare.png]
    python tools/make_traces_graduation.py --out alt.json --intermediar alt.png previz.png
"""

import argparse
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent.parent
SHAPES = HERE / "shapes"
SRC = SHAPES / "sursa"
K = 16  # pixeli pe unitate (desenele sunt 1600x1600, forma e 0..100)
STROKE = 23  # grosimea de referinta a conturului, in pixeli
N8 = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
MIN_W, MAX_W = 0.30, 1.60  # grosimea unui traseu, in unitati
DOT_MAX, DOT_ROUND = 1.60, 0.65  # sub atatea unitati si aproape rotund = pata plina


def neighbours(img):
    """P2..P9 in ordinea Zhang-Suen: N, NE, E, SE, S, SV, V, NV."""
    r = np.roll
    return [r(img, 1, 0), r(r(img, 1, 0), -1, 1), r(img, -1, 1), r(r(img, -1, 0), -1, 1),
            r(img, -1, 0), r(r(img, -1, 0), 1, 1), r(img, 1, 1), r(r(img, 1, 0), 1, 1)]


def thin(mask):
    img = mask.astype(np.uint8)
    while True:
        removed = 0
        for step in (0, 1):
            p = neighbours(img)
            b = sum(p)
            a = sum((p[i] == 0) & (p[(i + 1) % 8] == 1) for i in range(8))
            if step == 0:
                c = (p[0] * p[2] * p[4] == 0) & (p[2] * p[4] * p[6] == 0)
            else:
                c = (p[0] * p[2] * p[6] == 0) & (p[0] * p[4] * p[6] == 0)
            kill = (img == 1) & (b >= 2) & (b <= 6) & (a == 1) & c
            removed += int(kill.sum())
            img[kill] = 0
        if not removed:
            return img.astype(bool)


def farthest(start, cells):
    dist, queue, last = {start: 0}, deque([start]), start
    prev = {}
    while queue:
        cur = queue.popleft()
        last = cur
        for dy, dx in N8:
            nxt = (cur[0] + dy, cur[1] + dx)
            if nxt in cells and nxt not in dist:
                dist[nxt] = dist[cur] + 1
                prev[nxt] = cur
                queue.append(nxt)
    return last, prev


def n8(c, cells):
    return [(c[0] + dy, c[1] + dx) for dy, dx in N8 if (c[0] + dy, c[1] + dx) in cells]


def trace_loop(cells):
    """Daca bucata e un inel curat, intoarce traseul inchis; altfel None.

    Un inel cu coada (de pilda conturul urechii, care se uneste cu capul) nu e inel:
    il lasam lui `chain`, ca sa nu pierdem coada. Aici mergem doar pe inele fara capete,
    alegand mereu continuarea cea mai dreapta, ca sa nu sarim pe scurtatura diagonalei.
    """
    cells = set(cells)
    if len(cells) < 8 or any(len(n8(c, cells)) < 2 for c in cells):
        return None
    start = min(cells)
    path, prev, cur, dirv = [start], None, start, None
    for _ in range(len(cells) * 4):
        cand = [n for n in n8(cur, cells) if n != prev]
        if not cand:
            return None
        if len(cand) == 1 or dirv is None:
            nxt = cand[0]
        else:
            def straight(n):
                v = (n[0] - cur[0], n[1] - cur[1])
                return (v[0] * dirv[0] + v[1] * dirv[1]) / (np.hypot(*v) * np.hypot(*dirv))
            nxt = max(cand, key=straight)
        path.append(nxt)
        if nxt == start:
            return path
        dirv = (nxt[0] - cur[0], nxt[1] - cur[1])
        prev, cur = cur, nxt
    return None


def chain(cells):
    """Pixelii unei bucati de schelet, in ordine, de la un capat la celalalt."""
    a, _ = farthest(next(iter(cells)), cells)
    b, prev = farthest(a, cells)
    path = [b]
    while path[-1] != a:
        path.append(prev[path[-1]])
    return path


def smooth(pts, win=12):
    pts = np.asarray(pts, float)
    if len(pts) < 5:
        return pts
    out = pts.copy()
    for i in range(1, len(pts) - 1):
        w = min(win, i, len(pts) - 1 - i)
        out[i] = pts[i - w:i + w + 1].mean(0)
    return out


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    d = b - a
    n = np.hypot(*d)
    rel = pts - a
    dist = np.abs(d[0] * rel[:, 1] - d[1] * rel[:, 0]) / n if n > 0 else np.hypot(*rel.T)
    i = int(dist.argmax())
    if dist[i] <= tol:
        return np.array([a, b])
    return np.vstack([simplify(pts[:i + 1], tol)[:-1], simplify(pts[i:], tol)])


def disk(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def hull(points, tol=1.2):
    """Conturul convex al unui nor de pixeli, simplificat (irisul si sclipirile sunt ovale)."""
    pts = sorted(set(map(tuple, points)))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    ring = np.asarray(lower[:-1] + upper[:-1], float)
    return [tuple(p) for p in simplify(ring, tol)]


def eye_fill(lab, idx):
    """Irisul plin (contur convex) si gaurile lui (sclipirile), in coordonatele formei."""
    m = lab == idx
    ys, xs = np.where(m)
    y0, x0 = ys.min(), xs.min()
    sub = m[y0:ys.max() + 1, x0:xs.max() + 1]
    bg, bn = ndi.label(~sub)
    holes = []
    for h in range(1, bn + 1):
        hm = bg == h
        if hm[0, :].any() or hm[-1, :].any() or hm[:, 0].any() or hm[:, -1].any():
            continue  # atinge marginea: e fundalul din afara irisului
        hy, hx = np.where(hm)
        holes.append(hull(list(zip(hx + x0, hy + y0))))
    scale = lambda ring: [[round(float(px) / K, 2), round(float(py) / K, 2)] for px, py in ring]
    return scale(hull(list(zip(xs, ys)))), [scale(h) for h in holes]


def band_mask(shape, polyline, radius):
    """Banda de jur-imprejurul unei linii, in coordonatele formei."""
    pil = Image.fromarray(np.zeros(shape, np.uint8))
    ImageDraw.Draw(pil).line([(px * K, py * K) for px, py in polyline], fill=255, width=3)
    return ndi.distance_transform_edt(~(np.asarray(pil) > 0)) <= radius * K


def poly_mask(shape, points):
    """Interiorul unui poligon, in coordonatele formei."""
    pil = Image.fromarray(np.zeros(shape, np.uint8))
    ImageDraw.Draw(pil).polygon([(px * K, py * K) for px, py in points], fill=255)
    return np.asarray(pil) > 0


def middle_mask(source):
    """Primele linii: corpul de sub jacheta (burta, spatele, coada, pulpele, adidasii).

    Burta, spatele si pulpele sunt benzi subtiri in jurul liniilor din desen. Coada se ia
    ca o banda in jurul liniei ei, dar numai liniile groase, ca sa nu intre si nervurile
    jachetei. Cusaturile jachetei de langa baza cozii se taie. La burta raman afara litera
    U, gheara mica si catarama; la pulpe, ghearele care se vad peste picioare. Restul
    picioarelor si adidasii vin din tot ce e sub tiv (y >= 63).
    """
    yy, xx = np.mgrid[:source.shape[0], :source.shape[1]]
    x, y = xx / K, yy / K
    thick = ndi.binary_opening(source, structure=disk(6))
    tail = [(58.5, 49.0), (63.5, 54.5), (68.5, 60.5), (73.5, 67.0),
            (78.5, 74.0), (84.0, 80.0), (89.5, 84.5), (94.0, 87.0)]
    band = band_mask(source.shape, tail, 3.5)
    seam = (x < 54.0) & (y > 38.0) & (y < 49.5)  # cusaturile jachetei de langa coada
    tail_mask = band & thick & ~seam & (y >= 54.0)  # fara varful subtire de sub jacheta
    hands = ((x >= 16.5) & (x <= 31.5) & (y >= 54.5) & (y <= 68.5)) | \
            ((x >= 27.5) & (x <= 38.5) & (y >= 54.5) & (y <= 68.5))
    hem = (x >= 27.0) & (x <= 52.0) & (y >= 61.5) & (y <= 67.5)
    lower = source & (y >= 63.0) & ~hands & ~hem

    # Spatele: linia groasa care urca de la baza cozii pana la gluga.
    back = [(55.5, 38.0), (56.4, 39.0), (58.0, 40.0), (59.2, 41.0), (60.2, 42.0),
            (61.2, 43.0), (62.0, 44.0), (62.8, 45.0), (63.5, 46.0), (64.1, 47.0),
            (64.8, 48.0), (65.3, 49.0), (65.8, 50.0), (66.2, 51.0), (66.7, 52.0),
            (67.1, 53.0), (67.5, 54.0)]
    back_mask = band_mask(source.shape, back, 2.2) & thick

    # Burta: conturul subtire dintre jacheta deschisa si spate, luat ca benzi subtiri
    # in jurul liniei. Fara litera U, fara gheara mica si fara catarama jachetei.
    belly_lines = (
        [(35.0, 44.0), (35.8, 42.5), (36.8, 41.8), (37.3, 41.5)],  # arcada stanga
        [(38.3, 41.3), (39.5, 41.6), (40.6, 42.2), (41.5, 43.3)],  # arcada dreapta
        [(34.9, 44.0), (34.6, 45.0), (34.4, 46.5), (34.5, 48.0),
         (34.6, 49.5), (34.8, 50.5), (34.6, 51.5)],                # marginea stanga
        [(41.5, 43.5), (42.0, 45.0), (42.5, 46.5), (42.8, 48.0),
         (42.8, 49.5), (42.7, 51.0), (42.4, 52.0), (42.0, 53.0),
         (41.5, 54.0), (41.0, 55.0), (40.5, 56.0), (39.8, 57.0),
         (39.0, 57.8)],                                            # marginea dreapta
        [(35.7, 50.1), (36.5, 50.0), (37.1, 50.0)],                # linia pungii, sus
        [(35.5, 51.6), (36.4, 51.5), (37.2, 51.4)],                # linia pungii, jos
    )
    belly = np.zeros_like(source, bool)
    for line in belly_lines:
        belly |= band_mask(source.shape, line, 1.1)
    belly &= source
    belly &= ~((x >= 30.5) & (x <= 33.8) & (y >= 45.5) & (y <= 50.5))  # litera U
    belly &= ~((x >= 43.0) & (x <= 44.5) & (y >= 44.5) & (y <= 48.0))  # gheara mica
    belly &= ~((x >= 43.0) & (y >= 51.5) & (y <= 54.0))  # catarama jachetei

    # Pulpele: liniile picioarelor urca pana sub tiv, dar ghearele mari raman afara.
    hands_tight = poly_mask(source.shape, [(26.5, 57.5), (32.5, 57.5), (33.8, 60.5),
                                           (33.5, 62.5), (33.5, 65.0), (32.0, 66.0),
                                           (30.0, 65.0), (28.0, 63.0), (26.0, 60.0)]) | \
                  poly_mask(source.shape, [(33.0, 57.5), (38.5, 57.5), (40.5, 60.0),
                                           (40.0, 61.5), (39.5, 62.5), (39.5, 65.0),
                                           (38.0, 66.0), (36.0, 65.0), (34.5, 62.0)])
    hem_tight = poly_mask(source.shape, [(25.5, 57.0), (30.0, 57.5), (35.0, 59.0),
                                         (40.0, 60.5), (42.5, 61.5), (42.5, 63.0),
                                         (38.0, 61.5), (33.0, 60.0), (28.0, 59.0),
                                         (25.5, 58.5)])
    calf = np.zeros_like(source, bool)
    for line in (
        [(31.0, 62.0), (32.0, 66.0), (33.0, 70.0), (34.0, 74.0)],
        [(34.5, 64.5), (36.0, 68.0), (37.5, 72.0), (38.5, 75.0)],
    ):
        calf |= band_mask(source.shape, line, 2.0)
    calf &= source & ~hands_tight & ~hem_tight

    mask = tail_mask | lower | back_mask | belly | calf
    lab, n = ndi.label(mask)  # scoatem firele de praf ramase
    sizes = ndi.sum(mask, lab, range(1, n + 1))
    keep = np.zeros(n + 1, bool)
    keep[1:] = sizes >= 100
    return keep[lab]


def small_dots(lab, n):
    """Nasturii mici si rotunzi: ii scoatem din linii si ii desenam ca pete pline."""
    dots, mask = [], np.zeros(lab.shape, bool)
    for i in range(2, n + 1):
        m = lab == i
        ys, xs = np.where(m)
        w, h = (xs.max() - xs.min() + 1) / K, (ys.max() - ys.min() + 1) / K
        if max(w, h) <= DOT_MAX and min(w, h) / max(w, h) >= DOT_ROUND:
            cy, cx = ndi.center_of_mass(m)
            dots.append([round(cx / K, 2), round(cy / K, 2), round(0.5 * max(w, h), 2)])
            mask |= m
    return dots, mask


def plen(q):
    a = np.asarray(q, float)
    return float(np.hypot(*(np.diff(a, axis=0)).T).sum()) if len(a) > 1 else 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description="Traseele formei kang-graduation.")
    ap.add_argument("preview", nargs="?", default="trasee-graduation-previzualizare.png")
    ap.add_argument("--out", default=str(SHAPES / "kang-graduation-trasee.json"))
    ap.add_argument("--intermediar", default=str(SRC / "graduation-intermediar.png"),
                    help="unde se scrie desenul primelor linii (masca generata)")
    ap.add_argument("--min-owl", type=float, default=0.0,
                    help="scoate bucatile 'owl' mai scurte de atatea unitati")
    args = ap.parse_args()

    source = np.asarray(Image.open(SRC / "graduation.png").convert("L")) < 128
    lab, n = ndi.label(source)
    yy = np.mgrid[:source.shape[0], :source.shape[1]][0]
    edt = ndi.distance_transform_edt(source)

    # Ochiul din dreapta (al nostru) are irisul plin, cu cele trei sclipiri ca gauri; ochiul
    # din stanga ramane doar contur (irisul si sclipirile lui se traseaza ca linii). Nasul si
    # nasturii mici raman pete pline.
    iris, sparkles = eye_fill(lab, 6)
    face_dots = [[29.53, 29.60, 1.9]]   # nasul
    button_dots, button_mask = small_dots(lab, n)
    dots = face_dots + button_dots

    # Liniile: tot desenul, fara irisul plin. Nasul si filtrumul se scot din componenta
    # fetei, dar gura ramane.
    nose = (lab == 9) & (yy < int(32.66 * K))
    lines = source & ~np.isin(lab, [6]) & ~nose & ~button_mask

    mid = middle_mask(source)
    only = np.full(source.shape, 255, np.uint8)
    only[mid] = 0
    Image.fromarray(only).save(args.intermediar)

    skel = thin(lines)
    p = neighbours(skel.astype(np.uint8))
    crossings = sum((p[i] == 0) & (p[(i + 1) % 8] == 1) for i in range(8))
    junction = ndi.binary_dilation(skel & (crossings >= 3), structure=np.ones((3, 3))) & skel
    jlab, jn = ndi.label(junction, structure=np.ones((3, 3)))
    jcent = {i: ndi.center_of_mass(jlab == i) for i in range(1, jn + 1)}
    clab, cn = ndi.label(skel & ~junction, structure=np.ones((3, 3)))
    jgrow = ndi.grey_dilation(jlab, size=(5, 5))  # ce nod e langa un capat de bucata

    paths = []
    for i in range(1, cn + 1):
        cells = set(zip(*np.where(clab == i)))
        loop = trace_loop(cells)
        if loop:
            pix, ends, closed = loop, [0, 0], True
        else:
            pix = chain(cells)
            ends = [jgrow[pix[0]], jgrow[pix[-1]]]
            length = len(pix)
            closed = False
            if ends[0] == 0 and ends[1] == 0 and length < len(cells) * 0.7 and length > 20:
                pix = pix + [pix[0]]  # inel inchis
            if (ends[0] == 0) != (ends[1] == 0) and length < STROKE * 1.7:
                continue  # ciot: un capat liber, scurt
            if ends[0] == 0 and ends[1] == 0 and length < STROKE:
                continue  # fir de praf
        # Grosimea traseului: a 70-a percentila a diametrului local (2 * distanta la alb).
        w = float(np.percentile([2 * edt[y, x] for y, x in pix], 70)) / K
        w = round(max(MIN_W, min(MAX_W, w)), 2)
        pts = [(x, y) for y, x in pix]
        if not closed and ends[0]:
            pts.insert(0, jcent[ends[0]][::-1])
        if not closed and ends[1]:
            pts.append(jcent[ends[1]][::-1])
        first = [bool(mid[min(int(round(y)), mid.shape[0] - 1), min(int(round(x)), mid.shape[1] - 1)]) for x, y in pts]
        paths.append((pts, first, w))

    out = {"middle": [], "owl": [], "widths": {"middle": [], "owl": []}}
    for pts, first, w in paths:
        # bucati scurte de alta culoare (la noduri) trec la vecinul lor
        runs, start = [], 0
        for j in range(1, len(pts) + 1):
            if j == len(pts) or first[j] != first[start]:
                runs.append([start, j, first[start]])
                start = j
        changed = True
        while changed and len(runs) > 1:
            changed = False
            for r in runs:
                if r[1] - r[0] < STROKE * 1.3:
                    j = runs.index(r)
                    other = runs[j - 1] if j > 0 else runs[j + 1]
                    other[0], other[1] = min(other[0], r[0]), max(other[1], r[1])
                    runs.remove(r)
                    changed = True
                    break
        for a, b, is_first in runs:
            raw = pts[max(0, a - 1):b + 1] if a else pts[a:b + 1]
            seg = smooth(raw, max(1, min(12, len(raw) // 10)))
            seg = simplify(seg, 1.0) / K
            if len(seg) >= 2:
                key = "middle" if is_first else "owl"
                out[key].append([[round(float(x), 2), round(float(y), 2)] for x, y in seg])
                out["widths"][key].append(w)

    if args.min_owl > 0:
        pairs = [(q, w) for q, w in zip(out["owl"], out["widths"]["owl"]) if plen(q) >= args.min_owl]
        out["owl"] = [q for q, _ in pairs]
        out["widths"]["owl"] = [w for _, w in pairs]
    out["dots"] = dots
    out["fills"] = [iris]
    out["holes"] = sparkles
    out["stroke"] = round(STROKE / K, 2)
    path = Path(args.out)
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    length = lambda ps: sum(plen(q) for q in ps)
    print(f"middle: {len(out['middle'])} trasee, {length(out['middle']):.0f} unitati; "
          f"owl: {len(out['owl'])} trasee, {length(out['owl']):.0f} unitati; "
          f"{len(dots)} pete, {len(out['fills'])} umpluturi, {len(sparkles)} sclipiri; "
          f"grosimi {min(out['widths']['middle'] + out['widths']['owl']):.2f}.."
          f"{max(out['widths']['middle'] + out['widths']['owl']):.2f}; {path.stat().st_size} octeti")

    # previzualizare: primele linii singure, apoi tot desenul (restul cu alta culoare, doar aici)
    S = 1100
    img = Image.new("RGB", (S * 2 + 10, S), (11, 10, 32))
    draw = ImageDraw.Draw(img)
    shape_path = SHAPES / "kang-graduation.json"
    points = json.loads(shape_path.read_text(encoding="utf-8")).get("points", {}) if shape_path.exists() else {}
    for col, sets in enumerate(((("middle", (255, 255, 255)),), (("owl", (255, 120, 220)), ("middle", (255, 255, 255))))):
        ox = col * (S + 10)
        for key, rgb in sets:
            for q, w in zip(out[key], out["widths"][key]):
                lw = max(1, int(round(w * S / 100)))
                xy = [(ox + x * S / 100, y * S / 100) for x, y in q]
                draw.line(xy, fill=rgb, width=lw, joint="curve")
                for x, y in (xy[0], xy[-1]):
                    draw.ellipse((x - lw / 2, y - lw / 2, x + lw / 2, y + lw / 2), fill=rgb)
        if col:
            for x, y, r in dots:
                draw.ellipse((ox + (x - r) * S / 100, (y - r) * S / 100, ox + (x + r) * S / 100, (y + r) * S / 100), fill=(255, 120, 220))
            for f in out["fills"]:
                draw.polygon([(ox + x * S / 100, y * S / 100) for x, y in f], fill=(255, 120, 220))
            for h in out["holes"]:
                draw.polygon([(ox + x * S / 100, y * S / 100) for x, y in h], fill=(11, 10, 32))
        for name, (x, y) in points.items():
            draw.ellipse((ox + x * S / 100 - 7, y * S / 100 - 7, ox + x * S / 100 + 7, y * S / 100 + 7), fill=(198, 255, 61))
            draw.text((ox + x * S / 100 + 9, y * S / 100 - 13), name[1:], fill=(150, 150, 150))
    img.save(args.preview)


if __name__ == "__main__":
    main()
