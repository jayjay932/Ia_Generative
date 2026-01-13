"""
Service GenAI - Intégration OpenAI pour enrichissement et génération
Utilisation stratégique et limitée selon EF4
"""

import os
import json
import hashlib
from typing import Dict, Optional
from openai import OpenAI
import logging

from backend.config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    MAX_TOKENS,
    TEMPERATURE,
    MIN_TEXT_LENGTH,
    CACHE_DIR
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GenAIService:
    """
    Service d'intégration GenAI avec caching pour optimisation coûts
    """
    
    def __init__(self):
        """Initialise le client OpenAI"""
        if not OPENAI_API_KEY:
            logger.warning("⚠️  OPENAI_API_KEY non configurée - GenAI désactivée")
            self.client = None
        else:
            self.client = OpenAI(api_key=OPENAI_API_KEY)
            logger.info("✓ Client OpenAI initialisé")
        
        # Cache local pour éviter appels répétés
        self.cache_file = CACHE_DIR / "genai_cache.json"
        self.cache = self._load_cache()
    
    def _load_cache(self) -> Dict:
        """Charge le cache local des réponses GenAI"""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Erreur chargement cache: {e}")
        return {}
    
    def _save_cache(self):
        """Sauvegarde le cache"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Erreur sauvegarde cache: {e}")
    
    def _get_cache_key(self, prompt: str, function_name: str) -> str:
        """Génère une clé de cache unique"""
        content = f"{function_name}:{prompt}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _call_openai(self, system_prompt: str, user_prompt: str, cache_key: str) -> Optional[str]:
        """
        Appel générique à OpenAI avec gestion du cache
        """
        if not self.client:
            logger.warning("Client OpenAI non disponible")
            return None
        
        # Vérification cache
        if cache_key in self.cache:
            logger.info(f"✓ Résultat trouvé dans le cache ({cache_key[:8]}...)")
            return self.cache[cache_key]
        
        try:
            logger.info(f"📡 Appel API OpenAI ({OPENAI_MODEL})...")
            
            response = self.client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE
            )
            
            result = response.choices[0].message.content.strip()
            
            # Sauvegarde dans le cache
            self.cache[cache_key] = result
            self._save_cache()
            
            logger.info(f"✓ Réponse générée et mise en cache")
            return result
            
        except Exception as e:
            logger.error(f"Erreur OpenAI API: {e}")
            return None
    
    def enrich_user_input(self, user_text: str) -> str:
        """
        EF4.1: Enrichit les saisies utilisateur trop courtes
        
        Condition: Seulement si len(texte) < MIN_TEXT_LENGTH mots
        """
        words = user_text.split()
        
        if len(words) >= MIN_TEXT_LENGTH:
            logger.info("Texte suffisamment long, pas d'enrichissement nécessaire")
            return user_text
        
        logger.info(f"Enrichissement texte court ({len(words)} mots)")
        
        system_prompt = """Tu es un assistant spécialisé en data science et analyse de profils professionnels.
Ton rôle est d'enrichir de manière concise et technique une courte description utilisateur en ajoutant du contexte métier pertinent.

