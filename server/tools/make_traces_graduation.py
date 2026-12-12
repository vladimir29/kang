"""Scoate traseele formei `kang-graduation` din desenele din `shapes/sursa/`.

Rezultatul e `shapes/kang-graduation-trasee.json`: `middle` = traseele primelor linii
(`graduation-intermediar.png`, bustul cu cap, urechi, ochi, bot, jacheta si maini), `owl` =
restul desenului (coada, picioarele si pantofii, din `graduation.png`), `dots` = petele pline
(pupilele si nasul), `stroke` = grosimea liniei; totul in coordonatele formei (0..100).
Liniile ies curate: scheletul desenului, fara cioturi, netezit; harta le deseneaza cu capete
rotunde. Ce tine de primele linii se hotaraste dupa desenul primelor linii.

Desenele sunt negru pe alb, 1600x1600. Detaliile subtiri (nasturi, gaici, nervuri, sireturi)
ies la scara hartii ca un zgomot de fire, asa ca desenul final se curata: pastram liniile
groase, ovalele ochilor, urechile interioare, botul si gura. Pupilele si nasul sunt pline in
desenul final, asa ca le scoatem din schelet si le punem ca `dots` (cercuri pline).

Unealta de dezvoltare: cere numpy si scipy, pe care mediul serverului nu le are. Din `server/`:
    python tools/make_traces_graduation.py [previzualizare.png]   (un Python cu Pillow, numpy, scipy)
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
STROKE = 23  # grosimea masurata a liniei, in pixeli
N8 = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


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


def clean_lines(source, lab):
    """Liniile groase ale desenului final, cu fata si gura puse la loc.

    Deschiderea morfologica scoate detaliile subtiri (nasturi, gaici, nervuri, sireturi), care
    la scara hartii ar iesi ca un zgomot de fire. Readaugam componentele subtiri ale fetei care
    trebuie sa se citeasca (urechile interioare, ovalele ochilor, botul) si gura. Pupilele, nasul
    si filtrumul raman afara: pupilele si nasul se deseneaza ca `dots`, iar filtrumul e prea
    subtire ca sa se vada.
    """
    yy = np.mgrid[:source.shape[0], :source.shape[1]][0]
    opened = ndi.binary_opening(source, structure=disk(6))
    face_ids = [2, 3, 4, 5, 8]  # urechi interioare, ovalele ochilor, bot
    detail_ids = [6, 7, 10, 11, 12, 13, 14, 15, 16, 17, 18]  # pupile + detalii haine
    nose = (lab == 9) & (yy < int(32.66 * K))  # nas + filtrum; gura ramane
    mouth = (lab == 9) & ~nose
    mask = opened | np.isin(lab, face_ids) | mouth
    mask &= ~np.isin(lab, detail_ids)
    mask &= ~nose
    # cioturile mici ramase din detalii
    lab2, n2 = ndi.label(mask)
    sizes = ndi.sum(mask, lab2, range(1, n2 + 1))
    keep = np.zeros(n2 + 1, bool)
    keep[1:] = sizes >= 400
    return keep[lab2]


def plen(q):
    a = np.asarray(q, float)
    return float(np.hypot(*(np.diff(a, axis=0)).T).sum()) if len(a) > 1 else 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description="Traseele formei kang-graduation.")
    ap.add_argument("preview", nargs="?", default="trasee-graduation-previzualizare.png")
    ap.add_argument("--out", default=str(SHAPES / "kang-graduation-trasee.json"))
    ap.add_argument("--intermediar", default=str(SRC / "graduation-intermediar.png"))
    ap.add_argument("--min-owl", type=float, default=0.0,
                    help="scoate bucatile 'owl' mai scurte de atatea unitati")
    args = ap.parse_args()

    source = np.asarray(Image.open(SRC / "graduation.png").convert("L")) < 128
    mid = np.asarray(Image.open(args.intermediar).convert("L")) < 128
    lab, n = ndi.label(source)
    final = clean_lines(source, lab)

    # Petele desenate de harta (cercuri pline). Cate un cerc mare pentru fiecare pupila (ovalele
    # ochilor raman goale in primele linii, apoi ochii se umplu) si unul pentru nas. Nasturii
    # sunt prea mici la scara hartii, ii lasam afara.
    dots = [
        [37.34, 24.92, 2.4],   # pupila dreapta
        [22.97, 24.74, 2.4],   # pupila stanga
        [29.53, 29.60, 1.9],   # nasul
    ]

    skel = thin(final)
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
        pts = [(x, y) for y, x in pix]
        if not closed and ends[0]:
            pts.insert(0, jcent[ends[0]][::-1])
        if not closed and ends[1]:
            pts.append(jcent[ends[1]][::-1])
        first = [bool(mid[min(int(round(y)), mid.shape[0] - 1), min(int(round(x)), mid.shape[1] - 1)]) for x, y in pts]
        paths.append((pts, first))

    out = {"middle": [], "owl": []}
    for pts, first in paths:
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
            seg = smooth(pts[max(0, a - 1):b + 1] if a else pts[a:b + 1])
            seg = simplify(seg, 1.0) / K
            if len(seg) >= 2:
                out["middle" if is_first else "owl"].append([[round(float(x), 2), round(float(y), 2)] for x, y in seg])

    if args.min_owl > 0:
        out["owl"] = [q for q in out["owl"] if plen(q) >= args.min_owl]
    out["dots"] = dots
    out["stroke"] = round(STROKE / K, 2)
    path = Path(args.out)
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    length = lambda ps: sum(plen(q) for q in ps)
    print(f"middle: {len(out['middle'])} trasee, {length(out['middle']):.0f} unitati; "
          f"owl: {len(out['owl'])} trasee, {length(out['owl']):.0f} unitati; "
          f"{len(dots)} pete; {path.stat().st_size} octeti")

    # previzualizare: primele linii singure, apoi tot desenul (restul cu alta culoare, doar aici)
    S = 1100
    img = Image.new("RGB", (S * 2 + 10, S), (11, 10, 32))
    draw = ImageDraw.Draw(img)
    shape_path = SHAPES / "kang-graduation.json"
    points = json.loads(shape_path.read_text(encoding="utf-8")).get("points", {}) if shape_path.exists() else {}
    w = max(1, int(out["stroke"] * S / 100))
    for col, sets in enumerate(((("middle", (255, 255, 255)),), (("owl", (255, 120, 220)), ("middle", (255, 255, 255))))):
        ox = col * (S + 10)
        for key, rgb in sets:
            for q in out[key]:
                xy = [(ox + x * S / 100, y * S / 100) for x, y in q]
                draw.line(xy, fill=rgb, width=w, joint="curve")
                for x, y in (xy[0], xy[-1]):
                    draw.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=rgb)
        if col:
            for x, y, r in dots:
                draw.ellipse((ox + (x - r) * S / 100, (y - r) * S / 100, ox + (x + r) * S / 100, (y + r) * S / 100), fill=(255, 120, 220))
        for name, (x, y) in points.items():
            draw.ellipse((ox + x * S / 100 - 7, y * S / 100 - 7, ox + x * S / 100 + 7, y * S / 100 + 7), fill=(198, 255, 61))
            draw.text((ox + x * S / 100 + 9, y * S / 100 - 13), name[1:], fill=(150, 150, 150))
    img.save(args.preview)


if __name__ == "__main__":
    main()
