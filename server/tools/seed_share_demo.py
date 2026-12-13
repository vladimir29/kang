"""Pune în bază 3 misiuni demo de postare a clipului (`share_clip`), fără clip real.

Misiunile sunt ale unui singur om (implicit V) și au doar comentariul în `config`, ca aplicația să arate
spațiul clipului gol, nu o eroare. Nu se scrie niciun fișier video și niciun rând în `clips`.

Id-urile sunt fixe (`share-demo-1..3`), iar scrierea e `INSERT ... ON CONFLICT(id) DO UPDATE`, deci rularea
de mai multe ori actualizează aceleași misiuni în loc să le dubleze. Intervalul se reîmprospătează la fiecare
rulare: începe acum și ține 7 zile.

Folosire (din `server/`):

    .venv/Scripts/python.exe tools/seed_share_demo.py
    .venv/Scripts/python.exe tools/seed_share_demo.py --db data/proba.db
    .venv/Scripts/python.exe tools/seed_share_demo.py --user-id <id>
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

# Consola Windows poate fi cp1252, iar titlurile au diacritice: fără asta, print-ul aruncă UnicodeEncodeError.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEMO_USER_ID = "a663e55d392f493d901c7a0e16d95719"  # V
COMMENT_AUTHOR = "V"
COMMENT_TEXTS = (
    "Piesa asta e prima care mi-a oprit gândurile după o zi lungă. "
    "Am ascultat-o cu căștile, pe bancă, și orașul părea mai mic.",
    "Am dat play din greșeală și am rămas până la ultima notă. "
    "«Circles» are ceva din serile în care nu vrei să ajungi acasă.",
    "Dacă ar fi să fac un clip despre orașul nostru, l-aș face pe piesa asta. "
    "E exact sentimentul de «mai stau puțin».",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pune în bază misiunile demo de postare a clipului.")
    parser.add_argument("--db", type=Path, default=HERE / "data" / "misiuni.db",
                        help="baza de date (implicit: data/misiuni.db din server/)")
    parser.add_argument("--user-id", default=DEMO_USER_ID, help="contul căruia îi apar misiunile (implicit: V)")
    args = parser.parse_args(argv)

    os.environ["MISIUNI_DB"] = str(args.db.resolve())

    # Importurile se fac după ce MISIUNI_DB e pus: db.py își alege calea la import.
    from clips import DEMO_TRACK_ID, SHARE_POINTS, SHARE_TEXTS
    from db import connect, init_db

    init_db()
    now = datetime.now(timezone.utc)
    starts_at = now.isoformat(timespec="seconds")
    ends_at = (now + timedelta(days=7)).isoformat(timespec="seconds")

    with connect() as conn:
        user = conn.execute("SELECT name FROM users WHERE id = ?", (args.user_id,)).fetchone()
        if user is None:
            print(f"Atenție: contul {args.user_id} nu există în bază; misiunile se pun oricum.")
        for n, comment_text in enumerate(COMMENT_TEXTS, start=1):
            mission_id = f"share-demo-{n}"
            config = {
                "demo": True,
                "user_id": args.user_id,
                "track_id": DEMO_TRACK_ID,
                "comment_text": comment_text,
                "comment_author": COMMENT_AUTHOR,
            }
            existed = conn.execute("SELECT 1 FROM missions WHERE id = ?", (mission_id,)).fetchone() is not None
            conn.execute(
                """INSERT INTO missions (id, type, title_ro, title_en, desc_ro, desc_en, points,
                                         group_bonus_percent, starts_at, ends_at, status, config)
                   VALUES (?, 'share_clip', ?, ?, ?, ?, ?, 0, ?, ?, 'published', ?)
                   ON CONFLICT(id) DO UPDATE SET type = excluded.type, title_ro = excluded.title_ro,
                                                 title_en = excluded.title_en, desc_ro = excluded.desc_ro,
                                                 desc_en = excluded.desc_en, points = excluded.points,
                                                 group_bonus_percent = excluded.group_bonus_percent,
                                                 starts_at = excluded.starts_at, ends_at = excluded.ends_at,
                                                 status = 'published', config = excluded.config""",
                (mission_id, f"{SHARE_TEXTS[0]} ({n})", f"{SHARE_TEXTS[1]} ({n})", SHARE_TEXTS[2], SHARE_TEXTS[3],
                 SHARE_POINTS, starts_at, ends_at, json.dumps(config, ensure_ascii=False)),
            )
            print(f"{mission_id}: {SHARE_TEXTS[0]} ({n}) — {'actualizată' if existed else 'adăugată'}")

    print(f"Gata: 3 misiuni demo pentru {user['name'] if user else args.user_id} ({args.user_id}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
