"""
Tests unitaires pour le moteur NLP (nlp_engine.py)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import numpy as np
from backend.services.nlp_engine import NLPEngine, quick_similarity_test


class TestNLPEngine:
    """Tests du moteur NLP"""
    
    @pytest.fixture
    def engine(self):
        """Fixture: instance du moteur NLP"""
        return NLPEngine()
    
    def test_engine_initialization(self, engine):
        """Test de l'initialisation du moteur"""
        assert engine.model is not None
        assert engine.competences_df is not None
        assert len(engine.competences_df) > 0
        assert engine.competences_embeddings is not None
    
    def test_similarity_calculation(self):
        """Test du calcul de similarité"""
        sim = quick_similarity_test(
            "Python data analysis",
            "Analyse de données avec Python"
        )
        assert 0 <= sim <= 1
        assert sim > 0.5  # Devrait être assez similaire
    
    def test_analyze_user_profile_valid(self, engine):
        """Test d'analyse avec un profil valide"""
        user_data = {
            'texte_libre': "J'ai 3 ans d'expérience en Python, SQL et machine learning. "
                          "J'ai travaillé sur des projets de classification et régression.",
            'outils_scores': {
                'Python': 4,
                'SQL': 3,
                'Machine Learning': 3
            },
            'statut': 'Confirmé (3-5 ans)',
            'secteur': 'Tech/IT',
            'objectif': 'Me spécialiser'
        }
        
        result = engine.analyze_user_profile(user_data)
        
        assert 'block_scores' in result
        assert 'metiers_recommandes' in result
        assert 'score_global' in result
        assert 'competences_a_developper' in result
        
        # Vérification du score global
        assert 0 <= result['score_global'] <= 1
        
        # Vérification des métiers
        assert len(result['metiers_recommandes']) <= 3
    
    def test_analyze_user_profile_short_text(self, engine):
        """Test avec un texte trop court"""
        user_data = {
            'texte_libre': "Python",
            'outils_scores': {},
            'statut': 'Junior',
            'secteur': 'Tech',
            'objectif': 'Apprendre'
        }
        
        result = engine.analyze_user_profile(user_data)
        
        assert 'error' in result or 'block_scores' in result
    
    def test_block_scores_structure(self, engine):
        """Test de la structure des scores par bloc"""
        user_data = {
            'texte_libre': "Expérience en nettoyage de données, SQL, Python pandas et visualisation",
            'outils_scores': {'Python': 4, 'SQL': 3},
            'statut': 'Junior',
            'secteur': 'Tech',
            'objectif': 'Progresser'
        }
        
        result = engine.analyze_user_profile(user_data)
        
        if 'block_scores' in result:
            for bloc_name, bloc_data in result['block_scores'].items():
                assert 'score' in bloc_data
                assert 'weight' in bloc_data
                assert 'top_competences' in bloc_data
                assert 0 <= bloc_data['score'] <= 1
    
    def test_metier_recommendation_relevance(self, engine):
        """Test de la pertinence des recommandations"""
        # Profil clairement orienté Data Analyst
        user_data = {
            'texte_libre': "Je maîtrise SQL, Excel, Power BI et la visualisation de données. "
                          "J'ai réalisé de nombreux tableaux de bord et rapports.",
            'outils_scores': {
                'SQL': 4,
                'Excel / Google Sheets': 4,
                'Power BI': 4,
                'Python': 2
            },
            'statut': 'Junior',
            'secteur': 'Finance',
            'objectif': 'Trouver mon premier emploi'
        }
        
        result = engine.analyze_user_profile(user_data)
        
        if 'metiers_recommandes' in result and len(result['metiers_recommandes']) > 0:
            top_metier = result['metiers_recommandes'][0]['metier']
            # Devrait recommander Data Analyst ou BI Analyst
            assert 'Analyst' in top_metier


class TestSimilarityFunctions:
    """Tests des fonctions de similarité"""
    
    def test_similarity_identical_texts(self):
        """Test avec textes identiques"""
        text = "Machine learning avec Python"
        sim = quick_similarity_test(text, text)
        assert sim > 0.99  # Presque 1.0
    
    def test_similarity_related_texts(self):
        """Test avec textes liés sémantiquement"""
        sim = quick_similarity_test(
            "Apprentissage automatique et deep learning",
            "Intelligence artificielle et réseaux de neurones"
        )
        assert sim > 0.4  # Devrait être modérément similaire
    
    def test_similarity_unrelated_texts(self):
        """Test avec textes non liés"""
        sim = quick_similarity_test(
            "Analyse de données avec Python",
            "Recette de cuisine italienne"
        )
        assert sim < 0.3  # Devrait être peu similaire


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
