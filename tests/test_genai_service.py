"""
Tests unitaires pour le service GenAI (genai_service.py)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from backend.services.genai_service import GenAIService


class TestGenAIService:
    """Tests du service GenAI"""
    
    @pytest.fixture
    def service(self):
        """Fixture: instance du service GenAI"""
        return GenAIService()
    
    def test_service_initialization(self, service):
        """Test de l'initialisation du service"""
        assert service.cache is not None
        assert isinstance(service.cache, dict)
    
    def test_enrich_short_input(self, service):
        """Test d'enrichissement d'un texte court"""
        short_text = "Python data"
        enriched = service.enrich_user_input(short_text)
        
        # Devrait être enrichi (si API disponible) ou retourné tel quel
        assert enriched is not None
        assert len(enriched) >= len(short_text)
    
    def test_enrich_long_input(self, service):
        """Test avec un texte déjà suffisamment long"""
        long_text = "J'ai plusieurs années d'expérience en analyse de données avec Python"
        enriched = service.enrich_user_input(long_text)
        
        # Devrait retourner le texte original (pas besoin d'enrichissement)
        assert enriched == long_text
    
    def test_generate_progression_plan_structure(self, service):
        """Test de la structure du plan de progression"""
        analysis_result = {
            'score_global': 0.65,
            'metiers_recommandes': [
                {'metier': 'Data Analyst', 'score': 0.78}
            ],
            'competences_a_developper': [
                {'competence': 'Machine Learning', 'bloc': 'ML', 'priorite': 'Haute'}
            ]
        }
        
        user_profile = {
            'statut': 'Junior',
            'secteur': 'Tech',
            'objectif': 'Me spécialiser'
        }
        
        plan = service.generate_progression_plan(analysis_result, user_profile)
        
        assert plan is not None
        assert len(plan) > 0
        assert isinstance(plan, str)
    
    def test_generate_executive_summary_structure(self, service):
        """Test de la structure de la synthèse executive"""
        analysis_result = {
            'score_global': 0.70,
            'metiers_recommandes': [
                {'metier': 'Data Scientist', 'score': 0.75}
            ],
            'block_scores': {
                'Machine Learning': {'score': 0.8, 'weight': 1.2},
                'Data Engineering': {'score': 0.6, 'weight': 1.0}
            }
        }
        
        user_profile = {
            'statut': 'Confirmé',
            'secteur': 'Finance'
        }
        
        summary = service.generate_executive_summary(analysis_result, user_profile)
        
        assert summary is not None
        assert len(summary) > 0
        assert isinstance(summary, str)
    
    def test_cache_functionality(self, service):
        """Test du système de cache"""
        # Premier appel
        text1 = "test data"
        enriched1 = service.enrich_user_input(text1)
        
        # Deuxième appel identique (devrait utiliser le cache)
        enriched2 = service.enrich_user_input(text1)
        
        # Résultats devraient être identiques
        assert enriched1 == enriched2
    
    def test_fallback_plan_generation(self, service):
        """Test de génération de plan en fallback (sans API)"""
        # Force l'absence de client pour tester le fallback
        original_client = service.client
        service.client = None
        
        analysis_result = {
            'competences_a_developper': [
                {'competence': 'Python', 'bloc': 'Programmation', 'priorite': 'Haute'},
                {'competence': 'SQL', 'bloc': 'Bases de données', 'priorite': 'Moyenne'}
            ]
        }
        
        plan = service._generate_fallback_plan(analysis_result)
        
        assert plan is not None
        assert 'Python' in plan
        assert 'SQL' in plan
        
        # Restauration
        service.client = original_client
    
    def test_fallback_summary_generation(self, service):
        """Test de génération de synthèse en fallback"""
        original_client = service.client
        service.client = None
        
        analysis_result = {
            'score_global': 0.72,
            'metiers_recommandes': [
                {'metier': 'Data Engineer', 'score': 0.80}
            ]
        }
        
        user_profile = {
            'statut': 'Senior'
        }
        
        summary = service._generate_fallback_summary(analysis_result, user_profile)
        
        assert summary is not None
        assert 'Data Engineer' in summary
        assert '72' in summary or '0.72' in summary
        
        service.client = original_client


class TestCachingMechanism:
    """Tests du mécanisme de cache"""
    
    @pytest.fixture
    def service(self):
        return GenAIService()
    
    def test_cache_key_generation(self, service):
        """Test de génération de clé de cache"""
        key1 = service._get_cache_key("test prompt", "function1")
        key2 = service._get_cache_key("test prompt", "function1")
        key3 = service._get_cache_key("different prompt", "function1")
        
        assert key1 == key2  # Même prompt = même clé
        assert key1 != key3  # Prompt différent = clé différente
    
    def test_cache_save_load(self, service):
        """Test de sauvegarde et chargement du cache"""
        # Ajout dans le cache
        test_key = "test_key_123"
        test_value = "test response"
        service.cache[test_key] = test_value
        
        # Sauvegarde
        service._save_cache()
        
        # Création d'une nouvelle instance (charge le cache)
        new_service = GenAIService()
        
        # Vérification
        assert test_key in new_service.cache
        assert new_service.cache[test_key] == test_value


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
