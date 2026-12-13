"""Verifică un fișier de formă din `shapes/` fără să pornească serverul și fără browser.

Spune câte puncte are forma, pragul, amprenta (digest), distanțele dintre puncte în metri și, dacă forma are
trasee (`traces`), cât de departe stă fiecare punct de cea mai apropiată linie a desenului. Nu scrie nimic.
Merge cu Python-ul serverului (doar biblioteca standard).

Folosire (din `server/`):
    .venv/Scripts/python.exe tools/check_shape.py                   # shapes/kang.json
    .venv/Scripts/python.exe tools/check_shape.py shapes/alta.json

Iese cu 1 dacă forma nu se poate încărca sau dacă are o problemă marcată cu PROBLEMĂ.
"""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from city_shape import Shape, shape_digest  # noqa: E402

CENTER = (44.4355, 26.1025)  # centrul implicit din city.py
RADIUS_M = 150  # raza în care un fan își aprinde punctul (city.py, LAYOUT["radius_m"])
FAR_UNITS = 2.5  # un punct mai departe de atât de orice linie nu pare să stea pe desen


def seg_dist(p, a, b) -> float:
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "shapes" / "kang.json"
    out = sys.stdout
    if hasattr(out, "reconfigure"):
        out.reconfigure(encoding="utf-8")
    text = path.read_text(encoding="utf-8")
    raw = json.loads(text)
    try:
        shape = Shape(path.stem, raw, shape_digest(text, raw), CENTER)
    except Exception as exc:  # fișier greșit: spunem de ce și ne oprim
        print(f"PROBLEMĂ: forma nu se încarcă: {exc}")
        return 1

    bad = 0
    pts = {k: (float(v[0]), float(v[1])) for k, v in raw["points"].items()}
    total = len(shape.points)
    m_per_unit = float(raw.get("size_m", 7000)) / 100 if (shape.traces or shape.image_files) else None
    print(f"forma: {path.name} | puncte: {len(pts)} + {len(shape.decoy_idx)} de umplutură = {total}")
    print(f"prag: {shape.threshold_percent}% = {shape.threshold(total)} puncte | în doi pași: {shape.two_step}")
    print(f"amprenta (digest): {shape.digest}  (dacă se schimbă, punctele se refac la pornire și harta se stinge)")
    print("durate (s): " + ", ".join(f"{k}={v:g}" for k, v in shape.timeline.items()))

    outside = [k for k, (x, y) in pts.items() if not (0 <= x <= 100 and 0 <= y <= 100)]
    if outside and m_per_unit:
        bad += 1
        print(f"PROBLEMĂ: puncte în afara pătratului 0..100: {outside}")

    if m_per_unit:
        print(f"pătratul desenului: {raw.get('size_m', 7000)} m pe latură, deci 1 unitate = {m_per_unit:.0f} m")
        pairs = sorted(
            (math.dist(pts[a], pts[b]) * m_per_unit, a, b) for i, a in enumerate(pts) for b in list(pts)[i + 1:]
        )
        near = [(d, a, b) for d, a, b in pairs if d < 2 * RADIUS_M]
        print(f"cele mai apropiate două puncte: {pairs[0][1]} și {pairs[0][2]}, {pairs[0][0]:.0f} m")
        if near:
            print(f"atenție: {len(near)} perechi mai apropiate de {2 * RADIUS_M} m (razele de aprindere se ating): "
                  + ", ".join(f"{a}-{b} {d:.0f} m" for d, a, b in near[:8]))

    places = raw.get("places") or {}
    unnamed = [k for k in pts if not str(places.get(k, "")).strip()]
    dup = sorted({v for v in places.values() if list(places.values()).count(v) > 1})
    print(f"nume de locuri: {len(pts) - len(unnamed)} din {len(pts)}" + (f" | fără nume: {unnamed}" if unnamed else ""))
    if dup:
        print(f"atenție: același nume la mai multe puncte: {dup}")

    tr = shape.traces
    if tr:
        segs = {key: [(q[i], q[i + 1]) for q in tr.get(key, []) for i in range(len(q) - 1)] for key in ("middle", "owl")}
        print(f"trasee: primele linii {len(tr.get('middle', []))}, restul desenului {len(tr.get('owl', []))}, "
              f"pete {len(tr.get('dots', []))}, grosime {tr.get('stroke')} unități")
        wd = tr.get("widths")
        if wd:
            short = [k for k in ("middle", "owl") if len(wd.get(k, [])) != len(tr.get(k, []))]
            allw = wd.get("middle", []) + wd.get("owl", [])
            if short:
                bad += 1
                print(f"PROBLEMĂ: `widths` nu are aceeași lungime ca traseele la: {', '.join(short)}")
            elif allw:
                print(f"grosimi pe trasee: {min(allw):.2f}..{max(allw):.2f} unități")
        if tr.get("fills"):
            print(f"umpluturi: {len(tr['fills'])}, sclipiri (găuri): {len(tr.get('holes', []))}")
        if not segs["middle"] or not segs["owl"]:
            bad += 1
            print("PROBLEMĂ: lipsesc traseele primelor linii sau ale desenului final")
        every = segs["middle"] + segs["owl"]
        far, on_first = [], 0
        for k, p in pts.items():
            d_all = min(seg_dist(p, a, b) for a, b in every) if every else 1e9
            d_first = min(seg_dist(p, a, b) for a, b in segs["middle"]) if segs["middle"] else 1e9
            on_first += d_first <= FAR_UNITS
            if d_all > FAR_UNITS:
                far.append(f"{k} ({d_all:.1f} unități)")
        print(f"puncte pe primele linii: {on_first} din {len(pts)}; restul stau doar pe desenul final")
        if far:
            bad += 1
            print(f"PROBLEMĂ: puncte care nu stau pe nicio linie: {', '.join(far)}")
    elif not shape.image_files:
        print("forma e cu linii între puncte (fără trasee și fără imagini)")

    print("gata: " + ("fără probleme" if not bad else f"{bad} probleme"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
