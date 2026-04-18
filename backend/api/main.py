"""
API FastAPI — Barbershops Casablanca
Endpoints :
  GET  /                     → Infos de l'API
  GET  /barbershops          → Liste paginée avec filtres
  GET  /barbershops/{id}     → Fiche détaillée
  GET  /barbershops/map      → Données GPS pour la carte
  GET  /quartiers            → Liste des quartiers avec comptages
  GET  /stats                → Statistiques globales
  GET  /logs                 → Journal des scraping
  GET  /export/csv           → Export CSV complet
  POST /admin/rescrape       → Déclenche un scraping en arrière-plan
  GET  /admin/scraper-status → Statut du scraper
"""

import csv
import io
import os
import subprocess
import sys
import threading
import time
from contextlib import asynccontextmanager
from math import ceil
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .database import get_connection, row_to_dict
from .models import (
    GlobalStats,
    QuartierStat,
    ScrapingLog,
    ShopListResponse,
    ShopOut,
)

# ─────────────────────────────────────────────────────────────────────────────
#  État global du scraper (thread-safe simplifié)
# ─────────────────────────────────────────────────────────────────────────────
_scraper_state = {
    "running": False,
    "started_at": None,
    "last_status": "idle",
}
_scraper_lock = threading.Lock()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Barbershops Casablanca API",
    description=(
        "API de consultation de la base de données des barbershops à Casablanca. "
        "Données collectées depuis Yelo.ma, Telecontact.ma, MeilleurCoiffeur.com, "
        "City-info.ma et OpenStreetMap."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — autorise le frontend (localhost dev + domaine Vercel)
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:3000,https://*.vercel.app",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # En prod, remplacer par ALLOWED_ORIGINS
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────────────
def _build_query(
    q: Optional[str],
    neighborhood: Optional[str],
    has_phone: Optional[bool],
    has_email: Optional[bool],
    has_gps: Optional[bool],
    has_rating: Optional[bool],
    source: Optional[str],
    min_rating: Optional[float],
) -> tuple[str, list]:
    conditions = ["1=1"]
    params: list = []

    if q:
        conditions.append("(name LIKE ? OR address LIKE ? OR neighborhood LIKE ?)")
        params += [f"%{q}%", f"%{q}%", f"%{q}%"]
    if neighborhood:
        conditions.append("neighborhood = ?")
        params.append(neighborhood)
    if has_phone:
        conditions.append("phone != ''")
    if has_email:
        conditions.append("email != ''")
    if has_gps:
        conditions.append("latitude != 0")
    if has_rating:
        conditions.append("rating > 0")
    if source:
        conditions.append("source = ?")
        params.append(source)
    if min_rating is not None:
        conditions.append("rating >= ?")
        params.append(min_rating)

    where = " AND ".join(conditions)
    return where, params


# ─────────────────────────────────────────────────────────────────────────────
#  Routes
# ─────────────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Général"])
def root():
    return {
        "api": "Barbershops Casablanca",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": [
            "/barbershops",
            "/barbershops/{id}",
            "/barbershops/map",
            "/quartiers",
            "/stats",
            "/logs",
            "/export/csv",
        ],
    }


