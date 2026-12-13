"""Harta orașului: misiunea colectivă în care punctele se aprind.

Punctele scriu un cuvânt peste oraș (implicit „NIBIRU” peste centrul Bucureștiului). Toate pornesc stinse.
Un fan aprinde un singur punct: aplicația îi citește locația o dată, iar serverul aprinde punctul stins de
lângă el. Tot ce ține de puncte, interval și „o singură dată” îl face motorul; aici e doar tipul `city_light`.

Mod de probă (MISIUNI_CITY_DEMO, implicit pornit): cine nu e lângă un punct, sau nu dă locația, aprinde totuși
un punct stins ales la întâmplare. Fără el, nimeni din sală nu ar putea aprinde nimic.
Cu MISIUNI_CITY_DEMO=0 se cere locația și distanța de cel mult `radius_m`.

Locația unui om nu trebuie să se poată ghici din hartă. De aceea: un punct aprins de lângă el e anunțat fără
nume („cineva”), punctul din modul de probă e ales la întâmplare (nu „cel mai apropiat”), iar starea hărții
nu spune cine a aprins care punct.

Fiecare fan primește un singur punct (tabela `city_assignments`), la prima cerere, și poate aprinde doar pe acela.
Toate punctele le vede doar partenerul care deține misiunea (`missions.owner_id`) și echipa (cheia echipei);
fanii le văd pe toate abia după ce pornește unirea. Partenerul declanșează unirea de pe pagina lui; numărătoarea
nu mai pornește singură la prag decât cu MISIUNI_CITY_AUTO_REVEAL=1.

Timp real: fiecare aprindere e anunțată prin WebSocket (/ws/city) tuturor hărților deschise.
Simularea (pornită de echipă din /city/control) aprinde treptat puncte în numele unor fani inventați.
"""

import asyncio
import json
import math
import os
import random
import secrets
import sqlite3
import time

from fastapi import APIRouter, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from city_shape import load_shape
from db import DATA_DIR, connect
from engine import now_iso
from mission_types import Context, MissionError, mission_type

MISSION_ID = "aprinde-orasul"
DEMO_MODE = os.environ.get("MISIUNI_CITY_DEMO", "1") != "0"

# Cum arată misiunea. Se poate schimba din mediu; la pornire, punctele se refac dacă s-a schimbat ceva aici.
WORD = os.environ.get("MISIUNI_CITY_WORD", "NIBIRU").upper()
CENTER = tuple(float(x) for x in os.environ.get("MISIUNI_CITY_CENTER", "44.4355,26.1025").split(","))  # București
LAYOUT = {
    "word": WORD,
    "center": list(CENTER),
    "letters_per_line": 3,  # „NIB” / „IRU”: aproape pătrat, se vede bine și pe telefon, și pe ecranul mare
    "spacing_m": 400,  # distanța dintre două puncte vecine
    "radius_m": 150,  # cât de aproape de un punct trebuie să fii ca să-l aprinzi
}
REWARD_POINTS = 100
AUTO_REVEAL = os.environ.get("MISIUNI_CITY_AUTO_REVEAL", "0") == "1"  # numărătoarea pornește singură la prag

# Forma din `shapes/` (implicit „kang”: cangur, apoi bufniță). Cu MISIUNI_CITY_SHAPE=word harta scrie cuvântul.
SHAPE = load_shape(os.environ.get("MISIUNI_CITY_SHAPE", "kang"), CENTER)
if SHAPE is not None:
    if os.environ.get("MISIUNI_CITY_THRESHOLD"):  # pragul de la care pornește numărătoarea, în procente
        SHAPE.threshold_percent = max(1, min(100, int(os.environ["MISIUNI_CITY_THRESHOLD"])))
    LAYOUT = {"shape": SHAPE.name, "digest": SHAPE.digest, "center": list(CENTER), "radius_m": LAYOUT["radius_m"]}

# Litere din puncte, 5×7 („I” e mai îngust).
_FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
}

