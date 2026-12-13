"""Serverul NIBIRU: Misiuni.

Pasul 1: sănătate, intrare simulată, profil, comutare fan/partener și limbă.
Pasul 2: motorul de misiuni (engine.py, mission_types.py), misiunea la stand cu QR, paginile standurilor.
Pasul 3: fața partenerului (partner.py, ai.py): propoziție -> ciornă -> „Publică” -> raport.
Pasul 4: harta orașului (city.py, city_pages.py): puncte care se aprind, simulare, timp real prin WebSocket.
Pasul 6: partea socială (social.py, groups.py): prieteni, clasament între prieteni, misiuni în grup cu bonus.
Pasul 7: cangurul și magazinul (avatar.py); cangurul 3D e o pagină (avatar_pages.py) cu three.js din static/.
Pornire: vezi run.ps1 (ascultă pe 0.0.0.0:8000, ca telefoanele din aceeași rețea să-l vadă).
"""

import asyncio
import json
import mimetypes
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from avatar import config_json, new_user_config, normalize_config
from avatar import router as avatar_router
from avatar_pages import avatar_scene_page
from db import connect, init_db, new_friend_code
from engine import complete_mission, find_mission_by_code, now_iso, public_mission
from ai import AI_MODE
from city import admin_key, ensure_city_mission, hub
from city import router as city_router
from city_pages import city_control_page, city_map_page
from clips import MEDIA_DIR, ensure_demo_track
from clips import recover as clips_recover
from clips import hub as clips_hub
from clips import router as clips_router
from festival import router as festival_router
from groups import router as groups_router
from mission_types import MissionError
from partner import router as partner_router
from posts import router as posts_router
from seed import seed_missions
from social import router as social_router
from stand_pages import stand_page, stands_index

Role = Literal["fan", "partner"]
Lang = Literal["ro", "en"]
FestivalAccount = Literal["nibiru", "beach_please"]


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with connect() as conn:
        seed_missions(conn)
        ensure_city_mission(conn)
        ensure_demo_track(conn)
    hub.loop = asyncio.get_running_loop()
    clips_hub.loop = hub.loop
    clips_recover()
    # Linkul echipei, cu cheia după „#” (partea aceea nu pleacă spre server și nu apare în jurnale).
    print(f"Pagina echipei pentru harta orasului: http://localhost:8000/city/control#{admin_key()}", flush=True)
    yield


app = FastAPI(title="NIBIRU: Misiuni", version="0.7.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(partner_router)
app.include_router(posts_router)
app.include_router(city_router)
app.include_router(social_router)
app.include_router(groups_router)
app.include_router(avatar_router)
app.include_router(clips_router)
app.include_router(festival_router)
# Pe Windows, tipul fișierelor .js vine din registru și poate fi „text/plain”; browserul refuză atunci modulele.
mimetypes.add_type("text/javascript", ".js")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")  # clipurile, servite local


class User(BaseModel):
    id: str
    name: str
    avatar: str
    avatar_config: dict
    avatar_image_url: str | None = None
    role: Role
    festival_account: FestivalAccount | None
    lang: Lang
    points: int
    partner_name: str | None = None
    friend_code: str | None = None


class LoginIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    avatar: str = Field(min_length=1, max_length=16)
    fur: str | None = Field(default=None, max_length=20)
    festival_account: FestivalAccount | None = None
    lang: Lang = "ro"


class UserPatch(BaseModel):
    role: Role | None = None
    lang: Lang | None = None
    avatar: str | None = Field(default=None, min_length=1, max_length=16)
    festival_account: FestivalAccount | None = None
    partner_name: str | None = Field(default=None, max_length=40)


def _get_user(conn, user_id: str) -> User:
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="user_not_found")
    data = {k: row[k] for k in User.model_fields if k in row.keys()}
    data["avatar_config"] = normalize_config(row["avatar_config"])
    return User(**data)


@app.get("/api/health")
def health():
    return {"ok": True, "version": app.version, "ai_mode": AI_MODE}