@app.get("/barbershops", response_model=ShopListResponse, tags=["Barbershops"])
def list_barbershops(
    q: Optional[str] = Query(None, description="Recherche texte (nom, adresse)"),
    neighborhood: Optional[str] = Query(None, description="Filtrer par quartier"),
    has_phone: Optional[bool] = Query(None, description="Uniquement avec téléphone"),
    has_email: Optional[bool] = Query(None, description="Uniquement avec email"),
    has_gps: Optional[bool] = Query(None, description="Uniquement avec coordonnées GPS"),
    has_rating: Optional[bool] = Query(None, description="Uniquement avec note"),
    source: Optional[str] = Query(None, description="Filtrer par source"),
    min_rating: Optional[float] = Query(None, ge=0, le=5, description="Note minimale"),
    sort_by: str = Query("rating", description="Tri : rating | reviews | name"),
    page: int = Query(1, ge=1, description="Page"),
    limit: int = Query(50, ge=1, le=200, description="Résultats par page"),
):
    where, params = _build_query(
        q, neighborhood, has_phone, has_email, has_gps, has_rating, source, min_rating
    )

    order = {
        "rating": "rating DESC, reviews_count DESC",
        "reviews": "reviews_count DESC, rating DESC",
        "name": "name ASC",
    }.get(sort_by, "rating DESC")

    offset = (page - 1) * limit

    try:
        conn = get_connection()
        total = conn.execute(
            f"SELECT COUNT(*) as c FROM barbershops WHERE {where}", params
        ).fetchone()
        total_count = row_to_dict(total).get("c", 0)

        rows = conn.execute(
            f"SELECT * FROM barbershops WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?",
            params + [limit, offset],
        ).fetchall()
        conn.close()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))

    return ShopListResponse(
        total=total_count,
        page=page,
        limit=limit,
        pages=ceil(total_count / limit) if total_count else 0,
        data=[ShopOut(**row_to_dict(r)) for r in rows],
    )


@app.get("/barbershops/map", tags=["Barbershops"])
def map_data(
    neighborhood: Optional[str] = Query(None),
    has_rating: Optional[bool] = Query(None),
):
    """Retourne uniquement les barbershops avec coordonnées GPS pour la carte."""
    where, params = _build_query(
        None, neighborhood, None, None, True, has_rating, None, None
    )
    try:
        conn = get_connection()
        rows = conn.execute(
            f"SELECT id, name, address, neighborhood, phone, rating, reviews_count, "
            f"latitude, longitude, hours, source "
            f"FROM barbershops WHERE {where} ORDER BY rating DESC",
            params,
        ).fetchall()
        conn.close()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    return [row_to_dict(r) for r in rows]


@app.get("/barbershops/{shop_id}", response_model=ShopOut, tags=["Barbershops"])
def get_barbershop(shop_id: str):
    try:
        conn = get_connection()
        row = conn.execute(
            "SELECT * FROM barbershops WHERE id = ?", (shop_id,)
        ).fetchone()
        conn.close()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    if not row:
        raise HTTPException(status_code=404, detail="Barbershop introuvable")
    return ShopOut(**row_to_dict(row))


@app.get("/quartiers", tags=["Statistiques"])
def list_quartiers():
    try:
        conn = get_connection()
        rows = conn.execute(
            "SELECT neighborhood, COUNT(*) as count FROM barbershops "
            "WHERE neighborhood != '' GROUP BY neighborhood ORDER BY count DESC"
        ).fetchall()
        conn.close()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    return [{"neighborhood": row_to_dict(r)["neighborhood"], "count": row_to_dict(r)["count"]} for r in rows]


