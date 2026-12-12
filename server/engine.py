"""Motorul de misiuni: aceleași reguli pentru orice tip.

Ordinea la o încercare: misiunea există și e publicată, e în interval, omul nu a făcut-o deja,
plafonul nu e atins, apoi tipul verifică dovada. Dacă trece, se scrie completarea și se dau punctele,
totul într-o singură tranzacție.
"""

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone

from db import DB_PATH, connect
from groups import settle_groups_for_mission
from mission_types import TYPES, Context, MissionError, custom_task, normalize_code

log = logging.getLogger("misiuni")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def mission_state(mission: sqlite3.Row | dict, done_count: int, now: str | None = None) -> str:
    """open | upcoming | ended | full, pentru afișare."""
    now = now or now_iso()
    if mission["starts_at"] and now < mission["starts_at"]:
        return "upcoming"
    if mission["ends_at"] and now > mission["ends_at"]:
        return "ended"
    if mission["cap"] is not None and done_count >= mission["cap"]:
        return "full"
    return "open"


def mission_category(mission: sqlite3.Row | dict) -> str:
    """Secțiunea din aplicație: povești din piesă, oraș, festival, partener sau restul."""
    if mission["type"] in ("story_comment", "share_clip"):
        return "story"
    if mission["type"] == "city_light":
        return "city"
    try:  # import întârziat: festival.py citește db.py, iar engine.py e importat de tot serverul
        from festival import festival_mission_ids

        if mission["id"] in festival_mission_ids():
            return "festival"
    except (OSError, ValueError, KeyError):
        pass  # fără festivals.json misiunea nu pică, doar nu e marcată ca de festival
    if mission["partner_name"] or mission["owner_id"]:
        return "partner"
    return "app"


def public_mission(conn: sqlite3.Connection, m: sqlite3.Row, user_id: str | None) -> dict:
    """Misiunea așa cum o vede fanul: fără codul din QR."""
    done_count = conn.execute("SELECT COUNT(*) FROM completions WHERE mission_id = ?", (m["id"],)).fetchone()[0]
    mine = None
    if user_id:
        mine = conn.execute(
            "SELECT points, created_at FROM completions WHERE mission_id = ? AND user_id = ?", (m["id"], user_id)
        ).fetchone()
    mtype = TYPES.get(m["type"])
    bonus_percent = m["group_bonus_percent"] or 0
    return {
        "id": m["id"],
        "type": m["type"],
        "category": mission_category(m),
        "proof": (mtype.proof_for(dict(m)) if mtype.proof_for else mtype.proof) if mtype else None,
        "task": custom_task(dict(m)) if m["type"] == "custom" else None,  # întrebarea/variantele, fără răspuns
        "extra": mtype.extra(conn, dict(m)) if mtype and mtype.extra else None,
        "title": {"ro": m["title_ro"], "en": m["title_en"]},
        "description": {"ro": m["desc_ro"], "en": m["desc_en"]},
        "partner_name": m["partner_name"],
        "points": m["points"],
        "group_bonus_percent": bonus_percent,
        "group_bonus_points": max(1, (m["points"] * bonus_percent + 50) // 100) if bonus_percent else 0,
        "cap": m["cap"],
        "completions": done_count,
        "remaining": None if m["cap"] is None else max(m["cap"] - done_count, 0),
        "starts_at": m["starts_at"],
        "ends_at": m["ends_at"],
        "state": mission_state(m, done_count),
        "done": mine is not None,
        "done_at": mine["created_at"] if mine else None,
    }


def find_mission_by_code(conn: sqlite3.Connection, raw_code: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM missions WHERE code = ?", (normalize_code(raw_code),)).fetchone()
    if row is None:
        raise MissionError("unknown_code", 404)
    return row


def complete_mission(mission_id: str, user_id: str, proof: dict) -> dict:
    """Încearcă să facă misiunea. Întoarce {mission, points_awarded, total_points, proof} sau ridică MissionError."""
    conn = sqlite3.connect(DB_PATH, isolation_level=None)  # tranzacția o ținem noi
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.execute("BEGIN IMMEDIATE")  # un singur scriitor: plafonul nu poate fi depășit de două cereri simultane
        m = conn.execute("SELECT * FROM missions WHERE id = ?", (mission_id,)).fetchone()
        if m is None or m["status"] != "published":
            raise MissionError("mission_not_found", 404)
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if user is None:
            raise MissionError("user_not_found", 404)
        mtype = TYPES.get(m["type"])
        if mtype is None:
            raise MissionError("type_not_available", 400)

        done_count = conn.execute("SELECT COUNT(*) FROM completions WHERE mission_id = ?", (m["id"],)).fetchone()[0]
        state = mission_state(m, done_count)
        if state == "upcoming":
            raise MissionError("not_started")
        if state == "ended":
            raise MissionError("ended")
        if conn.execute(
            "SELECT 1 FROM completions WHERE mission_id = ? AND user_id = ?", (m["id"], user_id)
        ).fetchone():
            raise MissionError("already_done")
        if state == "full":
            raise MissionError("cap_reached")

        kept_proof = mtype.verify(dict(m), proof, Context(conn, dict(user)))

        conn.execute(
            "INSERT INTO completions (id, mission_id, user_id, proof, points) VALUES (?, ?, ?, ?, ?)",
            (uuid.uuid4().hex, m["id"], user_id, json.dumps(kept_proof), m["points"]),
        )
        conn.execute("UPDATE users SET points = points + ? WHERE id = ?", (m["points"], user_id))
        result = {
            "mission": public_mission(conn, m, user_id),
            "points_awarded": m["points"],
            "total_points": 0,
            "proof": kept_proof,
            "group_bonus": [],
        }
        conn.execute("COMMIT")

        # Grupurile se închid după ce completarea e scrisă: bonusul nu poate fi luat înainte de misiune.
        # Dacă ceva merge prost aici, misiunea rămâne făcută; lista grupurilor repară închiderea la nevoie.
        group_bonus: list[dict] = []
        try:
            group_bonus = settle_groups_for_mission(m["id"], user_id)
        except Exception:
            log.exception("group settlement failed for mission %s", m["id"])
        result["group_bonus"] = group_bonus

        with connect() as fresh:
            result["total_points"] = fresh.execute(
                "SELECT points FROM users WHERE id = ?", (user_id,)
            ).fetchone()[0]

        if mtype.after:
            try:  # misiunea e deja făcută; o anunțare nereușită nu are voie s-o strice
                mtype.after(dict(m), dict(user), kept_proof)
            except Exception:
                log.exception("after-hook failed for mission %s", m["id"])
        return result
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