RÈGLES STRICTES:
- Ajoute UNIQUEMENT du contexte technique Data Science/IA
- Maximum 2-3 phrases supplémentaires
- Garde le sens original intact
- Utilise un vocabulaire professionnel (compétences, outils, méthodologies)
- Ne change PAS les faits déclarés par l'utilisateur"""

        user_prompt = f"""Enrichis cette courte description pour améliorer l'analyse sémantique:

Texte original: "{user_text}"

Texte enrichi (garde l'original + ajoute du contexte technique):"""

        cache_key = self._get_cache_key(user_text, "enrich_input")
        enriched = self._call_openai(system_prompt, user_prompt, cache_key)
        
        return enriched if enriched else user_text
    
    def generate_progression_plan(self, analysis_result: Dict, user_profile: Dict) -> str:
        """
        EF4.2: Génère un plan de progression personnalisé
        
        Args:
            analysis_result: Résultats de l'analyse NLP
            user_profile: Profil utilisateur (statut, secteur, objectif)
        
        Returns:
            Plan de progression structuré
        """
        if not self.client:
            return self._generate_fallback_plan(analysis_result)
        
        logger.info("Génération du plan de progression...")
        
        # Extraction données clés
        competences_faibles = analysis_result.get('competences_a_developper', [])
        metiers_cibles = analysis_result.get('metiers_recommandes', [])
        score_global = analysis_result.get('score_global', 0)
        
        # Construction du contexte
        context = f"""
PROFIL UTILISATEUR:
- Statut: {user_profile.get('statut', 'Non renseigné')}
- Secteur: {user_profile.get('secteur', 'Non renseigné')}
- Objectif: {user_profile.get('objectif', 'Non renseigné')}

RÉSULTATS ANALYSE:
- Score global: {score_global:.0%}
- Métiers recommandés: {', '.join([m['metier'] for m in metiers_cibles[:3]])}
- Compétences prioritaires à développer:
{self._format_competences(competences_faibles[:5])}
"""
        
        system_prompt = """Tu es un conseiller carrière spécialisé en Data Science et Intelligence Artificielle.
Tu dois générer un plan de progression CONCRET et ACTIONNABLE pour aider l'utilisateur à atteindre son objectif professionnel.

FORMAT ATTENDU:
1. Diagnostic synthétique (2 phrases max)
2. Priorités de développement (3-4 compétences clés)
3. Plan d'action sur 6 mois (étapes concrètes)
4. Ressources recommandées (formations, certifications)

STYLE: Professionnel, encourageant, concret."""

        user_prompt = f"""Génère un plan de progression personnalisé basé sur ces informations:

{context}

Plan de progression:"""

        cache_key = self._get_cache_key(str(analysis_result), "progression_plan")
        plan = self._call_openai(system_prompt, user_prompt, cache_key)
        
        return plan if plan else self._generate_fallback_plan(analysis_result)
    
    def generate_executive_summary(self, analysis_result: Dict, user_profile: Dict) -> str:
        """
        EF4.3: Génère une synthèse executive du profil
        
        Style: Concis, professionnel, orienté recruteur
        """
        if not self.client:
            return self._generate_fallback_summary(analysis_result, user_profile)
        
        logger.info("Génération de la synthèse executive...")
        
        metiers_top3 = analysis_result.get('metiers_recommandes', [])[:3]
        score_global = analysis_result.get('score_global', 0)
        block_scores = analysis_result.get('block_scores', {})
        
        # Identification des points forts
        top_blocks = sorted(
            block_scores.items(), 
            key=lambda x: x[1]['score'], 
            reverse=True
        )[:3]
        
        context = f"""
PROFIL: {user_profile.get('statut', '')} - {user_profile.get('secteur', '')}
SCORE GLOBAL: {score_global:.0%}

BLOCS LES PLUS FORTS:
{self._format_blocks(top_blocks)}

MÉTIERS CIBLES:
{', '.join([m['metier'] for m in metiers_top3])}
"""
        
        system_prompt = """Tu es un rédacteur de profils professionnels pour le secteur Data/IA.
Génère une synthèse EXECUTIVE (style LinkedIn premium) en 3-4 phrases maximum.

STRUCTURE:
- Phrase 1: Positionnement professionnel + compétences clés
- Phrase 2: Domaines d'expertise / points forts
- Phrase 3: Orientation / ambitions

STYLE: Impactant, concis, orienté valeur ajoutée."""

        user_prompt = f"""Rédige une synthèse executive pour ce profil:

{context}

Synthèse:"""

        cache_key = self._get_cache_key(str(analysis_result), "executive_summary")
        summary = self._call_openai(system_prompt, user_prompt, cache_key)
        
        return summary if summary else self._generate_fallback_summary(analysis_result, user_profile)
    
    # === FALLBACKS (si GenAI indisponible) ===
    
    def _generate_fallback_plan(self, analysis_result: Dict) -> str:
        """Plan générique si GenAI indisponible"""
        competences = analysis_result.get('competences_a_developper', [])[:3]
        
        plan = "📋 PLAN DE PROGRESSION (Version Standard)\n\n"
        plan += "Compétences prioritaires à développer:\n"
        
        for i, comp in enumerate(competences, 1):
            plan += f"{i}. {comp['competence']} (Bloc: {comp['bloc']})\n"
        
        plan += "\n💡 Recommandation: Concentrez-vous sur ces compétences pour améliorer votre score global."
        
        return plan
    
    def _generate_fallback_summary(self, analysis_result: Dict, user_profile: Dict) -> str:
        """Synthèse générique si GenAI indisponible"""
        metiers = analysis_result.get('metiers_recommandes', [])[:2]
        score = analysis_result.get('score_global', 0)
        
        summary = f"Profil {user_profile.get('statut', 'professionnel')} avec un score de couverture de {score:.0%}. "
        
        if metiers:
            summary += f"Orienté vers les métiers: {', '.join([m['metier'] for m in metiers])}."
        
        return summary
    
    # === HELPERS ===
    
    def _format_competences(self, competences: list) -> str:
        """Formate liste de compétences pour prompt"""
        return "\n".join([
            f"  • {c['competence']} ({c['bloc']}) - Priorité: {c['priorite']}"
            for c in competences
        ])
    
    def _format_blocks(self, blocks: list) -> str:
        """Formate blocs pour prompt"""
        return "\n".join([
            f"  • {name}: {data['score']:.0%}"
            for name, data in blocks
        ])


# === TESTS ===
if __name__ == "__main__":
    service = GenAIService()
    
    # Test enrichissement
    test_text = "Python data"
    enriched = service.enrich_user_input(test_text)
    print(f"Original: {test_text}")
    print(f"Enrichi: {enriched}")
