"""Pune în baza de date clipurile pregătite pentru misiunea de postare (`share_clip`).

Fiecare subdosar al folderului dat e un clip, cu exact un fișier video și un fișier `.txt`:

    clipuri/
      01-ultimul-autobuz/
        clip.mp4
        comentariu.txt
      02-copilaria/
        clip.mp4
        comentariu.txt

`comentariu.txt` are comentariul fanului, apoi, după o linie goală, stadiile prin care a trecut.
Markerul poate fi `stadii:` sau `stages:`; cuvintele recunoscute sunt, în ordinea din pipeline:

    received, judging, accepted, directing, queued, rendering, rendered, approved, rejected

Ultimul cuvânt recunoscut hotărăște starea comentariului și dacă clipul e aprobat:

    approved  -> comentariu aprobat, clip aprobat (apare și misiunea de postare)
    rendered  -> comentariu „rendered”, clipul așteaptă aprobarea artistului
    rejected  -> comentariu respins, clip neaprobat
    altul     -> comentariul are starea aceea, clipul rămâne neaprobat

Fără marker, primul paragraf e comentariul, iar stadiile se caută în tot textul. Fără niciun stadiu
recunoscut, clipul e pus ca „rendered” (așteaptă aprobarea). Comentariul poate avea mai multe paragrafe;
primul rămâne comentariul, restul sunt ignorate.

Folosire (din `server/`):

    .venv/Scripts/python.exe tools/seed_clips.py ..\\clipuri
    .venv/Scripts/python.exe tools/seed_clips.py ..\\clipuri --user "Fan demo"
    .venv/Scripts/python.exe tools/seed_clips.py ..\\clipuri --db data/proba.db

Id-urile sunt deterministe, din numele dosarului (`seed-<nume>`), deci rularea de două ori înlocuiește
seed-ul vechi în loc să-l dubleze. Clipurile se copiază în `server/data/media/clips/<id>.<ext>`, păstrând
extensia originală (.mp4, .mov, .m4v sau .webm). Fără `--db` scrie în baza de lucru
(`server/data/misiuni.db`); dă `--db` pentru o copie de probă.
"""

import argparse
import json
import os
import re
import shutil
import sys
import unicodedata
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

STAGES = ("received", "judging", "accepted", "directing", "queued", "rendering", "rendered", "approved", "rejected")
VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".webm"}
MARKER = re.compile(r"^\s*(stadii|stages)\s*:", re.IGNORECASE | re.MULTILINE)
WORD = re.compile(r"[a-zA-Z]+")


def slugify(name: str) -> str:
    """„01-Ultimul autobuz” -> „01-ultimul-autobuz”: id stabil, fără diacritice."""
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "clip"


def parse_comment(raw: str) -> tuple[str, str]:
    """Întoarce (comentariu, ultimul stadiu recunoscut). Tolerant la ordine și la lipsa markerului."""
    text = raw.replace("\r\n", "\n").replace("\r", "\n").strip()
    marker = MARKER.search(text)
    if marker:
        before, stages_text = text[:marker.start()], text[marker.start():]
    else:
        before = stages_text = text
    blocks = [b.strip() for b in re.split(r"\n\s*\n", before) if b.strip()]
    comment = " ".join(blocks[0].split()) if blocks else ""
    found = [word.lower() for word in WORD.findall(stages_text)]
    stages = [word for word in found if word in STAGES]
    return comment, (stages[-1] if stages else "rendered")


def find_one(folder: Path, suffixes: set[str], what: str) -> Path:
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in suffixes)
    if len(files) != 1:
        raise SystemExit(f"{folder.name}: trebuie exact un fișier {what}, găsite {len(files)}.")
    return files[0]


def find_user(conn, name: str) -> str:
    """Contul fanului, după nume; dacă nu există, îl face acum."""
    row = conn.execute("SELECT id FROM users WHERE name = ? ORDER BY created_at, rowid LIMIT 1", (name,)).fetchone()
    if row is not None:
        return row["id"]
    user_id = uuid.uuid4().hex
    conn.execute("INSERT INTO users (id, name, avatar, role) VALUES (?, ?, ?, 'fan')", (user_id, name, "🦘"))
    return user_id