# Fanii inventați ai simulării.
_SIM_NAMES = [
    "Ana", "Mihai", "Ioana", "Andrei", "Maria", "Alex", "Elena", "Radu", "Bianca", "Vlad", "Daria", "Tudor",
    "Irina", "Matei", "Sara", "Luca", "Teo", "Ilinca", "David", "Carla", "Robert", "Mara", "Cristi", "Alina",
    "Paul", "Denisa", "Ștefan", "Iulia", "Rareș", "Anca", "Sergiu", "Larisa", "Bogdan", "Diana", "Edi", "Nico",
]
_SIM_AVATARS = ["🦊", "🐼", "🐸", "🦄", "🐙", "🐯", "👽", "🎧"]


# ---------- Punctele ----------


def word_points(layout: dict) -> list[tuple[float, float]]:
    """Coordonatele punctelor care scriu cuvântul, rând cu rând, centrate pe `center`."""
    letters = [ch for ch in layout["word"] if ch in _FONT]
    per_line = max(1, int(layout["letters_per_line"]))
    lines = [letters[i : i + per_line] for i in range(0, len(letters), per_line)]
    cells: list[tuple[int, int]] = []  # (coloană, rând), în unități de „un punct”
    for line_no, line in enumerate(lines):
        widths = [len(_FONT[ch][0]) for ch in line]
        line_width = sum(widths) + len(line) - 1
        col0 = -line_width / 2 + 0.5
        for ch, width in zip(line, widths):
            for r, row in enumerate(_FONT[ch]):
                cells.extend((col0 + c, line_no * 9 + r) for c, dot in enumerate(row) if dot == "#")
            col0 += width + 1
    if not cells:
        return []
    mid_row = (max(r for _, r in cells) + min(r for _, r in cells)) / 2
    lat0, lng0 = layout["center"]
    step = layout["spacing_m"]
    return [
        (
            lat0 - (r - mid_row) * step / 111_320,  # rândul 0 e sus, adică la nord
            lng0 + c * step / (111_320 * math.cos(math.radians(lat0))),
        )
        for c, r in cells
    ]


def _migrate(conn: sqlite3.Connection) -> None:
    """Ce s-a adăugat după prima versiune: numele locului și punctul primit de fiecare fan."""
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(city_points)")}
    if "name" not in cols:
        conn.execute("ALTER TABLE city_points ADD COLUMN name TEXT")  # locul din București, dacă are unul
    if "final_at" not in {row["name"] for row in conn.execute("PRAGMA table_info(city_state)")}:
        conn.execute("ALTER TABLE city_state ADD COLUMN final_at INTEGER")  # a doua declanșare: forma finală
    conn.execute(
        """CREATE TABLE IF NOT EXISTS city_assignments (
               mission_id TEXT NOT NULL REFERENCES missions(id),
               user_id    TEXT NOT NULL REFERENCES users(id),
               idx        INTEGER NOT NULL,
               PRIMARY KEY (mission_id, user_id)
           )"""
    )


def ensure_city_mission(conn: sqlite3.Connection) -> None:
    """Pune misiunea și punctele ei dacă lipsesc; reface punctele dacă s-a schimbat așezarea."""
    _migrate(conn)
    config = json.dumps(LAYOUT, sort_keys=True)
    row = conn.execute("SELECT config FROM missions WHERE id = ?", (MISSION_ID,)).fetchone()
    if SHAPE is not None:  # textul nu spune ce formă iese: asta e surpriza
        texts = (
            "Aprinde orașul",
            "Light up the city",
            "Mergi la un punct stins de pe hartă și aprinde-l. Când se aprind destule, punctele se unesc.",
            "Go to an unlit point on the map and light it up. When enough are lit, the points join up.",
        )
        points = SHAPE.points
    else:
        texts = (
            "Aprinde orașul",
            "Light up the city",
            f"Mergi la un punct stins de pe hartă și aprinde-l. Când se aprind toate, orașul scrie {WORD}.",
            f"Go to an unlit point on the map and light it up. When all are lit, the city spells {WORD}.",
        )
        points = word_points(LAYOUT)
    if row is None:
        conn.execute(
            """INSERT INTO missions (id, type, title_ro, title_en, desc_ro, desc_en, points, config)
               VALUES (?, 'city_light', ?, ?, ?, ?, ?, ?)""",
            (MISSION_ID, *texts, REWARD_POINTS, config),
        )
    elif row["config"] != config:
        conn.execute(
            "UPDATE missions SET title_ro = ?, title_en = ?, desc_ro = ?, desc_en = ?, config = ? WHERE id = ?",
            (*texts, config, MISSION_ID),
        )
        conn.execute("DELETE FROM city_points WHERE mission_id = ?", (MISSION_ID,))
        conn.execute("DELETE FROM city_state WHERE mission_id = ?", (MISSION_ID,))
        conn.execute("DELETE FROM city_assignments WHERE mission_id = ?", (MISSION_ID,))  # punctele s-au schimbat
    if conn.execute("SELECT COUNT(*) FROM city_points WHERE mission_id = ?", (MISSION_ID,)).fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO city_points (mission_id, idx, lat, lng) VALUES (?, ?, ?, ?)",
            [(MISSION_ID, i, lat, lng) for i, (lat, lng) in enumerate(points)],
        )
    # Numele locurilor nu intră în amprenta formei: se pun la fiecare pornire, fără să refacă punctele.
    names = SHAPE.names if SHAPE is not None else []
    conn.executemany(
        "UPDATE city_points SET name = ? WHERE mission_id = ? AND idx = ?",
        [(name, MISSION_ID, i) for i, name in enumerate(names)],
    )


