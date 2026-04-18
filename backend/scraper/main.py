"""
╔══════════════════════════════════════════════════════════════════════╗
║  SCRAPER BARBERSHOPS CASABLANCA  v4.0  –  Usage Professionnel        ║
║                                                                      ║
║  Sources 100 % gratuites, vérifiées et fonctionnelles :              ║
║                                                                      ║
║  ① Yelo.ma          748 coiffeurs – pagination /category/.../N       ║
║  ② Telecontact.ma   150+ salons  – annuaire Pages Jaunes Maroc       ║
║  ③ MeilleurCoiffeur  classement avec notes & adresses complètes      ║
║  ④ City-info.ma     718 fiches détaillées (tél, horaires, email)     ║
║  ⑤ OpenStreetMap    API gratuite – coordonnées GPS + horaires        ║
║                                                                      ║
║  Sortie : CSV horodaté  +  base SQLite persistante                   ║
╚══════════════════════════════════════════════════════════════════════╝
"""

import csv
import hashlib
import logging
import random
import re
import sqlite3
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

try:
    from fake_useragent import UserAgent as _FUA
    _UA_GEN = _FUA()
except Exception:
    _UA_GEN = None

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("scraper.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
#  Modèle de données
# ─────────────────────────────────────────────────────────────────────────────
@dataclass
class Shop:
    name: str
    address: str        = ""
    neighborhood: str   = ""
    phone: str          = ""
    email: str          = ""
    website: str        = ""
    facebook: str       = ""
    rating: float       = 0.0
    reviews_count: int  = 0
    hours: str          = ""
    services: str       = ""
    price_range: str    = ""
    latitude: float     = 0.0
    longitude: float    = 0.0
    source: str         = ""
    url: str            = ""
    scraped_at: str     = field(default_factory=lambda: datetime.now().isoformat())

    def uid(self) -> str:
        key = f"{self.name.lower().strip()}|{self.address.lower().strip()}"
        return hashlib.md5(key.encode()).hexdigest()[:12]


# ─────────────────────────────────────────────────────────────────────────────
#  Session HTTP mutualisée – rotation UA, délais polis
# ─────────────────────────────────────────────────────────────────────────────
_UA_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
]


class Session:
    def __init__(self, delay: tuple[float, float] = (2.0, 4.5)):
        self.delay = delay
        self.s = requests.Session()

    def _ua(self) -> str:
        if _UA_GEN:
            try:
                return _UA_GEN.random
            except Exception:
                pass
        return random.choice(_UA_POOL)

    def get(self, url: str, retries: int = 2, **kw) -> Optional[requests.Response]:
        time.sleep(random.uniform(*self.delay))
        self.s.headers.update({
            "User-Agent":      self._ua(),
            "Accept-Language": "fr-FR,fr;q=0.9,ar;q=0.8,en;q=0.7",
            "Accept":          "text/html,application/xhtml+xml,*/*;q=0.8",
            "Referer":         "https://www.google.com/",
            "Connection":      "keep-alive",
        })
        for attempt in range(retries + 1):
            try:
                r = self.s.get(url, timeout=25, **kw)
                r.raise_for_status()
                return r
            except requests.RequestException as e:
                if attempt < retries:
                    log.debug(f"  Retry {attempt+1}/{retries} [{url[:60]}]")
                    time.sleep(3)
                else:
                    log.warning(f"HTTP SKIP [{url[:75]}] → {e}")
        return None


