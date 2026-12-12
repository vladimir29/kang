"""Festivalul: unde e (geofence), harta lui schematică și ce misiuni sunt în ce zonă.

Aplicația ia tot odată de aici și apoi lucrează fără internet: detectează singură, pe telefon,
dacă omul e în festival. Locația nu ajunge niciodată la server pentru asta.

Configurarea stă în `festivals.json`. Festivalul de probă își ia centrul și raza din mediu,
ca echipa să-l poată muta pe locul hackathonului fără să umble în fișier:
  MISIUNI_FESTIVAL_CENTER=44.4268,26.1025   MISIUNI_FESTIVAL_RADIUS_M=600
Zonele cer misiuni după id; o misiune care nu există sau nu e publicată pur și simplu nu apare.
"""

import json
import os
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter

from db import connect

router = APIRouter()

CONFIG_PATH = Path(os.environ.get("MISIUNI_FESTIVALS_FILE", Path(__file__).parent / "festivals.json"))
DEMO_ID = "nibiru-demo"


def _env_center() -> dict | None:
    raw = os.environ.get("MISIUNI_FESTIVAL_CENTER", "").strip()
    if not raw:
        return None
    try:
        lat, lng = (float(p) for p in raw.split(","))
    except ValueError:
        return None
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    return {"lat": lat, "lng": lng}


def _env_radius() -> float | None:
    try:
        r = float(os.environ.get("MISIUNI_FESTIVAL_RADIUS_M", ""))
    except ValueError:
        return None
    return r if r > 0 else None


def load_festivals() -> list[dict]:
    festivals = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["festivals"]
    for f in festivals:
        if f["id"] == DEMO_ID:
            f["center"] = _env_center() or f["center"]
            f["radius_m"] = _env_radius() or f["radius_m"]
    return festivals


@lru_cache(maxsize=1)
def festival_mission_ids() -> frozenset[str]:
    """Toate id-urile de misiuni cerute de zonele festivalurilor; se citește o singură dată pe proces."""
    return frozenset(
        mission_id
        for festival in load_festivals()
        for zone in festival.get("zones", [])
        for mission_id in zone.get("mission_ids", [])
    )


@router.get("/api/festivals")
def list_festivals():
    """Tot ce-i trebuie aplicației ca să lucreze apoi fără internet: geofence, hartă, zone și misiunile din ele."""
    festivals = load_festivals()
    with connect() as conn:
        published = {r["id"] for r in conn.execute("SELECT id FROM missions WHERE status = 'published'")}
    for f in festivals:
        for z in f["zones"]:
            z["mission_ids"] = [m for m in z.get("mission_ids", []) if m in published]
    return {"festivals": festivals}