def _counts(conn: sqlite3.Connection) -> tuple[int, int]:
    lit, total = conn.execute(
        "SELECT COUNT(lit_at), COUNT(*) FROM city_points WHERE mission_id = ?", (MISSION_ID,)
    ).fetchone()
    return lit, total


def _light(conn: sqlite3.Connection, idx: int, user_id: str | None, name: str, avatar: str, simulated: bool) -> bool:
    """Aprinde punctul dacă e încă stins. Întoarce False dacă l-a aprins altcineva între timp."""
    cur = conn.execute(
        """UPDATE city_points SET lit_at = ?, lit_by = ?, lit_name = ?, lit_avatar = ?, simulated = ?
           WHERE mission_id = ? AND idx = ? AND lit_at IS NULL""",
        (now_iso(), user_id, name, avatar, int(simulated), MISSION_ID, idx),
    )
    return cur.rowcount == 1


def assigned_point(conn: sqlite3.Connection, user_id: str) -> sqlite3.Row | None:
    """Punctul fanului; îl alege la prima cerere. Întoarce None pentru cine nu e fan sau dacă nu sunt puncte.

    Alegerea: un punct stins pe care nu-l are nimeni; dacă nu mai e, cel stins cu cei mai puțini oameni pe el.
    Dacă punctul fanului a fost aprins între timp de altcineva (simularea), primește altul.
    """
    user = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None or user["role"] != "fan":
        return None
    row = conn.execute(
        """SELECT p.* FROM city_assignments a JOIN city_points p ON p.mission_id = a.mission_id AND p.idx = a.idx
           WHERE a.mission_id = ? AND a.user_id = ?""",
        (MISSION_ID, user_id),
    ).fetchone()
    if row is not None and (row["lit_at"] is None or row["lit_by"] == user_id):
        return row
    unlit = conn.execute(
        """SELECT p.idx, (SELECT COUNT(*) FROM city_assignments a
                          WHERE a.mission_id = p.mission_id AND a.idx = p.idx) AS shared
           FROM city_points p WHERE p.mission_id = ? AND p.lit_at IS NULL""",
        (MISSION_ID,),
    ).fetchall()
    if not unlit:
        return row  # toate sunt aprinse: rămâne ce avea (sau nimic)
    least = min(r["shared"] for r in unlit)
    idx = random.choice([r["idx"] for r in unlit if r["shared"] == least])
    conn.execute(
        "INSERT INTO city_assignments (mission_id, user_id, idx) VALUES (?, ?, ?) "
        "ON CONFLICT (mission_id, user_id) DO UPDATE SET idx = excluded.idx",
        (MISSION_ID, user_id, idx),
    )
    return conn.execute("SELECT * FROM city_points WHERE mission_id = ? AND idx = ?", (MISSION_ID, idx)).fetchone()


def _distance_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