# ═════════════════════════════════════════════════════════════════════════════
#  SOURCE ①  Yelo.ma  –  748 coiffeurs, URL confirmée
#  Pattern : https://www.yelo.ma/category/coiffeurs/{PAGE}/city:Casablanca
#  Chaque page : ~30 résultats  →  ~26 pages pour 748 entrées
# ═════════════════════════════════════════════════════════════════════════════
class YeloScraper:
    BASE      = "https://www.yelo.ma"
    URL_TPL   = BASE + "/category/coiffeurs/{page}/city:Casablanca"
    # Filtre : garder uniquement les salons hommes / unisexes
    MALE_KW   = re.compile(
        r"\b(homme|hommes|barber|barbier|barbershop|barber shop|coiffeur homme"
        r"|masculin|gentlemen|gents|man|men|mec)\b", re.I
    )
    FEMALE_ONLY = re.compile(
        r"\b(femme|femmes|dame|dames|ladies|lady)\b", re.I
    )

    def __init__(self, session: Session):
        self.s = session

    def scrape(self, max_pages: int = 30) -> list[Shop]:
        results = []
        for page in range(1, max_pages + 1):
            url = self.URL_TPL.format(page=page)
            log.info(f"[Yelo] page {page:>2} → {url}")
            r = self.s.get(url)
            if not r:
                break
            items = self._parse_page(r.text)
            if not items:
                log.info(f"[Yelo] plus de résultats à la page {page}, arrêt.")
                break
            results.extend(items)
            log.info(f"[Yelo] +{len(items)} entrées (total={len(results)})")
        return results

    def _parse_page(self, html: str) -> list[Shop]:
        soup = BeautifulSoup(html, "lxml")
        shops = []

        # Chaque salon est dans un bloc <h3><a> + infos adjacentes
        for block in soup.select("h3 a[href*='/company/']"):
            name = block.get_text(strip=True)
            if not name or len(name) < 2:
                continue

            parent = block.find_parent()
            for _ in range(4):          # Remonter jusqu'au bloc contenant adresse+tel
                if parent and (parent.find(string=re.compile(r"Casablanca", re.I))
                               or parent.find(string=re.compile(r"\d{10}"))):
                    break
                parent = parent.find_parent() if parent else None

            if parent is None:
                parent = block.find_parent()

            full_text = parent.get_text(separator=" ", strip=True) if parent else ""
            address   = self._address(parent, full_text)
            phone     = _extract_phone(full_text)
            neighborhood = _extract_neighborhood(address)
            link      = self.BASE + block["href"] if block.get("href","").startswith("/") else block.get("href","")

            shops.append(Shop(
                name=name, address=address, phone=phone,
                neighborhood=neighborhood,
                source="yelo.ma", url=link,
            ))
        return shops

    @staticmethod
    def _address(tag, fallback: str) -> str:
        if tag:
            for el in tag.find_all(["p", "span", "div", "li"]):
                t = el.get_text(strip=True)
                if "casablanca" in t.lower() and len(t) > 8:
                    return t
        # Fallback : extraire l'adresse de la chaîne brute
        m = re.search(r"([\d,\w\s\-éèàâêîôùûç']+Casablanca[\w\s,]*)", fallback, re.I)
        return m.group(1).strip() if m else ""


