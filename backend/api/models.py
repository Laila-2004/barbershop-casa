"""
Schémas Pydantic pour la validation et la sérialisation des données.
"""

from typing import Optional
from pydantic import BaseModel, Field


class ShopOut(BaseModel):
    """Représentation complète d'un barbershop renvoyée par l'API."""

    id: Optional[str] = None
    name: str
    address: str = ""
    neighborhood: str = ""
    phone: str = ""
    email: str = ""
    website: str = ""
    facebook: str = ""
    rating: float = 0.0
    reviews_count: int = 0
    hours: str = ""
    services: str = ""
    price_range: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    source: str = ""
    url: str = ""
    scraped_at: str = ""

    class Config:
        from_attributes = True


class ShopListResponse(BaseModel):
    """Réponse paginée pour la liste des barbershops."""

    total: int
    page: int
    limit: int
    pages: int
    data: list[ShopOut]


class QuartierStat(BaseModel):
    """Statistique par quartier."""

    neighborhood: str
    count: int


class GlobalStats(BaseModel):
    """Statistiques globales de la base."""

    total: int
    with_phone: int
    with_email: int
    with_gps: int
    with_hours: int
    with_rating: int
    avg_rating: float
    sources: list[dict]
    top_neighborhoods: list[QuartierStat]


class ScrapingLog(BaseModel):
    """Entrée du journal de scraping."""

    id: int
    ran_at: str
    duration_seconds: float
    entries_count: int
    status: str
    details: str = ""
