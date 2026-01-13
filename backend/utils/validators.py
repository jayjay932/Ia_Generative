"""
Validateurs pour les entrées utilisateur
Sécurité et intégrité des données
"""

from typing import Dict, Tuple
import re


def validate_user_input(data: Dict) -> Tuple[bool, str]:
    """
    Valide les données du formulaire utilisateur
    
    Returns:
        (is_valid: bool, error_message: str)
    """
    
    # Champs requis
    required_fields = ['statut', 'secteur', 'objectif', 'texte_libre']
    
    for field in required_fields:
        if field not in data or not data[field]:
            return False, f"Le champ '{field}' est requis"
    
    # Validation texte libre
    texte_libre = data.get('texte_libre', '').strip()
    
    if len(texte_libre) < 10:
        return False, "Votre description est trop courte (minimum 10 caractères)"
    
    if len(texte_libre) > 2000:
        return False, "Votre description est trop longue (maximum 2000 caractères)"
    
    # Validation outils_scores
    outils_scores = data.get('outils_scores', {})
    
    if outils_scores:
        for outil, score in outils_scores.items():
            if not isinstance(score, (int, float)):
                return False, f"Score invalide pour {outil}"
            
            if score < 0 or score > 5:
                return False, f"Score pour {outil} doit être entre 0 et 5"
    
    # Vérification injection basique
    if contains_suspicious_patterns(texte_libre):
        return False, "Caractères suspects détectés dans votre saisie"
    
    return True, ""


def contains_suspicious_patterns(text: str) -> bool:
    """
    Détecte des patterns suspects (injection SQL/XSS basique)
    """
    suspicious_patterns = [
        r'<script[^>]*>',
        r'javascript:',
        r'onerror\s*=',
        r'onclick\s*=',
        r'DROP\s+TABLE',
        r'INSERT\s+INTO',
        r'DELETE\s+FROM',
        r'UPDATE\s+.*\s+SET'
    ]
    
    for pattern in suspicious_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    
    return False


def sanitize_text(text: str) -> str:
    """
    Nettoie le texte des caractères potentiellement dangereux
    """
    # Suppression des tags HTML
    text = re.sub(r'<[^>]+>', '', text)
    
    # Normalisation des espaces
    text = ' '.join(text.split())
    
    return text.strip()


def validate_session_id(session_id: str) -> bool:
    """
    Valide le format d'un session_id (UUID)
    """
    uuid_pattern = r'^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$'
    return bool(re.match(uuid_pattern, session_id, re.IGNORECASE))