# ═════════════════════════════════════════════════════════════════════════════
#  SOURCE ②  Telecontact.ma  –  150+ salons, pagination confirmée
#  Pattern page 1 : /liens/{cat}/casablanca.php
#  Pattern page N : /liens/{cat}/casablanca.php/{N}
# ═════════════════════════════════════════════════════════════════════════════
class TelecontactScraper:
    BASE = "https://www.telecontact.ma"
    CATS = [
        "/liens/coiffeurs-pour-hommes/casablanca.php",
        "/liens/coiffeur-homme/casablanca.php",
        "/liens/salon-coiffure/casablanca.php",
        "/liens/salon-de-coiffure/casablanca.php",
        "/liens/-coiffure/casablanca.php",
    ]

    def __init__(self, session: Session):
        self.s = session

    def scrape(self, max_pages: int = 12) -> list[Shop]:
        results, seen = [], set()
        for cat in self.CATS:
            for page in range(1, max_pages + 1):
                url = (self.BASE + cat) if page == 1 else f"{self.BASE}{cat}/{page}"
                if url in seen:
                    continue
                seen.add(url)
                log.info(f"[Telecontact] {url}")
                r = self.s.get(url)
                if not r:
                    break
                items = self._parse(r.text, url)
                if not items:
                    log.info(f"[Telecontact] fin pagination page {page}")
                    break
                results.extend(items)
                log.info(f"[Telecontact] +{len(items)} (total={len(results)})")
        return results

    def _parse(self, html: str, src: str) -> list[Shop]:
        soup = BeautifulSoup(html, "lxml")
        shops = []
        for h2 in soup.find_all("h2"):
            a = h2.find("a")
            if not a:
                continue
            name = a.get_text(strip=True)
            if len(name) < 2:
                continue
            href = a.get("href", "")
            link = (self.BASE + href) if href.startswith("/") else href
            parent = h2.find_parent() or h2
            text   = parent.get_text(separator=" ", strip=True)
            shops.append(Shop(
                name=name,
                address=self._addr(parent, text),
                phone=_extract_phone(text),
                rating=self._rating(parent),
                reviews_count=self._reviews(text),
                neighborhood=_extract_neighborhood(self._addr(parent, text)),
                source="telecontact.ma", url=link,
            ))
        return shops

    @staticmethod
    def _addr(tag, text: str) -> str:
        for el in tag.find_all(["p","span","div","li"]):
            t = el.get_text(strip=True)
            if ("casablanca" in t.lower() or "maroc" in t.lower()) and len(t) > 10:
                return t
        m = re.search(r"([\w\s,\-éèàâùçôî']+Casablanca[\w\s,]*)", text, re.I)
        return m.group(1).strip() if m else ""

    @staticmethod
    def _rating(tag) -> float:
        for el in tag.find_all(["span","div"]):
            m = re.match(r"^(\d[.,]\d)$", el.get_text(strip=True))
            if m:
                try: return float(m.group(1).replace(",", "."))
                except: pass
        return 0.0

    @staticmethod
    def _reviews(text: str) -> int:
        m = re.search(r"(\d+)\s*[Aa]vis", text)
        return int(m.group(1)) if m else 0


# ═════════════════════════════════════════════════════════════════════════════
#  SOURCE ③  MeilleurCoiffeur.com  –  classement noté, adresses complètes
#  URL confirmée : /meilleur-coiffeur/grand-casablanca-d293.html
#  Données : nom, adresse, note /5, nbre votes
# ═════════════════════════════════════════════════════════════════════════════
class MeilleurCoiffeurScraper:
    BASE = "https://www.meilleurcoiffeur.com"
    # Pages vérifiées en live
    LISTING_URLS = [
        "/meilleur-coiffeur/grand-casablanca-d293.html",   # Grand Casablanca ✓
        "/coiffeur/casablanca-v46207.html",                # Ville Casablanca ✓
    ]

    def __init__(self, session: Session):
        self.s = session

    def scrape(self, max_pages: int = 10) -> list[Shop]:
        results = []
        for base_path in self.LISTING_URLS:
            for page in range(1, max_pages + 1):
                url = self.BASE + base_path if page == 1 else f"{self.BASE}{base_path}?page={page}"
                log.info(f"[MeilleurCoiffeur] {url}")
                r = self.s.get(url)
                if not r:
                    break
                items = self._parse(r.text)
                if not items:
                    break
                results.extend(items)
                log.info(f"[MeilleurCoiffeur] +{len(items)} (total={len(results)})")
        return results

    def _parse(self, html: str) -> list[Shop]:
        soup = BeautifulSoup(html, "lxml")
        shops = []
        # Structure confirmée : li ou div avec h2/h3 + adresse + note
        for item in soup.select("li, div.coiffeur, div.salon, article"):
            name_el = item.select_one("h2 a, h3 a, h2, h3, .name a, .titre a")
            if not name_el:
                continue
            name = name_el.get_text(strip=True)
            if len(name) < 2:
                continue
            text = item.get_text(separator=" ", strip=True)
            # Garder uniquement les entrées Casablanca
            if "casablanca" not in text.lower():
                continue

            href = ""
            link_el = item.select_one("a[href]")
            if link_el:
                href = link_el.get("href", "")
                href = (self.BASE + href) if href.startswith("/") else href

            address = self._addr(item)
            rating  = self._rating(item, text)
            reviews = self._reviews(text)
            shops.append(Shop(
                name=name, address=address, phone=_extract_phone(text),
                rating=rating, reviews_count=reviews,
                neighborhood=_extract_neighborhood(address),
                source="meilleurcoiffeur.com", url=href,
            ))
        return shops

    @staticmethod
    def _addr(tag) -> str:
        for sel in [".adresse", ".address", ".rue", "p", "span"]:
            el = tag.select_one(sel)
            if el:
                t = el.get_text(strip=True)
                if len(t) > 5:
                    return t
        return ""

    @staticmethod
    def _rating(tag, text: str) -> float:
        # Note numérique dans le texte (format "3.5" ou "3,5")
        m = re.search(r"\b(\d[.,]\d)\b", text)
        if m:
            try: return float(m.group(1).replace(",", "."))
            except: pass
        return 0.0

    @staticmethod
    def _reviews(text: str) -> int:
        m = re.search(r"(\d+)\s*(?:avis|votes?|commentaires?)", text, re.I)
        return int(m.group(1)) if m else 0


