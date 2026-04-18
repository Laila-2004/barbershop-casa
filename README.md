# Barbershops Casablanca — Documentation complète

Application web de collecte et visualisation des barbershops à Casablanca.
Scraping multi-sources → API REST → Dashboard React interactif.

---

## Architecture

```
barbershop-casa/
├── backend/
│   ├── scraper/
│   │   └── main.py          ← Scraper 5 sources (Yelo, Telecontact, MeilleurCoiffeur, CityInfo, OSM)
│   ├── api/
│   │   ├── main.py          ← FastAPI : endpoints REST + admin
│   │   ├── models.py        ← Schémas Pydantic
│   │   └── database.py      ← Connexion SQLite / PostgreSQL
│   ├── requirements.txt
│   └── Procfile             ← Railway deployment
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── Header.jsx       ← Barre de navigation + bouton scraping
    │   │   ├── StatCards.jsx    ← Cartes de métriques globales
    │   │   ├── Filters.jsx      ← Barre de filtres (quartier, source, note…)
    │   │   ├── ShopTable.jsx    ← Tableau paginé des résultats
    │   │   ├── ShopModal.jsx    ← Fiche détaillée d'un salon
    │   │   ├── MapView.jsx      ← Carte Leaflet + OpenStreetMap
    │   │   └── StatsView.jsx    ← Graphiques Recharts
    │   ├── App.jsx              ← Orchestrateur principal
    │   ├── api.js               ← Client Axios centralisé
    │   ├── main.jsx             ← Point d'entrée React
    │   └── index.css            ← Styles globaux
    ├── package.json
    ├── vite.config.js
    └── vercel.json
```

### Principe de découplage scraper / API

Le scraper et l'API sont **deux processus indépendants** qui ne communiquent que via la base SQLite/PostgreSQL :

```
Cron hebdomadaire
      ↓
  Scraper Python  →  SQLite / PostgreSQL
                              ↓
              API FastAPI (lecture seule) → Frontend React
                                                ↓
                                          Utilisateur
```

Le scraper peut tourner pendant 30 minutes sans bloquer aucune requête utilisateur.

### Sources de données

| Source | Données | Légalité |
|--------|---------|----------|
| Yelo.ma | Nom, adresse, tél, URL | ✅ Annuaire public marocain |
| Telecontact.ma | Nom, adresse, tél, note, avis | ✅ Pages Jaunes Maroc |
| MeilleurCoiffeur.com | Nom, adresse, note | ✅ Annuaire spécialisé |
| City-info.ma | Tél, email, FB, horaires | ✅ Annuaire local |
| OpenStreetMap (Overpass) | GPS, horaires, tél | ✅ Licence ODbL, 100% gratuit |

**Pourquoi pas Google Maps ?**
Le scraping de Google Maps est interdit par les CGU (section 3.2.3). L'alternative légale et gratuite est l'API Overpass (OpenStreetMap), qui fournit des centaines de barbershops géolocalisés à Casablanca.

---

## Démarrage local

### Prérequis

- Python 3.10+
- Node.js 18+
- Git

### 1. Cloner et installer le backend

```bash
git clone https://github.com/votre-compte/barbershop-casa.git
cd barbershop-casa/backend

# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate      # Linux/macOS
# venv\Scripts\activate       # Windows

pip install -r requirements.txt
```

### 2. Lancer le scraper (première fois)

```bash
cd backend

# Scraping complet (~20-40 min selon la connexion)
python scraper/main.py

# Mode rapide pour tester (sans City-info, 5 pages max)
python scraper/main.py --pages 5 --no-cityinfo

# La base est créée dans : backend/scraper/output/barbershops_casablanca.db
```

### 3. Lancer l'API

```bash
cd backend

# Depuis le dossier backend/
uvicorn api.main:app --reload --port 8000

# Documentation interactive disponible sur :
# http://localhost:8000/docs
```

### 4. Lancer le frontend

```bash
cd frontend

# Installer les dépendances
npm install

# Copier la config d'environnement
cp .env.example .env.local
# NE PAS modifier VITE_API_URL en local (le proxy Vite gère la redirection)

# Démarrer le serveur de développement
npm run dev

# L'application est disponible sur : http://localhost:5173
```

---