def _position(proof: dict) -> tuple[float, float] | None:
    """Locația din dovadă, dacă e una adevărată. Orice altceva înseamnă „fără locație”."""
    try:
        lat, lng = float(proof["lat"]), float(proof["lng"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lng) and -90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    return lat, lng


# ---------- Tipul de misiune ----------


def _extra(conn: sqlite3.Connection, mission: dict) -> dict:
    lit, total = _counts(conn)
    return {"lit": lit, "total": total}


def _after(mission: dict, user: dict, kept: dict) -> None:
    if kept["demo"]:  # punct ales la întâmplare: nu spune nimic despre unde e omul
        _announce_lit(kept["point"], user["name"], user["avatar"], simulated=False)
    else:  # aprins de lângă punct: numele lângă punct ar spune unde era omul
        _announce_lit(kept["point"], None, None, simulated=False)


@mission_type("city_light", proof="location", extra=_extra, after=_after)
def verify_city_light(mission: dict, proof: dict, ctx: Context) -> dict:
    """Aprinde punctul fanului (doar pe acela). Locația nu se păstrează: rămâne doar care punct și la ce distanță."""
    radius = json.loads(mission["config"] or "{}").get("radius_m", LAYOUT["radius_m"])
    point = assigned_point(ctx.conn, ctx.user["id"])
    if point is None or point["lit_at"] is not None:
        raise MissionError("all_lit")  # nu mai e niciun punct stins de aprins

    here = _position(proof)
    if here is None and not DEMO_MODE:
        raise MissionError("location_required", 400)
    distance, near = None, False
    if here:
        distance = _distance_m(here, (point["lat"], point["lng"]))
        near = distance <= radius
        if not near and not DEMO_MODE:
            raise MissionError("too_far", 400)

    if not _light(ctx.conn, point["idx"], ctx.user["id"], ctx.user["name"], ctx.user["avatar"], simulated=False):
        raise MissionError("all_lit")  # l-a aprins altcineva chiar acum
    return {
        "point": point["idx"],
        "distance_m": round(distance) if near else None,
        "demo": not near,  # aprins fără să fie lângă punct (modul de probă)
        "had_location": here is not None,
    }


# ---------- Timp real ----------


class Hub:
    """Hărțile deschise acum. `publish` poate fi chemat din orice fir."""

    def __init__(self) -> None:
        self.clients: set[WebSocket] = set()
        self.loop: asyncio.AbstractEventLoop | None = None

    def publish(self, event: dict) -> None:
        if self.loop is not None and self.clients:
            asyncio.run_coroutine_threadsafe(self._send(event), self.loop)

    async def _send(self, event: dict) -> None:
        for ws in list(self.clients):
            try:
                await ws.send_json(event)
            except Exception:
                self.clients.discard(ws)


hub = Hub()


def _announce_lit(idx: int, name: str | None, avatar: str | None, simulated: bool) -> None:
    with connect() as conn:
        lit, total = _counts(conn)
    hub.publish({"t": "lit", "i": idx, "by": name, "avatar": avatar, "sim": simulated, "lit": lit, "total": total})
    if AUTO_REVEAL and SHAPE is not None and lit >= SHAPE.threshold(total):
        start_reveal(force=False)


# ---------- Unirea punctelor (reveal) ----------
# Serverul ține doar clipa de pornire. Fiecare hartă își calculează singură unde e în desfășurător
# (numărătoare, cangur, pauză, bufniță, ochi), după ceasul serverului, deci toate ecranele merg la fel.
# Traseele pleacă spre hărți abia la pornire: înainte, forma nu se poate citi din ce trimite serverul.


def _now_ms() -> int:
    return int(time.time() * 1000)


def _reveal_payload(at_ms: int, final_at: int | None = None) -> dict:
    return {
        "at": at_ms,
        # Forme în doi pași: după primele linii, forma finală apare abia la a doua declanșare (`final_at`).
        "two_step": SHAPE.two_step,
        "final_at": final_at,
        "now": _now_ms(),
        "timeline": SHAPE.timeline,
        "lines": SHAPE.lines,
        "eyes": SHAPE.eyes,
        "decoys": SHAPE.decoy_idx,
        "late": SHAPE.late_idx,
        # Desenele ca imagini (forme cu `images`): colțurile pătratului și adresele, doar după pornire.
        "images": (
            {
                "corners": SHAPE.image_corners,
                # versiunea ține și de data fișierului, ca un desen refăcut să nu rămână cel vechi în cache
                **{k: f"/api/city/image/{k}?v={SHAPE.digest}-{int(f.stat().st_mtime)}" for k, f in SHAPE.image_files.items()
                   # în doi pași, forma finală nu se dă (nici ca adresă) până la a doua declanșare
                   if not (SHAPE.two_step and k == "owl" and final_at is None)},
            }
            if SHAPE.image_files
            else None
        ),
        # Desenele ca trasee (forme cu `traces`): harta le trasează. Restul bufniței pleacă abia la a doua declanșare.
        "traces": (
            {
                "corners": SHAPE.image_corners,
                "stroke": SHAPE.traces["stroke"],
                # grosimea fiecărui traseu, în aceeași ordine; formele vechi n-au `widths` și rămân pe `stroke`
                **({"widths": SHAPE.traces["widths"]} if "widths" in SHAPE.traces else {}),
                "middle": SHAPE.traces["middle"],
                **({"owl": SHAPE.traces["owl"], "dots": SHAPE.traces["dots"],
                    **{k: SHAPE.traces[k] for k in ("fills", "holes") if k in SHAPE.traces}}
                   if final_at is not None or not SHAPE.two_step else {}),
            }
            if SHAPE.traces
            else None
        ),
    }


def _reveal_state(conn: sqlite3.Connection) -> dict | None:
    if SHAPE is None:
        return None
    row = conn.execute("SELECT reveal_at, final_at FROM city_state WHERE mission_id = ?", (MISSION_ID,)).fetchone()
    return _reveal_payload(row["reveal_at"], row["final_at"]) if row and row["reveal_at"] is not None else None


def start_reveal(force: bool) -> dict | None:
    """Pornește numărătoarea. Fără `force`, doar dacă nu a pornit deja; cu `force` (echipa), o ia de la capăt."""
    if SHAPE is None:
        return None
    at = _now_ms() + 1500  # răgaz ca mesajul să ajungă la toate ecranele înainte de „10”
    keep = "" if force else " WHERE city_state.reveal_at IS NULL"
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO city_state (mission_id, reveal_at) VALUES (?, ?) "
            "ON CONFLICT (mission_id) DO UPDATE SET reveal_at = excluded.reveal_at, final_at = NULL" + keep,
            (MISSION_ID, at),
        )
        if cur.rowcount != 1:
            return None
    payload = _reveal_payload(at)
    hub.publish({"t": "reveal", "reveal": payload})
    return payload