@app.get("/stats", response_model=GlobalStats, tags=["Statistiques"])
def global_stats():
    try:
        conn = get_connection()
        total = row_to_dict(conn.execute("SELECT COUNT(*) as c FROM barbershops").fetchone()).get("c", 0)
        with_phone = row_to_dict(conn.execute("SELECT COUNT(*) as c FROM barbershops WHERE phone != ''").fetchone()).get("c", 0)
        with_email = row_to_dict(conn.execute("SELECT COUNT(*) as c FROM barbershops WHERE email != ''").fetchone()).get("c", 0)
        with_gps = row_to_dict(conn.execute("SELECT COUNT(*) as c FROM barbershops WHERE latitude != 0").fetchone()).get("c", 0)
        with_hours = row_to_dict(conn.execute("SELECT COUNT(*) as c FROM barbershops WHERE hours != ''").fetchone()).get("c", 0)
        with_rating = row_to_dict(conn.execute("SELECT COUNT(*) as c FROM barbershops WHERE rating > 0").fetchone()).get("c", 0)
        avg_row = row_to_dict(conn.execute("SELECT AVG(rating) as a FROM barbershops WHERE rating > 0").fetchone())
        avg_rating = round(avg_row.get("a") or 0.0, 2)

        sources = [
            row_to_dict(r)
            for r in conn.execute(
                "SELECT source, COUNT(*) as count FROM barbershops GROUP BY source ORDER BY count DESC"
            ).fetchall()
        ]
        neighborhoods = [
            QuartierStat(**row_to_dict(r))
            for r in conn.execute(
                "SELECT neighborhood, COUNT(*) as count FROM barbershops "
                "WHERE neighborhood != '' GROUP BY neighborhood ORDER BY count DESC LIMIT 15"
            ).fetchall()
        ]
        conn.close()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))

    return GlobalStats(
        total=total,
        with_phone=with_phone,
        with_email=with_email,
        with_gps=with_gps,
        with_hours=with_hours,
        with_rating=with_rating,
        avg_rating=avg_rating,
        sources=sources,
        top_neighborhoods=neighborhoods,
    )


@app.get("/logs", response_model=list[ScrapingLog], tags=["Administration"])
def scraping_logs(limit: int = Query(10, ge=1, le=50)):
    try:
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM scraping_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        conn.close()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    return [ScrapingLog(**row_to_dict(r)) for r in rows]


@app.get("/export/csv", tags=["Export"])
def export_csv(
    neighborhood: Optional[str] = Query(None),
    has_phone: Optional[bool] = Query(None),
):
    """Télécharge la base complète (ou filtrée) au format CSV."""
    where, params = _build_query(
        None, neighborhood, has_phone, None, None, None, None, None
    )
    try:
        conn = get_connection()
        rows = conn.execute(
            f"SELECT * FROM barbershops WHERE {where} ORDER BY rating DESC",
            params,
        ).fetchall()
        conn.close()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))

    if not rows:
        raise HTTPException(status_code=404, detail="Aucune donnée à exporter")

    output = io.StringIO()
    dicts = [row_to_dict(r) for r in rows]
    w = csv.DictWriter(output, fieldnames=dicts[0].keys())
    w.writeheader()
    w.writerows(dicts)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=barbershops_casablanca.csv"
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
#  Admin : scraping à la demande
# ─────────────────────────────────────────────────────────────────────────────
def _run_scraper_task():
    with _scraper_lock:
        _scraper_state["running"] = True
        _scraper_state["started_at"] = time.time()
        _scraper_state["last_status"] = "running"
    try:
        scraper_path = str(
            __import__("pathlib").Path(__file__).parent.parent / "scraper" / "main.py"
        )
        subprocess.run(
            [sys.executable, scraper_path, "--pages", "10", "--no-cityinfo"],
            timeout=1800,
        )
        _scraper_state["last_status"] = "success"
    except Exception as e:
        _scraper_state["last_status"] = f"error: {e}"
    finally:
        with _scraper_lock:
            _scraper_state["running"] = False


@app.post("/admin/rescrape", tags=["Administration"])
def trigger_rescrape(background_tasks: BackgroundTasks):
    """Démarre un nouveau scraping en arrière-plan (ne bloque pas l'API)."""
    if _scraper_state["running"]:
        return {"status": "already_running", "message": "Un scraping est déjà en cours"}
    background_tasks.add_task(_run_scraper_task)
    return {"status": "started", "message": "Scraping démarré en arrière-plan"}


@app.get("/admin/scraper-status", tags=["Administration"])
def scraper_status():
    elapsed = None
    if _scraper_state["running"] and _scraper_state["started_at"]:
        elapsed = round(time.time() - _scraper_state["started_at"])
    return {
        "running": _scraper_state["running"],
        "last_status": _scraper_state["last_status"],
        "elapsed_seconds": elapsed,
    }
