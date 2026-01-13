"""
Gestionnaire de sessions utilisateurs
Sauvegarde et récupération des analyses
"""

import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
import logging

from backend.config import USERS_DIR

logger = logging.getLogger(__name__)


class SessionManager:
    """
    Gère la persistance des sessions utilisateurs
    """
    
    def __init__(self):
        """Initialise le gestionnaire de sessions"""
        self.sessions_dir = USERS_DIR
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"✓ Session manager initialisé ({self.sessions_dir})")
    
    def generate_session_id(self) -> str:
        """Génère un nouvel ID de session unique"""
        return str(uuid.uuid4())
    
    def save_session(self, session_id: str, data: Dict) -> bool:
        """
        Sauvegarde les données d'une session
        
        Args:
            session_id: ID de session
            data: Données à sauvegarder
        
        Returns:
            True si succès, False sinon
        """
        try:
            session_file = self.sessions_dir / f"{session_id}.json"
            
            # Ajout métadonnées
            data['metadata'] = data.get('metadata', {})
            data['metadata']['last_update'] = datetime.now().isoformat()
            
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✓ Session {session_id[:8]}... sauvegardée")
            return True
            
        except Exception as e:
            logger.error(f"Erreur sauvegarde session {session_id}: {e}")
            return False
    
    def load_session(self, session_id: str) -> Optional[Dict]:
        """
        Charge les données d'une session existante
        
        Args:
            session_id: ID de session à charger
        
        Returns:
            Dict avec les données ou None si non trouvée
        """
        try:
            session_file = self.sessions_dir / f"{session_id}.json"
            
            if not session_file.exists():
                logger.warning(f"Session {session_id} non trouvée")
                return None
            
            with open(session_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"✓ Session {session_id[:8]}... chargée")
            return data
            
        except Exception as e:
            logger.error(f"Erreur chargement session {session_id}: {e}")
            return None
    
    def delete_session(self, session_id: str) -> bool:
        """
        Supprime une session
        
        Args:
            session_id: ID de session à supprimer
        
        Returns:
            True si succès, False sinon
        """
        try:
            session_file = self.sessions_dir / f"{session_id}.json"
            
            if session_file.exists():
                session_file.unlink()
                logger.info(f"✓ Session {session_id} supprimée")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Erreur suppression session {session_id}: {e}")
            return False
    
    def list_sessions(self) -> list:
        """
        Liste toutes les sessions disponibles
        
        Returns:
            Liste des session_ids
        """
        try:
            sessions = []
            for file in self.sessions_dir.glob("*.json"):
                sessions.append(file.stem)
            
            return sorted(sessions)
            
        except Exception as e:
            logger.error(f"Erreur listage sessions: {e}")
            return []
    
    def get_session_count(self) -> int:
        """Retourne le nombre total de sessions"""
        return len(list(self.sessions_dir.glob("*.json")))
    
    def cleanup_old_sessions(self, days: int = 30):
        """
        Nettoie les sessions de plus de X jours
        
        Args:
            days: Nombre de jours d'ancienneté
        """
        from datetime import timedelta
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            cleaned = 0
            
            for file in self.sessions_dir.glob("*.json"):
                file_time = datetime.fromtimestamp(file.stat().st_mtime)
                
                if file_time < cutoff_date:
                    file.unlink()
                    cleaned += 1
            
            if cleaned > 0:
                logger.info(f"✓ {cleaned} sessions anciennes supprimées")
            
            return cleaned
            
        except Exception as e:
            logger.error(f"Erreur nettoyage sessions: {e}")
            return 0