def start_final() -> dict:
    """A doua declanșare: forma finală. Doar după ce a pornit unirea; nu apare înainte să se termine primele linii."""
    if SHAPE is None or not SHAPE.two_step:
        raise HTTPException(status_code=409, detail="one_step")
    with connect() as conn:
        row = conn.execute("SELECT reveal_at FROM city_state WHERE mission_id = ?", (MISSION_ID,)).fetchone()
        if row is None or row["reveal_at"] is None:
            raise HTTPException(status_code=409, detail="not_started")
        lines_done = row["reveal_at"] + int((SHAPE.timeline["countdown"] + SHAPE.timeline["kangaroo"]) * 1000)
        # răgaz ca mesajul să ajungă la toate ecranele, apoi numărătoarea dinaintea formei finale
        final_at = max(_now_ms() + 1500 + int(SHAPE.timeline["final_countdown"] * 1000), lines_done)
        conn.execute("UPDATE city_state SET final_at = ? WHERE mission_id = ?", (final_at, MISSION_ID))
    payload = _reveal_payload(row["reveal_at"], final_at)
    hub.publish({"t": "reveal", "reveal": payload})
    return payload


# ---------- Simularea ----------


class Simulation:
    def __init__(self) -> None:
        self.task: asyncio.Task | None = None

    @property
    def running(self) -> bool:
        return self.task is not None and not self.task.done()

    def stop(self) -> None:
        if self.task is not None:
            self.task.cancel()
            self.task = None

    def start(self, seconds: float, until_percent: int) -> int:
        """Pornește aprinderea treptată. Întoarce câte puncte va aprinde."""
        self.stop()
        with connect() as conn:
            lit, total = _counts(conn)
            rows = conn.execute(
                """SELECT p.idx, EXISTS (SELECT 1 FROM city_assignments a
                                         WHERE a.mission_id = p.mission_id AND a.idx = p.idx) AS taken
                   FROM city_points p WHERE p.mission_id = ? AND p.lit_at IS NULL""",
                (MISSION_ID,),
            ).fetchall()
        # întâi punctele pe care nu le are nimeni, ca fanii să-și poată aprinde punctul lor
        free = [r["idx"] for r in rows if not r["taken"]]
        taken = [r["idx"] for r in rows if r["taken"]]
        random.shuffle(free)
        random.shuffle(taken)
        unlit = free + taken
        todo = min(len(unlit), max(0, math.ceil(total * until_percent / 100) - lit))
        if todo:
            self.task = asyncio.create_task(self._run(unlit[:todo], seconds / todo))
        return todo

    async def _run(self, order: list[int], pause: float) -> None:
        try:
            for idx in order:
                await asyncio.sleep(pause * random.uniform(0.4, 1.6))
                name, avatar = random.choice(_SIM_NAMES), random.choice(_SIM_AVATARS)
                with connect() as conn:
                    lit_now = _light(conn, idx, None, name, avatar, simulated=True)
                if lit_now:  # altfel l-a aprins un om adevărat între timp
                    _announce_lit(idx, name, avatar, simulated=True)
        except asyncio.CancelledError:
            raise  # oprită de echipă sau înlocuită de o simulare nouă: cine a oprit-o anunță
        hub.publish({"t": "sim", "running": False})