## Déploiement en production

### Backend sur Railway

Railway est une plateforme PaaS qui déploie directement depuis GitHub. Tier gratuit : 500h/mois.

**Étape 1 — Créer le projet Railway**
1. Aller sur [railway.app](https://railway.app) et se connecter avec GitHub
2. Cliquer "New Project" → "Deploy from GitHub repo"
3. Sélectionner votre dépôt `barbershop-casa`
4. Dans les paramètres du service, définir :
   - **Root Directory** : `backend`
   - **Start Command** : `uvicorn api.main:app --host 0.0.0.0 --port $PORT`

**Étape 2 — Variables d'environnement Railway**
```
SQLITE_PATH=/app/scraper/output/barbershops_casablanca.db
ALLOWED_ORIGINS=https://votre-site.vercel.app
```

**Étape 3 — Premier scraping en production**

Depuis le dashboard Railway, ouvrir un terminal (Shell) et lancer :
```bash
python scraper/main.py --pages 10 --no-cityinfo
```

**Étape 4 — Cron job hebdomadaire (Railway Cron)**

Dans Railway, ajouter un second service de type "Cron" :
```
Schedule : 0 3 * * 1    (tous les lundis à 3h du matin)
Command  : python scraper/main.py --pages 30
```

L'URL de votre API sera du type : `https://barbershop-api-xxxx.railway.app`

---

### Frontend sur Vercel

Vercel déploie les applications React en quelques secondes. Tier gratuit illimité pour les projets personnels.

**Étape 1 — Configurer Vercel**
1. Aller sur [vercel.com](https://vercel.com) et se connecter avec GitHub
2. Cliquer "New Project" → importer votre dépôt
3. Dans les paramètres :
   - **Root Directory** : `frontend`
   - **Framework Preset** : Vite
   - **Build Command** : `npm run build`
   - **Output Directory** : `dist`

**Étape 2 — Variable d'environnement Vercel**
```
VITE_API_URL = https://votre-api-xxxx.railway.app
```

**Étape 3 — Déployer**

Cliquer "Deploy". Vercel génère une URL publique du type :
`https://barbershops-casablanca.vercel.app`

Cette URL peut être partagée directement avec votre encadrant.

---

## Endpoints API

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/` | Informations de l'API |
| GET | `/barbershops` | Liste paginée avec filtres |
| GET | `/barbershops/{id}` | Fiche détaillée |
| GET | `/barbershops/map` | Données GPS pour la carte |
| GET | `/quartiers` | Quartiers avec comptages |
| GET | `/stats` | Statistiques globales |
| GET | `/logs` | Journal des scrapings |
| GET | `/export/csv` | Export CSV complet |
| POST | `/admin/rescrape` | Déclenche un scraping |
| GET | `/admin/scraper-status` | Statut du scraper |

**Exemples de requêtes :**
```bash
# Liste avec filtres
GET /barbershops?q=prestige&neighborhood=Maarif&has_phone=true&min_rating=4&page=1&limit=20

# Export CSV filtré
GET /export/csv?neighborhood=Anfa&has_phone=true

# Données carte
GET /barbershops/map?neighborhood=Gauthier
```

---

## Commandes utiles

```bash
# Tester l'API localement
curl http://localhost:8000/stats | python -m json.tool

# Scraping rapide (test)
python backend/scraper/main.py --pages 2 --no-cityinfo

# Build frontend pour la prod
cd frontend && npm run build

# Prévisualiser le build prod localement
cd frontend && npm run preview
```

---

## Stack technique

| Composant | Technologie | Raison |
|-----------|-------------|--------|
| Scraper | Python + requests + BeautifulSoup | Standard du scraping, robuste |
| Base de données | SQLite (dev) / PostgreSQL (prod) | Légèreté locale, scalabilité prod |
| API | FastAPI + Pydantic | Rapide, doc Swagger auto, typage |
| Frontend | React 18 + Vite | Écosystème riche, HMR rapide |
| Carte | Leaflet + react-leaflet | 100% gratuit, OpenStreetMap |
| Graphiques | Recharts | Simple, performant |
| Déploiement backend | Railway | CI/CD GitHub, tier gratuit |
| Déploiement frontend | Vercel | Déploiement instantané, CDN global |