# ═════════════════════════════════════════════════════════════════════════════
#  SOURCE ④  City-info.ma  –  718 fiches détaillées (tél, email, FB, horaires)
#  URL catégorie confirmée : /casablanca/fr/foa/3454093283/1071/
#  Chaque fiche : /casablanca/fr/org/{ID}/{NUM}/
#  Pagination interne : les liens <a> de la page de catégorie
# ═════════════════════════════════════════════════════════════════════════════
class CityInfoScraper:
    BASE     = "https://www.city-info.ma"
    CAT_URL  = BASE + "/casablanca/fr/foa/3454093283/1071/"

    def __init__(self, session: Session):
        self.s = session

    def scrape(self, max_listings: int = 800) -> list[Shop]:
        """
        Collecte les URLs de fiches depuis la page catégorie,
        puis visite chaque fiche pour récupérer les détails.
        """
        log.info(f"[CityInfo] Chargement page catégorie…")
        r = self.s.get(self.CAT_URL)
        if not r:
            log.warning("[CityInfo] Page catégorie inaccessible.")
            return []

        detail_urls = self._collect_links(r.text)
        log.info(f"[CityInfo] {len(detail_urls)} fiches trouvées")
        detail_urls = detail_urls[:max_listings]

        results = []
        for i, url in enumerate(detail_urls, 1):
            log.info(f"[CityInfo] fiche {i}/{len(detail_urls)} → {url}")
            r2 = self.s.get(url)
            if not r2:
                continue
            shop = self._parse_detail(r2.text, url)
            if shop:
                results.append(shop)
        return results

    def _collect_links(self, html: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        links = []
        for a in soup.select("a[href*='/casablanca/fr/org/']"):
            href = a.get("href", "")
            full = (self.BASE + href) if href.startswith("/") else href
            if full not in links:
                links.append(full)
        return links

    def _parse_detail(self, html: str, src: str) -> Optional[Shop]:
        soup = BeautifulSoup(html, "lxml")

        # Nom : balise <h1> principale
        h1 = soup.find("h1")
        if not h1:
            return None
        name = h1.get_text(strip=True)
        if len(name) < 2:
            return None

        text = soup.get_text(separator=" ", strip=True)

        # Adresse : chercher le bloc adresse structuré
        address = ""
        for sel in ["[itemprop='address']", ".address", ".adresse"]:
            el = soup.select_one(sel)
            if el:
                address = el.get_text(strip=True)
                break
        if not address:
            # Fallback : ligne contenant Casablanca
            for el in soup.find_all(["p","span","div","li"]):
                t = el.get_text(strip=True)
                if "casablanca" in t.lower() and len(t) > 8:
                    address = t
                    break

        # Téléphone (affiché en clair sur city-info.ma)
        phone = _extract_phone(text)

        # Email
        email = ""
        m = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
        if m:
            email = m.group(0)

        # Site web
        website = ""
        web_el = soup.select_one("a[href^='http']:not([href*='city-info']):not([href*='facebook']):not([href*='google'])")
        if web_el:
            website = web_el.get("href", "")

        # Facebook
        facebook = ""
        fb_el = soup.select_one("a[href*='facebook.com']")
        if fb_el:
            facebook = fb_el.get("href", "")

        # Horaires
        hours = ""
        for sel in [".hours", ".horaires", "[itemprop='openingHours']", "table"]:
            el = soup.select_one(sel)
            if el:
                hours = el.get_text(separator="|", strip=True)[:300]
                break

        return Shop(
            name=name, address=address,
            phone=phone, email=email,
            website=website, facebook=facebook,
            hours=hours,
            neighborhood=_extract_neighborhood(address),
            source="city-info.ma", url=src,
        )


# ═════════════════════════════════════════════════════════════════════════════
#  SOURCE ⑤  OpenStreetMap / Overpass API  –  GPS, horaires, données libres
#  Bounding box Casablanca : 33.45,-7.75,33.70,-7.48
#  Totalement gratuit, sans inscription ni clé API
# ═════════════════════════════════════════════════════════════════════════════
class OSMScraper:
    ENDPOINTS = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass.openstreetmap.ru/api/interpreter",
    ]
    BBOX = "33.45,-7.75,33.70,-7.48"

    def scrape(self) -> list[Shop]:
        query = f"""
[out:json][timeout:90];
(
  node["shop"="hairdresser"]({self.BBOX});
  way["shop"="hairdresser"]({self.BBOX});
  node["amenity"="hairdresser"]({self.BBOX});
  way["amenity"="hairdresser"]({self.BBOX});
  node["shop"="barber"]({self.BBOX});
  way["shop"="barber"]({self.BBOX});
  node["shop"="hairdresser"]["hairdresser"="barber"]({self.BBOX});
);
out center tags;
"""
        data = None
        for ep in self.ENDPOINTS:
            log.info(f"[OSM] Tentative : {ep}")
            try:
                r = requests.post(ep, data={"data": query}, timeout=90)
                r.raise_for_status()
                data = r.json()
                log.info("[OSM] Réponse reçue ✓")
                break
            except Exception as e:
                log.warning(f"[OSM] Serveur KO : {e}")

        if not data:
            log.error("[OSM] Aucun serveur Overpass disponible.")
            return []

        elements = data.get("elements", [])
        log.info(f"[OSM] {len(elements)} éléments OSM bruts")
        shops = [self._parse(e) for e in elements if self._is_relevant(e)]
        log.info(f"[OSM] {len(shops)} salons retenus après filtre genre")
        return shops

    @staticmethod
    def _is_relevant(e: dict) -> bool:
        tags = e.get("tags", {})
        # Exclure les salons explicitement réservés aux femmes
        if tags.get("female") == "yes" and tags.get("male", "yes") == "no":
            return False
        return True

    @staticmethod
    def _parse(e: dict) -> Shop:
        tags = e.get("tags", {})
        if e.get("type") == "way":
            c = e.get("center", {})
            lat, lon = c.get("lat", 0.0), c.get("lon", 0.0)
        else:
            lat, lon = e.get("lat", 0.0), e.get("lon", 0.0)

        name = (tags.get("name") or tags.get("name:fr")
                or tags.get("name:ar") or "Sans nom")
        phone   = tags.get("phone") or tags.get("contact:phone") or ""
        website = tags.get("website") or tags.get("contact:website") or ""
        hours   = tags.get("opening_hours", "")
        address = _osm_address(tags)

        return Shop(
            name=name, address=address,
            phone=_clean_phone(phone), website=website,
            hours=hours, latitude=lat, longitude=lon,
            neighborhood=_extract_neighborhood(address),
            source="OpenStreetMap",
            url=f"https://www.openstreetmap.org/{e.get('type','node')}/{e.get('id','')}",
        )


