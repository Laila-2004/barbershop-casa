"""
Connexion à la base de données.
Supporte SQLite (développement local) et PostgreSQL (production Railway).
La variable d'environnement DATABASE_URL détermine le mode :
  - Non définie ou sqlite:// → SQLite local
  - postgresql://...         → PostgreSQL (Railway / Render)
"""

import os
import sqlite3
from pathlib import Path

DATABASE_URL = os.getenv("DATABASE_URL", "")

# Chemin SQLite par défaut : relatif au dossier backend/output/
SQLITE_PATH = os.getenv(
    "SQLITE_PATH",
    str(Path(__file__).parent.parent / "output" / "barbershops_casablanca.db"),
)


def get_connection():
    """
    Retourne une connexion SQLite avec row_factory configuré.
    En production PostgreSQL, remplace cette fonction par une connexion psycopg2.
    """
    if DATABASE_URL.startswith("postgresql"):
        try:
            import psycopg2
            import psycopg2.extras
            conn = psycopg2.connect(DATABASE_URL)
            conn.cursor_factory = psycopg2.extras.RealDictCursor
            return conn
        except ImportError:
            raise RuntimeError(
                "psycopg2 non installé. Ajoutez psycopg2-binary à requirements.txt"
            )

    # SQLite par défaut
    if not Path(SQLITE_PATH).exists():
        raise FileNotFoundError(
            f"Base de données introuvable : {SQLITE_PATH}\n"
            "Exécutez d'abord : python scraper/main.py"
        )
    conn = sqlite3.connect(SQLITE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def row_to_dict(row) -> dict:
    """Convertit une Row SQLite ou un RealDictRow psycopg2 en dict Python."""
    if row is None:
        return {}
    if isinstance(row, sqlite3.Row):
        return dict(row)
    return dict(row)
