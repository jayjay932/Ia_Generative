"""
Tests unitaires pour l'API Flask (app.py)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import json
from backend.app import app


@pytest.fixture
def client():
    """Fixture: client de test Flask"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


class TestHealthEndpoint:
    """Tests de l'endpoint /api/health"""
    
    def test_health_check(self, client):
        """Test du health check"""
        response = client.get('/api/health')
        
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'status' in data
        assert data['status'] == 'ok'
        assert 'services' in data


class TestConfigEndpoint:
    """Tests de l'endpoint /api/config"""
    
    def test_get_config(self, client):
        """Test de récupération de la configuration"""
        response = client.get('/api/config')
        
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'statuts' in data
        assert 'secteurs' in data
        assert 'objectifs' in data
        assert 'outils' in data
        
        # Vérification du contenu
        assert isinstance(data['statuts'], list)
        assert len(data['statuts']) > 0


class TestAnalyzeEndpoint:
    """Tests de l'endpoint /api/analyze"""
    
    def test_analyze_valid_profile(self, client):
        """Test d'analyse avec un profil valide"""
        profile_data = {
            'session_id': 'test-session-123',
            'statut': 'Confirmé (3-5 ans)',
            'secteur': 'Tech/IT',
            'objectif': 'Me spécialiser',
            'texte_libre': 'J\'ai 4 ans d\'expérience en Python, SQL et machine learning. '
                          'Je développe des modèles prédictifs pour l\'e-commerce.',
            'outils_scores': {
                'Python': 4,
                'SQL': 4,
                'Machine Learning': 3
            }
        }
        
        response = client.post(
            '/api/analyze',
            data=json.dumps(profile_data),
            content_type='application/json'
        )
        
        # Note: peut être 200 ou 500 selon la disponibilité du modèle
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = json.loads(response.data)
            assert 'analysis' in data
            assert 'session_id' in data
    
    def test_analyze_missing_fields(self, client):
        """Test avec champs manquants"""
        incomplete_data = {
            'session_id': 'test-session-456',
            'statut': 'Junior'
            # Champs manquants
        }
        
        response = client.post(
            '/api/analyze',
            data=json.dumps(incomplete_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
    
    def test_analyze_short_text(self, client):
        """Test avec texte trop court"""
        profile_data = {
            'session_id': 'test-session-789',
            'statut': 'Junior',
            'secteur': 'Tech',
            'objectif': 'Apprendre',
            'texte_libre': 'Python',  # Trop court
            'outils_scores': {}
        }
        
        response = client.post(
            '/api/analyze',
            data=json.dumps(profile_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400


class TestChatEndpoint:
    """Tests de l'endpoint /api/chat"""
    
    def test_chat_message(self, client):
        """Test d'envoi de message au chat"""
        chat_data = {
            'session_id': 'test-chat-123',
            'message': 'Comment devenir Data Scientist ?',
            'context': {
                'score_global': 0.65,
                'metiers_recommandes': []
            }
        }
        
        response = client.post(
            '/api/chat',
            data=json.dumps(chat_data),
            content_type='application/json'
        )
        
        # Peut échouer si pas d'API key
        assert response.status_code in [200, 503]
    
    def test_chat_empty_message(self, client):
        """Test avec message vide"""
        chat_data = {
            'session_id': 'test-chat-456',
            'message': '',
            'context': {}
        }
        
        response = client.post(
            '/api/chat',
            data=json.dumps(chat_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400


class TestSessionEndpoint:
    """Tests de l'endpoint /api/session"""
    
    def test_get_nonexistent_session(self, client):
        """Test de récupération d'une session inexistante"""
        response = client.get('/api/session/fake-session-id')
        
        assert response.status_code == 404


class TestMetiersEndpoint:
    """Tests de l'endpoint /api/metiers"""
    
    def test_get_metiers(self, client):
        """Test de récupération des métiers"""
        response = client.get('/api/metiers')
        
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'metiers' in data
        assert isinstance(data['metiers'], list)


class TestCompetencesEndpoint:
    """Tests de l'endpoint /api/competences"""
    
    def test_get_competences(self, client):
        """Test de récupération des compétences"""
        response = client.get('/api/competences')
        
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert 'competences' in data
        assert isinstance(data['competences'], list)
        assert len(data['competences']) > 0


class TestErrorHandling:
    """Tests de gestion des erreurs"""
    
    def test_404_error(self, client):
        """Test d'endpoint inexistant"""
        response = client.get('/api/nonexistent')
        
        assert response.status_code == 404
    
    def test_invalid_json(self, client):
        """Test avec JSON invalide"""
        response = client.post(
            '/api/analyze',
            data='invalid json',
            content_type='application/json'
        )
        
        assert response.status_code in [400, 500]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