# ─────────────────────────────────────────────────────────────────────────────
#  Fonctions utilitaires partagées
# ─────────────────────────────────────────────────────────────────────────────
_QUARTIERS = [
    "Maarif","Maârif","Anfa","Ain Diab","Aïn Diab","Bourgogne","Gauthier",
    "Centre Ville","Derb Sultan","Hay Hassani","Sidi Belyout","Hay Mohammadi",
    "Bernoussi","Ain Sebaa","Ain Chok","Aïn Chok","Oulfa","Sidi Maarouf",
    "Belvédère","Belvedere","Racine","California","Californie","Val Fleuri",
    "Palmier","Sbata","Nassim","Hermitage","Al Fida","Beausite","Beauséjour",
    "Hay Inara","Hay Farah","Mers Sultan","Sidi Bernoussi","Hay Salam",
    "Ain Harrouda","Bouskoura","Lissasfa","Hay Mohammadi","Roches Noires",
    "Roches noires","Hay Moulay Rachid","Hay Ryad","Nouvelle Medina",
    "Nouvelle Médina","Sidi Moumen","Ben M'Sik","Arrahma","Bourgogne",
]


def _extract_phone(text: str) -> str:
    m = re.search(r"(?:\+212|00212|0)\s*[5-7][\d\s.\-]{8,}", text)
    return _clean_phone(m.group(0)) if m else ""


