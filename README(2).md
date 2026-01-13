# 🚀 AISCA DataCareer

**Système de Recommandation de Métiers Data Science basé sur l'Analyse Sémantique**

Application web d'orientation professionnelle utilisant NLP, embeddings SBERT et IA Générative pour recommander les métiers data les plus adaptés à votre profil.

---

## 📋 Table des Matières

- [Aperçu](#aperçu)
- [Fonctionnalités](#fonctionnalités)
- [Architecture](#architecture)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Structure du Projet](#structure-du-projet)
- [Technologies](#technologies)
- [Auteurs](#auteurs)

---

## 🎯 Aperçu

AISCA DataCareer est un projet académique EFREI (2025-26) développé dans le cadre du cours d'IA Générative. Le système analyse votre profil professionnel à l'aide de techniques NLP avancées (SBERT, similarité cosinus) et recommande les 3 métiers data les plus adaptés.

**Objectifs pédagogiques :**
- Maîtriser les embeddings contextuels (SBERT)
- Implémenter un système de scoring sémantique
- Intégrer une IA Générative de manière responsable
- Développer une interface web professionnelle
- Appliquer les principes RAG (Retrieval Augmented Generation)

---

## ✨ Fonctionnalités

### 🔍 Analyse Sémantique
- **Embeddings SBERT** : Transformation des textes en vecteurs sémantiques
- **Similarité Cosinus** : Calcul de proximité entre profil utilisateur et compétences
- **Scoring Pondéré** : Formule d'agrégation multi-blocs avec pondérations

### 🎯 Recommandations Intelligentes
- **TOP 3 Métiers** : Recommandations personnalisées selon le profil
- **Score de Couverture** : Pourcentage d'adéquation par bloc de compétences
- **Compétences à Développer** : Identification des axes de progression

### 🤖 IA Générative (Usage Limité)
- **Enrichissement de Saisie** : Amélioration des descriptions courtes
- **Plan de Progression** : Génération d'un parcours personnalisé
- **Synthèse Executive** : Résumé professionnel style LinkedIn

### 💬 Chat RAG
- **Assistant Conversationnel** : Questions/réponses sur votre analyse
- **Contexte Sémantique** : Réponses basées sur votre profil
- **OpenAI Integration** : Powered by GPT-4

### 🎨 Interface Moderne
- **Design Apple/Airbnb** : Thème blanc/noir épuré
- **Navigation Multi-Étapes** : Questionnaire progressif intuitif
- **Visualisations** : Graphiques radars et barres (Chart.js)
- **Responsive** : Adaptée mobile et desktop

---

## 🏗️ Architecture

```
┌─────────────────┐
│   Frontend      │  HTML/CSS/JS
│   (Streamlit    │  Interface utilisateur
│   alternative)  │  moderne et interactive
└────────┬────────┘
         │
         │ HTTP/JSON
         ▼
┌─────────────────┐
│   Flask API     │  Routes REST
│                 │  /analyze, /chat
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌──────────┐
│  NLP   │ │  GenAI   │
│ Engine │ │ Service  │
│ SBERT  │ │ OpenAI   │
└────────┘ └──────────┘
    │
    ▼
┌─────────────────┐
│  Référentiel    │  92 compétences
│  compétences +  │  20 métiers
│  métiers        │  (CSV + JSON)
└─────────────────┘
```

### Flux Principal

1. **Collecte** : Utilisateur remplit le questionnaire (statut, texte libre, outils Likert)
2. **Analyse NLP** : 
   - Encodage SBERT des réponses
   - Calcul similarité avec référentiel
   - Agrégation scores par bloc
3. **GenAI** (optionnel) :
   - Enrichissement texte court
   - Génération plan + synthèse
4. **Recommandation** :
   - Classement des métiers
   - TOP 3 + visualisation
5. **Chat RAG** : Questions/réponses contextuelles

---

## 🛠️ Installation

### Prérequis
- Python 3.10+
- pip
- OpenAI API Key (pour GenAI)

### Étapes

1. **Cloner le repository**
```bash
git clone https://github.com/votre-repo/aisca-datacareer.git
cd aisca-datacareer
```

2. **Créer un environnement virtuel**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
```

3. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

4. **Configuration**
```bash
cp .env.example .env
nano .env  # Ajoutez votre OPENAI_API_KEY
```

5. **Générer le cache des embeddings** (première utilisation)
```bash
python backend/services/cache_builder.py
```

6. **Lancer l'application**
```bash
python backend/app.py
```

7. **Accéder à l'interface**
Ouvrez votre navigateur : `http://localhost:5000`

---

## 🎮 Utilisation

### 1️⃣ Questionnaire de Profilage

1. Renseignez votre **statut** (étudiant, junior, senior...)
2. Indiquez votre **secteur** d'activité
3. Précisez votre **objectif** professionnel
4. Rédigez une **description libre** de votre expérience (min. 50 caractères)
5. Évaluez vos **compétences** sur les outils (échelle 0-5)
6. Validez le **récapitulatif**

### 2️⃣ Résultats

- **Score Global** : Pourcentage de couverture du profil
- **TOP 3 Métiers** : Recommandations personnalisées
- **Graphiques** : Visualisation par blocs de compétences
- **Plan de Progression** : Compétences à développer
- **Synthèse Executive** : Résumé professionnel

### 3️⃣ Chat Assistant

Posez des questions sur votre analyse :
- "Comment devenir Data Scientist ?"
- "Quelles formations me recommandes-tu ?"
- "Quels sont mes points forts ?"

---

## 📁 Structure du Projet

```
AISCA-DataCareer/
│
├── backend/
│   ├── app.py                    # Flask API principale
│   ├── config.py                 # Configuration centrale
│   ├── services/
│   │   ├── nlp_engine.py         # Moteur SBERT + scoring
│   │   ├── genai_service.py      # Intégration OpenAI
│   │   └── cache_builder.py      # Génération embeddings
│   └── utils/
│       ├── validators.py         # Validation entrées
│       └── session_manager.py    # Gestion sessions
│
├── frontend/
│   ├── index.html                # Page profilage
│   ├── chat.html                 # Page chat RAG
│   ├── results.html              # Page résultats
│   └── assets/
│       ├── css/style.css         # Design moderne
│       └── js/
│           ├── app.js            # Client API
│           ├── profiling.js      # Logique formulaire
│           └── charts.js         # Visualisations
│
├── data/
│   ├── referentiel/
│   │   ├── competences.csv       # 92 compétences + blocs
│   │   └── metiers.json          # 20 métiers data
│   └── cache/
│       └── *.pkl                 # Embeddings pré-calculés
│
├── requirements.txt              # Dépendances Python
├── .env.example                  # Template configuration
└── README.md                     # Ce fichier
```

---

## 🔧 Technologies

### Backend
- **Flask** : Framework web Python
- **Sentence-Transformers** : SBERT pour embeddings
- **OpenAI API** : GPT-4 pour GenAI
- **NumPy / Pandas** : Manipulation de données
- **Scikit-learn** : Similarité cosinus

### Frontend
- **HTML5 / CSS3** : Structure et design
- **Vanilla JavaScript** : Logique client
- **Chart.js** : Visualisations interactives
- **Fetch API** : Communication avec le backend

### Data
- **CSV** : Référentiel compétences
- **JSON** : Référentiel métiers
- **Pickle** : Cache embeddings

---

## 📊 Métriques & Performance

- **92 compétences** organisées en 6 blocs
- **20 métiers** couvrant tout l'écosystème data
- **Temps d'analyse** : ~2-3 secondes
- **Cache embeddings** : ~50 Mo
- **Coût GenAI** : ~0.005$ par analyse (GPT-4o-mini)

---

## 🚀 Prochaines Étapes

- [ ] Page `results.html` complète avec graphiques
- [ ] Page `chat.html` avec historique
- [ ] Visualisations Chart.js (radar, bars)
- [ ] Export PDF des résultats
- [ ] Tests unitaires (pytest)
- [ ] Déploiement Heroku/Render

---

## 👥 Auteurs

**Projet Académique EFREI - Data Engineering & AI 2025-26**

- [Votre Nom] - [GitHub](https://github.com/votre-pseudo)
- [Binôme] - [GitHub](https://github.com/binome-pseudo)

---

## 📄 Licence

Projet académique - EFREI Paris

---

## 🙏 Remerciements

- **Prof. Sarah Malaeb** - Encadrement projet
- **Anthropic** - Référentiel ROME
- **Hugging Face** - Modèles SBERT
- **OpenAI** - API GPT

---

**Made with ❤️ and ☕ by EFREI students**