def clear_seed(conn, comment_id: str) -> None:
    """Scoate seed-ul vechi cu același id, ca rularea să fie idempotentă (inclusiv grupurile, dacă există)."""
    mission_id = f"share-{comment_id}"
    group_ids = [row["id"] for row in conn.execute("SELECT id FROM mission_groups WHERE mission_id = ?", (mission_id,))]
    for group_id in group_ids:
        conn.execute("DELETE FROM mission_group_members WHERE group_id = ?", (group_id,))
        conn.execute("DELETE FROM mission_groups WHERE id = ?", (group_id,))
    conn.execute("DELETE FROM completions WHERE mission_id = ?", (mission_id,))
    conn.execute("DELETE FROM missions WHERE id = ?", (mission_id,))
    conn.execute("DELETE FROM clips WHERE comment_id = ?", (comment_id,))
    conn.execute("DELETE FROM jobs WHERE comment_id = ?", (comment_id,))
    conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pune clipurile pregătite în baza de date.")
    parser.add_argument("folder", type=Path, help="folderul cu subdosare de clipuri")
    parser.add_argument("--user", default="Fan demo", help="numele contului fanului (implicit: Fan demo)")
    parser.add_argument("--db", type=Path, help="altă bază de date decât cea de lucru")
    args = parser.parse_args(argv)

    if not args.folder.is_dir():
        raise SystemExit(f"Folderul nu există: {args.folder}")
    if args.db:
        os.environ["MISIUNI_DB"] = str(args.db.resolve())

    # Importurile se fac după ce MISIUNI_DB e pus: db.py își alege calea la import.
    from clips import CLIPS_DIR, DEMO_TRACK_ID, _ensure_share_mission, ensure_demo_track
    from db import connect, init_db
    from engine import now_iso

    folders = sorted(p for p in args.folder.iterdir() if p.is_dir())
    if not folders:
        raise SystemExit(f"Niciun subdosar în {args.folder}.")

    seeds = []
    seen: dict[str, Path] = {}
    for folder in folders:
        video = find_one(folder, VIDEO_SUFFIXES, "video (.mp4, .mov, .m4v, .webm)")
        text_file = find_one(folder, {".txt"}, "text (.txt)")
        comment, stage = parse_comment(text_file.read_text(encoding="utf-8-sig"))
        if not comment:
            raise SystemExit(f"{folder.name}: comentariul e gol.")
        comment_id = f"seed-{slugify(folder.name)}"
        if comment_id in seen:
            raise SystemExit(f"{folder.name} și {seen[comment_id].name} dau același id ({comment_id}).")
        seen[comment_id] = folder
        seeds.append((folder, video, comment, stage, comment_id))

    init_db()
    with connect() as conn:
        ensure_demo_track(conn)  # piesa, misiunea de poveste și coloana comments.user_id
        user_id = find_user(conn, args.user)
        round_no = conn.execute("SELECT round FROM tracks WHERE id = ?", (DEMO_TRACK_ID,)).fetchone()["round"]
        CLIPS_DIR.mkdir(parents=True, exist_ok=True)

        for folder, video, comment, stage, comment_id in seeds:
            clip_id = comment_id
            clear_seed(conn, comment_id)
            status = stage
            approved = 1 if stage == "approved" else 0
            if stage == "rendered":
                approved = None
            clip_path = f"{clip_id}{video.suffix.lower()}"  # nu redenumi .mov/.webm în .mp4: browserul nu le-ar reda
            conn.execute(
                """INSERT INTO comments (id, track_id, author, text, status, round, created_at, user_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (comment_id, DEMO_TRACK_ID, args.user, comment, status, round_no, now_iso(), user_id),
            )
            conn.execute(
                """INSERT INTO clips (id, comment_id, path, prompt_json, approved, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (clip_id, comment_id, clip_path,
                 json.dumps({"model": "seed", "folder": folder.name}, ensure_ascii=False), approved, now_iso()),
            )
            shutil.copyfile(video, CLIPS_DIR / clip_path)
            mission_id = _ensure_share_mission(conn, comment_id, clip_id) if stage == "approved" else None
            mission = f", misiune {mission_id}" if mission_id else ""
            print(f"{folder.name}: {status}, clip {clip_id}{mission}")

    print(f"Gata: {len(seeds)} clipuri pentru {args.user}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