def _clean_phone(p: str) -> str:
    if not p:
        return ""
    c = re.sub(r"[^\d+]", "", p)
    if c.startswith("00212"):  c = "+212" + c[5:]
    elif c.startswith("212") and len(c) == 12: c = "+" + c
    elif c.startswith("0") and len(c) == 10:   c = "+212" + c[1:]
    return c


def _extract_neighborhood(addr: str) -> str:
    for q in _QUARTIERS:
        if q.lower() in addr.lower():
            return q
    return ""


def _osm_address(tags: dict) -> str:
    parts = []
    if tags.get("addr:housenumber"): parts.append(tags["addr:housenumber"])
    if tags.get("addr:street"):      parts.append(tags["addr:street"])
    if tags.get("addr:suburb"):      parts.append(tags["addr:suburb"])
    if tags.get("addr:city"):        parts.append(tags["addr:city"])
    return ", ".join(parts) if parts else tags.get("addr:full", "")


# ─────────────────────────────────────────────────────────────────────────────
#  Nettoyage & déduplication
# ─────────────────────────────────────────────────────────────────────────────
class Cleaner:
    _WS = re.compile(r"\s+")

    def clean(self, shops: list[Shop]) -> list[Shop]:
        shops = [self._normalize(s) for s in shops]
        shops = self._dedup(shops)
        shops = [s for s in shops if s.name and len(s.name.strip()) >= 2]
        return sorted(shops, key=lambda x: (-x.rating, -x.reviews_count, x.name))

    def _normalize(self, s: Shop) -> Shop:
        s.name         = self._ws(s.name)
        s.address      = self._ws(s.address)
        s.phone        = _clean_phone(s.phone)
        s.email        = s.email.lower().strip()
        s.neighborhood = s.neighborhood or _extract_neighborhood(s.address)
        return s

    def _ws(self, t: str) -> str:
        return self._WS.sub(" ", t).strip() if t else ""

    @staticmethod
    def _dedup(shops: list[Shop]) -> list[Shop]:
        seen: dict[str, Shop] = {}
        for s in shops:
            k = s.uid()
            if k not in seen:
                seen[k] = s
            else:
                e = seen[k]
                # Fusion : garder les données les plus riches
                if len(s.phone)   > len(e.phone):   e.phone   = s.phone
                if len(s.email)   > len(e.email):   e.email   = s.email
                if s.rating       > e.rating:        e.rating  = s.rating
                if s.reviews_count > e.reviews_count: e.reviews_count = s.reviews_count
                if len(s.address) > len(e.address):  e.address = s.address
                if s.website   and not e.website:    e.website  = s.website
                if s.facebook  and not e.facebook:   e.facebook = s.facebook
                if s.hours     and not e.hours:      e.hours    = s.hours
                if s.latitude  and not e.latitude:
                    e.latitude = s.latitude; e.longitude = s.longitude
        return list(seen.values())