sim = Simulation()


# ---------- Cheia echipei ----------


def admin_key() -> str:
    """Cheia pentru pornit simularea și stins harta. Din MISIUNI_ADMIN_KEY sau, altfel, una aleatoare ținută în data/."""
    env = os.environ.get("MISIUNI_ADMIN_KEY")
    if env:
        return env
    path = DATA_DIR / "admin_key.txt"
    if not path.exists():
        path.write_text(secrets.token_urlsafe(12), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def _require_admin(key: str | None) -> None:
    if not key or not secrets.compare_digest(key.encode(), admin_key().encode()):
        raise HTTPException(status_code=403, detail="bad_admin_key")


# ---------- API ----------

router = APIRouter()


class SimIn(BaseModel):
    seconds: float = Field(default=60, ge=3, le=900)
    until_percent: int = Field(default=90, ge=1, le=100)


def _is_team(key: str | None) -> bool:
    """Cheia echipei, dacă e cea bună. O cheie greșită nu dă nimic în plus (se tratează ca lipsa ei)."""
    return bool(key) and secrets.compare_digest(key.encode(), admin_key().encode())


def _owner_id(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT owner_id FROM missions WHERE id = ?", (MISSION_ID,)).fetchone()
    return row["owner_id"] if row else None


def _require_owner(conn: sqlite3.Connection, user_id: str) -> None:
    if not user_id or _owner_id(conn) != user_id:
        raise HTTPException(status_code=403, detail="not_owner")


@router.get("/api/city")
def city_state(user_id: str | None = None, x_admin_key: str | None = Header(default=None)):
    """Starea hărții.

    Fanul vede doar punctul lui, până pornește unirea. Toate punctele le văd partenerul care deține misiunea
    (cu `user_id`-ul lui) și echipa (cu cheia), plus toți, după ce a pornit unirea.
    """
    team = _is_team(x_admin_key)
    with connect() as conn:
        m = conn.execute("SELECT * FROM missions WHERE id = ?", (MISSION_ID,)).fetchone()
        rows = conn.execute(
            """SELECT p.*, (SELECT COUNT(*) FROM city_assignments a
                            WHERE a.mission_id = p.mission_id AND a.idx = p.idx) AS assigned
               FROM city_points p WHERE p.mission_id = ? ORDER BY p.idx""",
            (MISSION_ID,),
        ).fetchall()
        reveal = _reveal_state(conn)
        owner = m["owner_id"]
        is_owner = bool(user_id) and owner == user_id
        mine_row = assigned_point(conn, user_id) if user_id and not is_owner and not team else None
        viewer = "team" if team else "owner" if is_owner else "fan"
        user = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone() if user_id else None

    def entry(r: sqlite3.Row, full: bool) -> dict:
        item = {"i": r["idx"], "lat": r["lat"], "lng": r["lng"], "name": r["name"], "lit": r["lit_at"] is not None}
        if full:
            item["assigned"] = r["assigned"]  # câți fani au punctul: doar pentru proprietar și echipă
        return item

    see_all = team or is_owner
    if see_all:
        points = [entry(r, True) for r in rows]
    elif reveal is not None:
        points = [entry(r, False) for r in rows]
    else:
        points = [entry(mine_row, False)] if mine_row is not None else []
    return {
        "mission_id": MISSION_ID,
        "title": {"ro": m["title_ro"], "en": m["title_en"]},
        "reward": m["points"],
        "word": WORD if SHAPE is None else None,
        "shape": SHAPE is not None,
        "threshold": SHAPE.threshold(len(rows)) if SHAPE is not None else len(rows),
        "reveal": reveal,  # None până pornește numărătoarea
        "now": _now_ms(),
        "demo": DEMO_MODE,
        "radius_m": LAYOUT["radius_m"],
        "center": list(CENTER),
        "total": len(rows),
        "lit": sum(r["lit_at"] is not None for r in rows),
        "mine": next((r["idx"] for r in rows if user_id and r["lit_by"] == user_id), None),
        "my_point": entry(mine_row, False) if mine_row is not None else None,
        "view": viewer,
        "is_owner": is_owner,
        # partenerul fără misiune o poate prelua dacă nu are încă proprietar
        "can_claim": owner is None and user is not None and user["role"] == "partner",
        "owned": owner is not None,
        "sim_running": sim.running,
        "points": points,
    }


@router.get("/api/city/image/{which}")
def city_image(which: str, user_id: str | None = None, x_admin_key: str | None = Header(default=None)):
    """Desenul cangurului sau al bufniței. Desenele sunt surpriza: până pornește unirea, 404 pentru oricine,
    în afară de proprietarul misiunii și echipa (cheia în antetul X-Admin-Key)."""
    if SHAPE is None or which not in SHAPE.image_files:
        raise HTTPException(status_code=404, detail="no_image")
    with connect() as conn:
        state = _reveal_state(conn)
        started = state is not None and not (SHAPE.two_step and which == "owl" and state["final_at"] is None)
        allowed = started or _is_team(x_admin_key) or (bool(user_id) and _owner_id(conn) == user_id)
    if not allowed:
        raise HTTPException(status_code=404, detail="no_image")  # 404, nu 403: nici existența nu se trădează
    return FileResponse(SHAPE.image_files[which], media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})


class UserIn(BaseModel):
    user_id: str


@router.post("/api/city/claim")
def city_claim(body: UserIn):
    """Un partener preia misiunea de oraș, dacă nu are încă proprietar."""
    with connect() as conn:
        user = conn.execute("SELECT role FROM users WHERE id = ?", (body.user_id,)).fetchone()
        if user is None or user["role"] != "partner":
            raise HTTPException(status_code=403, detail="not_partner")
        cur = conn.execute(
            "UPDATE missions SET owner_id = ? WHERE id = ? AND (owner_id IS NULL OR owner_id = ?)",
            (body.user_id, MISSION_ID, body.user_id),
        )
        if cur.rowcount != 1:
            raise HTTPException(status_code=409, detail="already_owned")
    return {"ok": True}


@router.post("/api/city/owner/release")
def city_owner_release(x_admin_key: str | None = Header(default=None)):
    """Echipa ia misiunea de oraș de la cine a preluat-o (de exemplu, dacă a preluat-o contul greșit)."""
    _require_admin(x_admin_key)
    with connect() as conn:
        conn.execute("UPDATE missions SET owner_id = NULL WHERE id = ?", (MISSION_ID,))
    return {"ok": True}


@router.post("/api/city/owner/reveal")
def city_owner_reveal(body: UserIn):
    """Proprietarul declanșează forma, de la prag în sus. Apăsat din nou, o ia de la capăt."""
    if SHAPE is None:
        raise HTTPException(status_code=409, detail="no_shape")
    with connect() as conn:
        _require_owner(conn, body.user_id)
        lit, total = _counts(conn)
    if lit < SHAPE.threshold(total):
        raise HTTPException(status_code=409, detail="below_threshold")
    return {"ok": True, "at": start_reveal(force=True)["at"]}


@router.post("/api/city/owner/final")
def city_owner_final(body: UserIn):
    """Proprietarul declanșează forma finală, după ce au apărut primele linii."""
    with connect() as conn:
        _require_owner(conn, body.user_id)
    return {"ok": True, "final_at": start_final()["final_at"]}


@router.post("/api/city/owner/clear")
def city_owner_clear(body: UserIn):
    """Proprietarul șterge desenul; punctele rămân cum sunt."""
    with connect() as conn:
        _require_owner(conn, body.user_id)
        conn.execute("DELETE FROM city_state WHERE mission_id = ?", (MISSION_ID,))
    hub.publish({"t": "reset"})
    return {"ok": True}


@router.websocket("/ws/city")
async def city_socket(ws: WebSocket):
    await ws.accept()
    hub.clients.add(ws)
    try:
        while True:
            await ws.receive_text()  # hărțile doar ascultă; așteptăm aici până se închide legătura
    except WebSocketDisconnect:
        pass
    finally:
        hub.clients.discard(ws)


@router.post("/api/city/sim/start")
async def sim_start(body: SimIn, x_admin_key: str | None = Header(default=None)):
    _require_admin(x_admin_key)
    todo = sim.start(body.seconds, body.until_percent)
    hub.publish({"t": "sim", "running": sim.running})
    return {"running": sim.running, "will_light": todo}


@router.post("/api/city/sim/stop")
async def sim_stop(x_admin_key: str | None = Header(default=None)):
    _require_admin(x_admin_key)
    sim.stop()
    hub.publish({"t": "sim", "running": False})
    return {"running": False}


@router.post("/api/city/reset")
async def city_reset(x_admin_key: str | None = Header(default=None)):
    """Stinge toate punctele. Oamenii care au aprins unul pot aprinde din nou; punctele primite pe el se scad."""
    _require_admin(x_admin_key)
    sim.stop()
    with connect() as conn:
        conn.execute(
            """UPDATE users SET points = MAX(points - (
                   SELECT c.points FROM completions c WHERE c.mission_id = ? AND c.user_id = users.id), 0)
               WHERE id IN (SELECT user_id FROM completions WHERE mission_id = ?)""",
            (MISSION_ID, MISSION_ID),
        )
        conn.execute("DELETE FROM completions WHERE mission_id = ?", (MISSION_ID,))
        conn.execute(
            """UPDATE city_points SET lit_at = NULL, lit_by = NULL, lit_name = NULL, lit_avatar = NULL, simulated = 0
               WHERE mission_id = ?""",
            (MISSION_ID,),
        )
        conn.execute("DELETE FROM city_state WHERE mission_id = ?", (MISSION_ID,))
    hub.publish({"t": "reset"})
    return {"ok": True}


@router.post("/api/city/reveal")
async def city_reveal(x_admin_key: str | None = Header(default=None)):
    """Pornește unirea acum, fără să aștepte pragul (pentru repetiții). Apăsat din nou, o ia de la capăt."""
    _require_admin(x_admin_key)
    if SHAPE is None:
        raise HTTPException(status_code=409, detail="no_shape")
    return {"ok": True, "at": start_reveal(force=True)["at"]}


@router.post("/api/city/reveal/final")
async def city_reveal_final(x_admin_key: str | None = Header(default=None)):
    """A doua declanșare (echipa): forma finală."""
    _require_admin(x_admin_key)
    return {"ok": True, "final_at": start_final()["final_at"]}


@router.post("/api/city/reveal/clear")
async def city_reveal_clear(x_admin_key: str | None = Header(default=None)):
    """Șterge desenul și lasă punctele cum sunt."""
    _require_admin(x_admin_key)
    with connect() as conn:
        conn.execute("DELETE FROM city_state WHERE mission_id = ?", (MISSION_ID,))
    hub.publish({"t": "reset"})
    return {"ok": True}