@app.post("/api/auth/login", response_model=User)
def login(body: LoginIn):
    """Intrare simulată: fiecare intrare face un cont nou. Id-ul e și „tokenul”."""
    user_id = uuid.uuid4().hex
    with connect() as conn:
        conn.execute(
            """INSERT INTO users
               (id, name, avatar, avatar_config, festival_account, lang, friend_code)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                body.name.strip(),
                body.avatar,
                config_json(new_user_config(body.fur)),
                body.festival_account,
                body.lang,
                new_friend_code(conn),
            ),
        )
        return _get_user(conn, user_id)


@app.get("/api/users/{user_id}", response_model=User)
def get_user(user_id: str):
    with connect() as conn:
        return _get_user(conn, user_id)


@app.patch("/api/users/{user_id}", response_model=User)
def patch_user(user_id: str, body: UserPatch):
    changes = body.model_dump(exclude_unset=True)
    with connect() as conn:
        _get_user(conn, user_id)
        if changes:
            cols = ", ".join(f"{k} = ?" for k in changes)
            conn.execute(f"UPDATE users SET {cols} WHERE id = ?", (*changes.values(), user_id))
        return _get_user(conn, user_id)


# ---------- Misiuni ----------


@app.exception_handler(MissionError)
async def mission_error_handler(_: Request, exc: MissionError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.code})


class CompleteIn(BaseModel):
    user_id: str
    proof: dict = Field(default_factory=dict)


class ScanIn(BaseModel):
    user_id: str
    code: str = Field(min_length=1, max_length=200)


def _share_user(mission) -> str | None:
    """Contul căruia îi aparține o misiune `share_clip`, din config-ul ei."""
    try:
        cfg = json.loads(mission["config"] or "{}")
    except (TypeError, ValueError):
        return None
    return cfg.get("user_id") if isinstance(cfg, dict) else None


@app.get("/api/missions")
def list_missions(user_id: str | None = None):
    """Misiunile publicate, cu starea lor pentru omul dat. Cele deschise și nefăcute vin primele."""
    now = now_iso()
    with connect() as conn:
        rows = conn.execute("SELECT * FROM missions WHERE status = 'published' ORDER BY created_at, rowid").fetchall()
        visible = []
        for m in rows:
            if m["type"] == "share_clip":  # misiunea de postare e a unui singur om și doar 7 zile
                if not user_id or _share_user(m) != user_id:
                    continue
                # expirată nu mai e disponibilă, dar dacă omul a postat deja, rămâne la „făcute”
                if m["ends_at"] and m["ends_at"] <= now:
                    done = conn.execute(
                        "SELECT 1 FROM completions WHERE mission_id = ? AND user_id = ?", (m["id"], user_id)
                    ).fetchone()
                    if done is None:
                        continue
            visible.append(m)
        missions = [public_mission(conn, m, user_id) for m in visible]
    order = {"open": 0, "upcoming": 1, "full": 2, "ended": 3}
    missions.sort(key=lambda m: (m["done"], order[m["state"]]))
    return missions


@app.get("/api/missions/{mission_id}")
def get_mission(mission_id: str, user_id: str | None = None):
    with connect() as conn:
        m = conn.execute("SELECT * FROM missions WHERE id = ? AND status = 'published'", (mission_id,)).fetchone()
        if m is None:
            raise MissionError("mission_not_found", 404)
        # Misiunea de postare nu se vede de altcineva; proprietarul o poate deschide și după expirare,
        # ca să vadă starea „s-a încheiat”, nu o eroare.
        if m["type"] == "share_clip" and (not user_id or _share_user(m) != user_id):
            raise MissionError("mission_not_found", 404)
        return public_mission(conn, m, user_id)


@app.post("/api/missions/{mission_id}/complete")
def complete(mission_id: str, body: CompleteIn):
    """Calea generală: orice tip de misiune, cu dovada lui."""
    return complete_mission(mission_id, body.user_id, body.proof)


@app.post("/api/scan")
def scan(body: ScanIn):
    """Fanul a scanat (sau a scris) un cod: găsim misiunea după cod și o facem."""
    with connect() as conn:
        mission_id = find_mission_by_code(conn, body.code)["id"]
    return complete_mission(mission_id, body.user_id, {"code": body.code})


# ---------- Paginile standurilor (de afișat pe un ecran sau de printat) ----------


@app.get("/stands", response_class=HTMLResponse)
def stands():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM missions WHERE code IS NOT NULL ORDER BY created_at, rowid").fetchall()
    return stands_index(rows)


@app.get("/stands/{mission_id}", response_class=HTMLResponse)
def stand(mission_id: str):
    with connect() as conn:
        m = conn.execute("SELECT * FROM missions WHERE id = ? AND code IS NOT NULL", (mission_id,)).fetchone()
    if m is None:
        raise HTTPException(status_code=404, detail="mission_not_found")
    return stand_page(m)


# ---------- Paginile hărții orașului ----------


@app.get("/city", response_class=HTMLResponse)
def city_big(lang: str = "ro"):
    """Harta pentru ecranul din sală."""
    return HTMLResponse(city_map_page("big", lang), headers={"Cache-Control": "no-store"})


@app.get("/city/map", response_class=HTMLResponse)
def city_map(mode: str = "embed", lang: str = "ro", user_id: str | None = None):
    """Harta pusă în aplicație; cu `user_id`, punctul omului e marcat."""
    return HTMLResponse(city_map_page(mode, lang, user_id), headers={"Cache-Control": "no-store"})


@app.get("/city/control", response_class=HTMLResponse)
def city_control():
    """Pagina echipei. Pagina în sine nu conține nimic secret: comenzile cer cheia, trimisă în antet."""
    return HTMLResponse(city_control_page(), headers={"Cache-Control": "no-store"})


# ---------- Cangurul 3D ----------


@app.get("/avatar/scene", response_class=HTMLResponse)
def avatar_scene(lang: str = "ro"):
    """Cangurul 3D, de pus în aplicație într-un WebView. Restul parametrilor îi citește pagina din adresă."""
    return avatar_scene_page(lang)
