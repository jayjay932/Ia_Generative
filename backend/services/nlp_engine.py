"""
Moteur NLP Sémantique - Cœur du système AISCA
Gestion des embeddings SBERT, similarité cosinus et scoring
"""

import numpy as np
import pandas as pd
import pickle
from pathlib import Path
from typing import Dict, List, Tuple
from sentence_transformers import SentenceTransformer, util
import logging

from backend.config import (
    SBERT_MODEL, 
    SIMILARITY_THRESHOLD, 
    BLOCK_WEIGHTS,
    REFERENTIEL_DIR,
    CACHE_DIR,
    CACHE_ENABLED
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NLPEngine:
    """
    Moteur d'analyse sémantique basé sur SBERT
    """
    
    def __init__(self):
        """Initialise le moteur SBERT et charge le référentiel"""
        logger.info(f"Chargement du modèle SBERT: {SBERT_MODEL}")
        self.model = SentenceTransformer(SBERT_MODEL)
        
        # Chargement du référentiel
        self.competences_df = None
        self.metiers_data = None
        self.competences_embeddings = None
        self.metiers_embeddings = None
        
        self._load_referentiel()
        self._load_or_build_cache()
    
    def _load_referentiel(self):
        """Charge les données du référentiel (compétences et métiers)"""
        try:
            comp_path = REFERENTIEL_DIR / "competences.csv"
            metiers_path = REFERENTIEL_DIR / "metiers.json"
            
            if not comp_path.exists():
                raise FileNotFoundError(f"Référentiel compétences introuvable: {comp_path}")
            
            self.competences_df = pd.read_csv(comp_path)
            logger.info(f"✓ {len(self.competences_df)} compétences chargées")
            
            if metiers_path.exists():
                self.metiers_data = pd.read_json(metiers_path)
                logger.info(f"✓ {len(self.metiers_data)} métiers chargés")
            else:
                logger.warning("Fichier métiers non trouvé, fonctionnalité limitée")
                
        except Exception as e:
            logger.error(f"Erreur chargement référentiel: {e}")
            raise
    
    def _load_or_build_cache(self):
        """Charge ou construit le cache des embeddings"""
        comp_cache = CACHE_DIR / "competences_embeddings.pkl"
        metiers_cache = CACHE_DIR / "metiers_embeddings.pkl"
        
        if CACHE_ENABLED and comp_cache.exists():
            logger.info("Chargement du cache d'embeddings...")
            with open(comp_cache, 'rb') as f:
                self.competences_embeddings = pickle.load(f)
            
            if metiers_cache.exists():
                with open(metiers_cache, 'rb') as f:
                    self.metiers_embeddings = pickle.load(f)
            
            logger.info("✓ Cache chargé avec succès")
        else:
            logger.info("Construction des embeddings (première utilisation)...")
            self._build_cache()
    
    def _build_cache(self):
        """Construit et sauvegarde le cache des embeddings"""
        # Embeddings des compétences
        if 'Description' in self.competences_df.columns:
            descriptions = self.competences_df['Description'].tolist()
            self.competences_embeddings = self.model.encode(
                descriptions, 
                convert_to_tensor=True,
                show_progress_bar=True
            )
            
            # Sauvegarde
            with open(CACHE_DIR / "competences_embeddings.pkl", 'wb') as f:
                pickle.dump(self.competences_embeddings, f)
            
            logger.info(f"✓ Cache compétences créé ({len(descriptions)} embeddings)")
        
        # Embeddings des métiers
        if self.metiers_data is not None and 'Description' in self.metiers_data.columns:
            metiers_desc = self.metiers_data['Description'].tolist()
            self.metiers_embeddings = self.model.encode(
                metiers_desc,
                convert_to_tensor=True,
                show_progress_bar=True
            )
            
            with open(CACHE_DIR / "metiers_embeddings.pkl", 'wb') as f:
                pickle.dump(self.metiers_embeddings, f)
            
            logger.info(f"✓ Cache métiers créé ({len(metiers_desc)} embeddings)")
    
    def analyze_user_profile(self, user_responses: Dict) -> Dict:
        """
        Analyse sémantique du profil utilisateur
        
        Args:
            user_responses: Dict contenant les réponses utilisateur
                - texte_libre: str
                - outils_scores: Dict[str, int]
                - statut: str
                - secteur: str
                - objectif: str
        
        Returns:
            Dict avec scores par bloc et métiers recommandés
        """
        logger.info("Début de l'analyse sémantique du profil utilisateur")
        
        # Extraction texte utilisateur
        texte_libre = user_responses.get('texte_libre', '')
        outils_scores = user_responses.get('outils_scores', {})
        
        if not texte_libre or len(texte_libre.split()) < 3:
            logger.warning("Texte utilisateur trop court")
            return {"error": "Veuillez fournir une description plus détaillée"}
        
        # Encodage du texte utilisateur
        user_embedding = self.model.encode(texte_libre, convert_to_tensor=True)
        
        # Calcul similarité avec compétences
        similarities = util.cos_sim(user_embedding, self.competences_embeddings)[0]
        
        # Agrégation par bloc
        block_scores = self._compute_block_scores(similarities, outils_scores)
        
        # Recommandation métiers
        metiers_recommandes = self._recommend_metiers(block_scores, user_responses)
        
        # Compétences à développer
        competences_faibles = self._identify_weak_competences(similarities)
        
        return {
            "block_scores": block_scores,
            "metiers_recommandes": metiers_recommandes,
            "competences_a_developper": competences_faibles,
            "score_global": self._compute_global_score(block_scores)
        }
    
    def _compute_block_scores(self, similarities: np.ndarray, outils_scores: Dict) -> Dict:
        """
        Calcule les scores de couverture par bloc de compétences
        
        Formule: Score_bloc = (Σ sim_i * weight_i) / Σ weight_i
        """
        block_scores = {}
        
        # Groupement par bloc
        for block_name in self.competences_df['Bloc'].unique():
            block_mask = self.competences_df['Bloc'] == block_name
            block_indices = self.competences_df[block_mask].index
            
            # Similarités du bloc
            block_sims = [float(similarities[i]) for i in block_indices]
            
            # Score pondéré
            weight = BLOCK_WEIGHTS.get(block_name, 1.0)
            
            # Moyenne des top 3 similarités (focus sur compétences fortes)
            top_sims = sorted(block_sims, reverse=True)[:3]
            avg_similarity = np.mean(top_sims) if top_sims else 0.0
            
            # Bonus outils (si applicable)
            outils_bonus = self._compute_outils_bonus(block_name, outils_scores)
            
            # Score final du bloc
            final_score = min((avg_similarity * 0.7 + outils_bonus * 0.3), 1.0)
            
            block_scores[block_name] = {
                "score": round(final_score, 3),
                "weight": weight,
                "top_competences": self._get_top_competences(block_name, similarities, n=3)
            }
        
        return block_scores
    
    def _compute_outils_bonus(self, block_name: str, outils_scores: Dict) -> float:
        """Calcule un bonus basé sur la maîtrise des outils déclarée"""
        # Mapping bloc -> outils clés
        bloc_outils = {
            "Collecte & Préparation": ["SQL", "Python", "Excel / Google Sheets"],
            "Analyse & Visualisation": ["Python", "R", "Power BI", "Tableau"],
            "Machine Learning": ["Python", "R"],
            "Big Data & Engineering": ["Spark / Hadoop", "Docker / Kubernetes"],
            "Outils & Technologies": ["Git / GitHub", "Cloud (AWS/Azure/GCP)"]
        }
        
        outils_concernes = bloc_outils.get(block_name, [])
        if not outils_concernes:
            return 0.0
        
        scores = [outils_scores.get(outil, 0) / 5.0 for outil in outils_concernes]
        return np.mean(scores) if scores else 0.0
    
    def _get_top_competences(self, block_name: str, similarities: np.ndarray, n: int = 3) -> List[Dict]:
        """Retourne les top N compétences d'un bloc"""
        block_mask = self.competences_df['Bloc'] == block_name
        block_df = self.competences_df[block_mask].copy()
        
        block_df['similarity'] = [float(similarities[i]) for i in block_df.index]
        top_comp = block_df.nlargest(n, 'similarity')
        
        return [
            {
                "nom": row['Competence'],
                "score": round(row['similarity'], 3)
            }
            for _, row in top_comp.iterrows()
        ]
    
    def _compute_global_score(self, block_scores: Dict) -> float:
        """
        Calcul du score global de couverture
        Formule pondérée : Σ(score_i * weight_i) / Σ(weight_i)
        """
        numerateur = sum(
            data['score'] * data['weight'] 
            for data in block_scores.values()
        )
        denominateur = sum(data['weight'] for data in block_scores.values())
        
        return round(numerateur / denominateur, 3) if denominateur > 0 else 0.0
    
    def _recommend_metiers(self, block_scores: Dict, user_responses: Dict) -> List[Dict]:
        """
        Recommande les 3 métiers les plus adaptés au profil
        """
        if self.metiers_data is None:
            return []
        
        metiers_scores = []
        
        for _, metier in self.metiers_data.iterrows():
            # Blocs requis pour ce métier
            blocs_requis = metier.get('BlocsRequis', [])
            
            # Score d'adéquation
            score_adequation = self._compute_metier_match(block_scores, blocs_requis)
            
            # Filtre par expérience
            niveau_requis = metier.get('NiveauExperience', 'Junior')
            statut_user = user_responses.get('statut', '')
            
            if self._is_niveau_compatible(statut_user, niveau_requis):
                metiers_scores.append({
                    "metier": metier['Metier'],
                    "score": score_adequation,
                    "description": metier.get('Description', ''),
                    "salaire_moyen": metier.get('SalaireMoyen', 'N/A'),
                    "niveau": niveau_requis,
                    "blocs_cles": blocs_requis[:3]
                })
        
        # Top 3
        metiers_scores.sort(key=lambda x: x['score'], reverse=True)
        return metiers_scores[:3]
    
    def _compute_metier_match(self, block_scores: Dict, blocs_requis: List[str]) -> float:
        """Calcule le score d'adéquation métier"""
        if not blocs_requis:
            return 0.0
        
        scores = [block_scores.get(bloc, {}).get('score', 0.0) for bloc in blocs_requis]
        return round(np.mean(scores), 3)
    
    def _is_niveau_compatible(self, statut_user: str, niveau_requis: str) -> bool:
        """Vérifie compatibilité niveau utilisateur / métier"""
        niveau_mapping = {
            "Étudiant": ["Junior", "Stagiaire"],
            "Junior": ["Junior", "Confirmé"],
            "Confirmé": ["Junior", "Confirmé", "Senior"],
            "Senior": ["Confirmé", "Senior", "Lead"]
        }
        
        for key in niveau_mapping:
            if key in statut_user:
                return niveau_requis in niveau_mapping[key]
        
        return True  # Par défaut, compatible
    
    def _identify_weak_competences(self, similarities: np.ndarray, n: int = 5) -> List[Dict]:
        """Identifie les compétences à développer (scores faibles)"""
        comp_df = self.competences_df.copy()
        comp_df['similarity'] = [float(similarities[i]) for i in comp_df.index]
        
        # Compétences sous le seuil
        weak_comp = comp_df[comp_df['similarity'] < SIMILARITY_THRESHOLD].nsmallest(n, 'similarity')
        
        return [
            {
                "competence": row['Competence'],
                "bloc": row['Bloc'],
                "score_actuel": round(row['similarity'], 3),
                "priorite": "Haute" if row['similarity'] < 0.2 else "Moyenne"
            }
            for _, row in weak_comp.iterrows()
        ]


# === FONCTION UTILITAIRE ===
def quick_similarity_test(text1: str, text2: str) -> float:
    """Test rapide de similarité entre deux textes"""
    model = SentenceTransformer(SBERT_MODEL)
    embeddings = model.encode([text1, text2], convert_to_tensor=True)
    similarity = util.cos_sim(embeddings[0], embeddings[1])
    return float(similarity)


if __name__ == "__main__":
    # Test du moteur
    engine = NLPEngine()
    print("✓ Moteur NLP initialisé avec succès")
