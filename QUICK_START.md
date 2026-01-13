# 🚀 Guide de Démarrage Rapide - AISCA DataCareer

## Installation en 5 minutes

### 1️⃣ Prérequis
- Python 3.10+
- Clé API OpenAI ([obtenir ici](https://platform.openai.com/api-keys))

### 2️⃣ Installation Automatique

```bash
# Cloner le projet
git clone https://github.com/votre-repo/aisca-datacareer.git
cd aisca-datacareer

# Lancer l'installation automatique
python setup.py
```

Le script `setup.py` va :
- ✅ Vérifier Python
- ✅ Installer les dépendances
- ✅ Créer le fichier .env
- ✅ Générer le cache des embeddings

### 3️⃣ Configuration API Key

Éditez le fichier `.env` :

```bash
nano .env
```

Ajoutez votre clé OpenAI :

```
OPENAI_API_KEY=sk-votre-cle-ici
```

### 4️⃣ Lancement

```bash
python backend/app.py
```

Ouvrez votre navigateur : **http://localhost:5000**

---

## 🎯 Utilisation Rapide

### Questionnaire (Page 1)

1. **Profil** : Sélectionnez statut, secteur, objectif
2. **Expérience** : Décrivez vos compétences (min. 50 caractères)
3. **Outils** : Évaluez votre niveau (0-5)
4. **Récapitulatif** : Validez et lancez l'analyse

### Résultats (Page 2)

- 📊 **Score Global** : Votre pourcentage de couverture
- 🎯 **TOP 3 Métiers** : Recommandations personnalisées
- 📈 **Graphiques** : Visualisation par blocs
- 📝 **Plan de Progression** : Compétences à développer

### Chat (Page 3)

Posez vos questions à l'assistant IA :
- "Quelles formations me recommandes-tu ?"
- "Comment améliorer mes compétences en ML ?"
- "Quel est le salaire moyen d'un Data Scientist ?"

---

## 🔧 Configuration Avancée

### Variables d'Environnement

```bash
# .env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
PORT=5000
LOG_LEVEL=INFO
```

### Personnalisation du Référentiel

**Ajouter des compétences** :
Éditez `data/referentiel/competences.csv`

**Ajouter des métiers** :
Éditez `data/referentiel/metiers.json`

⚠️ **Important** : Après modification, régénérez le cache :

```bash
python backend/services/cache_builder.py
```

---

## 📊 Structure des Données

### Format Compétence (CSV)

```csv
CompetenceID,Competence,Bloc,Description
C001,Machine Learning,ML,"Développement de modèles prédictifs..."
```

### Format Métier (JSON)

```json
{
  "MetierID": "M001",
  "Metier": "Data Scientist",
  "Description": "...",
  "BlocsRequis": ["ML", "Data Engineering"],
  "NiveauExperience": "Confirmé",
  "SalaireMoyen": "45-65K€"
}
```

---

## 🐛 Dépannage

### Erreur : "Module not found"
```bash
pip install -r requirements.txt
```

### Erreur : "OpenAI API Key not configured"
Vérifiez que votre clé est bien dans `.env`

### Erreur : "Port already in use"
Changez le port dans `.env` ou tuez le processus :
```bash
lsof -ti:5000 | xargs kill
```

### Cache obsolète
Régénérez-le :
```bash
python backend/services/cache_builder.py
```

---

## 📚 Documentation Complète

- [README.md](../README.md) - Documentation principale
- [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) - API REST
- [ARCHITECTURE.md](./ARCHITECTURE.md) - Architecture détaillée

---

## 💡 Conseils

### Performance
- Le cache accélère l'analyse (génération initiale ~2 min)
- GenAI ajoute ~1-2s par analyse
- Utilisez `gpt-4o-mini` pour réduire les coûts

### Qualité des Résultats
- Descriptions > 100 caractères donnent de meilleurs résultats
- Soyez précis dans les compétences déclarées
- Mentionnez des projets concrets

### Développement
- Activez `FLASK_DEBUG=True` pour le mode debug
- Logs détaillés dans la console
- Sessions sauvegardées dans `data/users/`

---

## 🆘 Support

Besoin d'aide ? Contactez-nous :
- 📧 Email : votre.email@efrei.fr
- 💬 GitHub Issues : [lien-repo]

---

**Bon démarrage ! 🚀**
