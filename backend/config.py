"""
Configuration centrale du projet AISCA-DataCareer
Gestion des paramètres, API keys et constantes
"""

import os
from pathlib import Path

# === CHEMINS ===
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REFERENTIEL_DIR = DATA_DIR / "referentiel"
CACHE_DIR = DATA_DIR / "cache"
USERS_DIR = DATA_DIR / "users"
MODELS_DIR = BASE_DIR / "models"

# Création des dossiers si nécessaire
for directory in [DATA_DIR, REFERENTIEL_DIR, CACHE_DIR, USERS_DIR, MODELS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# === API CONFIGURATION ===
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = "gpt-4o-mini"  # Modèle économique pour GenAI
MAX_TOKENS = 500
TEMPERATURE = 0.7

# === NLP CONFIGURATION ===
SBERT_MODEL = "all-MiniLM-L6-v2"  # Modèle léger et performant
SIMILARITY_THRESHOLD = 0.3  # Seuil minimal de similarité
MIN_TEXT_LENGTH = 5  # Mots minimum pour enrichissement GenAI

# === SCORING CONFIGURATION ===
# Pondérations des blocs de compétences (ajustables)
BLOCK_WEIGHTS = {
    "Collecte & Préparation": 1.0,
    "Analyse & Visualisation": 1.0,
    "Machine Learning": 1.2,
    "Big Data & Engineering": 1.1,
    "Communication & Business": 0.9,
    "Outils & Technologies": 1.0
}

# Seuils de recommandation
SCORE_THRESHOLDS = {
    "excellent": 0.75,
    "bon": 0.60,
    "moyen": 0.45,
    "faible": 0.30
}

# === QUESTIONNAIRE CONFIGURATION ===
STATUTS = [
    "Étudiant (Licence/Master)",
    "Étudiant (École d'ingénieur)",
    "En reconversion professionnelle",
    "Junior (0-2 ans d'expérience)",
    "Confirmé (3-5 ans d'expérience)",
    "Senior (5+ ans d'expérience)",
    "Freelance/Consultant"
]

SECTEURS = [
    "Finance/Banque/Assurance",
    "E-commerce/Retail",
    "Santé/Pharmaceutique",
    "Tech/IT/Software",
    "Marketing/Communication",
    "Industrie/Manufacturing",
    "Énergie/Utilities",
    "Transport/Logistique",
    "Autre/En recherche"
]

OBJECTIFS = [
    "Découvrir les métiers de la data",
    "Me spécialiser dans un domaine précis",
    "Monter en compétences techniques",
    "Évoluer vers un poste managérial",
    "Me reconvertir dans la data",
    "Trouver mon premier emploi data",
    "Devenir freelance/consultant"
]

# === OUTILS & COMPÉTENCES ===
OUTILS_EVALUATION = [
    "SQL",
    "Python",
    "R",
    "Excel / Google Sheets",
    "Power BI",
    "Tableau",
    "Spark / Hadoop",
    "Docker / Kubernetes",
    "Git / GitHub",
    "Cloud (AWS/Azure/GCP)"
]

# === CACHE & PERFORMANCE ===
CACHE_ENABLED = True
REBUILD_CACHE_ON_STARTUP = False  # Mettre à True si données référentiel modifiées

# === FRONTEND URLS ===
CORS_ORIGINS = ["http://localhost:5000", "http://127.0.0.1:5000"]

# === LOGGING ===
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