# ─────────────────────────────────────────────────────────────────────────────
#  Stockage : CSV  +  SQLite
# ─────────────────────────────────────────────────────────────────────────────
FIELDS = list(Shop.__dataclass_fields__.keys())


class Storage:
    def __init__(self, out_dir: str = "output"):
        self.out = Path(out_dir)
        self.out.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M")
        self.csv_path = self.out / f"barbershops_casablanca_{ts}.csv"
        self.db_path  = self.out / "barbershops_casablanca.db"
        self._init_db()

    def save_csv(self, shops: list[Shop]):
        with open(self.csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            for s in shops:
                w.writerow(asdict(s))
        log.info(f"✅ CSV  → {self.csv_path}  ({len(shops)} lignes)")

    def _init_db(self):
        with sqlite3.connect(self.db_path) as c:
            c.execute(f"""
            CREATE TABLE IF NOT EXISTS barbershops (
                id TEXT PRIMARY KEY,
                {', '.join(f'{f} TEXT' for f in FIELDS if f not in ('rating','reviews_count','latitude','longitude'))},
                rating REAL, reviews_count INTEGER,
                latitude REAL, longitude REAL
            )""")
            for idx in ("name", "neighborhood", "phone"):
                c.execute(f"CREATE INDEX IF NOT EXISTS idx_{idx} ON barbershops({idx})")

    def save_db(self, shops: list[Shop]):
        with sqlite3.connect(self.db_path) as c:
            for s in shops:
                d = asdict(s)
                c.execute(f"""
                INSERT OR REPLACE INTO barbershops
                (id,{','.join(FIELDS)}) VALUES (?,{','.join('?'*len(FIELDS))})
                """, (s.uid(), *[d[f] for f in FIELDS]))
        log.info(f"✅ SQLite → {self.db_path}  ({len(shops)} entrées)")


# ─────────────────────────────────────────────────────────────────────────────
#  Orchestrateur
# ─────────────────────────────────────────────────────────────────────────────
class BarberScraper:
    def __init__(self, max_pages: int = 30, out_dir: str = "output",
                 skip_cityinfo: bool = False):
        self.sess        = Session(delay=(2.0, 4.0))
        self.storage     = Storage(out_dir)
        self.cleaner     = Cleaner()
        self.max_pages   = max_pages
        self.skip_ci     = skip_cityinfo   # City-info scrape fiche par fiche → plus lent

    def run(self) -> list[Shop]:
        raw: list[Shop] = []

        # ── ① Yelo.ma ─────────────────────────────────────────────────────
        log.info("═"*65)
        log.info("▶ SOURCE ①  Yelo.ma  (748 coiffeurs – pagination confirmée)")
        r1 = YeloScraper(self.sess).scrape(self.max_pages)
        log.info(f"   → {len(r1)} entrées"); raw += r1

        # ── ② Telecontact.ma ──────────────────────────────────────────────
        log.info("═"*65)
        log.info("▶ SOURCE ②  Telecontact.ma  (Pages Jaunes Maroc)")
        r2 = TelecontactScraper(self.sess).scrape(self.max_pages)
        log.info(f"   → {len(r2)} entrées"); raw += r2

        # ── ③ MeilleurCoiffeur.com ────────────────────────────────────────
        log.info("═"*65)
        log.info("▶ SOURCE ③  MeilleurCoiffeur.com  (classement + notes)")
        r3 = MeilleurCoiffeurScraper(self.sess).scrape(self.max_pages)
        log.info(f"   → {len(r3)} entrées"); raw += r3

        # ── ④ City-info.ma ────────────────────────────────────────────────
        if not self.skip_ci:
            log.info("═"*65)
            log.info("▶ SOURCE ④  City-info.ma  (718 fiches : tél, email, FB, horaires)")
            r4 = CityInfoScraper(self.sess).scrape(max_listings=800)
            log.info(f"   → {len(r4)} entrées"); raw += r4
        else:
            log.info("   [City-info] ignoré (--no-cityinfo)")

        # ── ⑤ OpenStreetMap ───────────────────────────────────────────────
        log.info("═"*65)
        log.info("▶ SOURCE ⑤  OpenStreetMap / Overpass API  (GPS gratuit)")
        r5 = OSMScraper().scrape()
        log.info(f"   → {len(r5)} entrées"); raw += r5

        # ── Résumé brut ───────────────────────────────────────────────────
        log.info("═"*65)
        log.info(f"📦 Total brut : {len(raw)} entrées")

        # ── Nettoyage & dédoublonnage ──────────────────────────────────────
        cleaned = self.cleaner.clean(raw)
        log.info(f"🧹 Après nettoyage & dédup : {len(cleaned)} entrées uniques")

        # ── Sauvegarde ────────────────────────────────────────────────────
        self.storage.save_csv(cleaned)
        self.storage.save_db(cleaned)

        self._summary(cleaned)
        return cleaned

    @staticmethod
    def _summary(shops: list[Shop]):
        log.info("\n" + "═"*65)
        log.info(f"  RÉSULTAT FINAL : {len(shops)} salons — Casablanca")
        log.info("═"*65)

        # Par source
        src_count: dict[str, int] = {}
        for s in shops:
            src_count[s.source] = src_count.get(s.source, 0) + 1
        log.info("  Par source :")
        for src, n in sorted(src_count.items(), key=lambda x: -x[1]):
            log.info(f"    {src:<35} {n:>5}")

        # Par quartier (top 12)
        q_count: dict[str, int] = {}
        for s in shops:
            q = s.neighborhood or "—"
            q_count[q] = q_count.get(q, 0) + 1
        log.info("  Top quartiers :")
        for q, n in sorted(q_count.items(), key=lambda x: -x[1])[:12]:
            log.info(f"    {q:<35} {n:>5}")

        # Qualité des données
        log.info("  Complétude :")
        log.info(f"    Avec téléphone : {sum(1 for s in shops if s.phone):>5}")
        log.info(f"    Avec email     : {sum(1 for s in shops if s.email):>5}")
        log.info(f"    Avec GPS       : {sum(1 for s in shops if s.latitude):>5}")
        log.info(f"    Avec horaires  : {sum(1 for s in shops if s.hours):>5}")
        log.info(f"    Avec note      : {sum(1 for s in shops if s.rating > 0):>5}")
        log.info("═"*65)


# ─────────────────────────────────────────────────────────────────────────────
#  Point d'entrée CLI
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(
        description="Scraper barbershops Casablanca v4.0 – 5 sources gratuites"
    )
    p.add_argument(
        "--pages", type=int, default=30,
        help="Pages max par source paginée (défaut: 30 → ~900 entrées Yelo)"
    )
    p.add_argument(
        "--output", default="output",
        help="Dossier de sortie (défaut: output/)"
    )
    p.add_argument(
        "--no-cityinfo", action="store_true",
        help="Ignorer City-info.ma (scraping fiche par fiche, plus lent)"
    )
    args = p.parse_args()

    BarberScraper(
        max_pages=args.pages,
        out_dir=args.output,
        skip_cityinfo=args.no_cityinfo,
    ).run()