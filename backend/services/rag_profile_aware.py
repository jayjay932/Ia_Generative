"""
Service RAG Profile-Aware - Version simplifiée pour intégration
Compatible avec votre architecture existante
"""

import logging
from typing import Dict, List
from openai import OpenAI
from sentence_transformers import util

logger = logging.getLogger(__name__)


class ProfileAwareChat:
    """Service de chat qui analyse le profil avant de répondre"""
    
    def __init__(self, openai_api_key: str, nlp_engine):
        """
        Args:
            openai_api_key: Clé API OpenAI
            nlp_engine: Instance de votre NLPEngine existant
        """
        self.client = OpenAI(api_key=openai_api_key) if openai_api_key else None
        self.nlp_engine = nlp_engine
        logger.info("✓ ProfileAwareChat initialisé")
    
    def chat(
        self,
        user_message: str,
        analysis_results: Dict,
        user_profile: Dict,
        mode: str = "conversational"
    ) -> Dict:
        """
        Chat principal avec analyse de profil
        
        Args:
            user_message: Question de l'utilisateur
            analysis_results: Résultats de /api/analyze (scores, métiers, compétences)
            user_profile: Profil utilisateur (statut, secteur, objectif)
            mode: "conversational", "recommendation", ou "explanation"
        
        Returns:
            Dict avec réponse et métadonnées
        """
        logger.info(f"💬 Chat - Question: {user_message[:50]}...")
        
        # 1. Recherche sémantique des éléments pertinents
        semantic_results = self._semantic_search(user_message, top_k=5)
        
        # 2. Construction du contexte complet
        context = self._build_context(
            user_message=user_message,
            analysis_results=analysis_results,
            user_profile=user_profile,
            semantic_results=semantic_results
        )
        
        # 3. Génération de la réponse
        response_text = self._generate_response(context, mode)
        
        # 4. Résultat
        return {
            'response': response_text,
            'profile_summary': {
                'score_global': analysis_results.get('score_global', 0),
                'metiers_top3': [
                    m['metier'] for m in analysis_results.get('metiers_recommandes', [])[:3]
                ],
                'points_forts': self._get_points_forts(analysis_results),
                'points_faibles': self._get_points_faibles(analysis_results)
            },
            'semantic_results': semantic_results,
            'metadata': {
                'mode': mode,
                'num_results': len(semantic_results)
            }
        }
    
    def _semantic_search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Recherche sémantique dans le référentiel"""
        try:
            # Encodage de la question
            query_embedding = self.nlp_engine.model.encode(query, convert_to_tensor=True)
            
            # Recherche dans les compétences
            comp_results = []
            if self.nlp_engine.competences_embeddings is not None:
                cos_scores = util.cos_sim(query_embedding, self.nlp_engine.competences_embeddings)[0]
                
                # Top K résultats
                top_indices = cos_scores.argsort(descending=True)[:top_k]
                
                for idx in top_indices:
                    score = float(cos_scores[idx])
                    if score < 0.3:  # Seuil minimum
                        continue
                    
                    comp_row = self.nlp_engine.competences_df.iloc[idx]
                    comp_results.append({
                        'content': f"{comp_row['Competence']} - {comp_row.get('Description', '')}",
                        'score': score,
                        'bloc': comp_row.get('BlockID', ''),
                        'type': 'competence'
                    })
            
            return comp_results[:top_k]
            
        except Exception as e:
            logger.error(f"Erreur recherche sémantique: {e}")
            return []
    
    def _build_context(
        self,
        user_message: str,
        analysis_results: Dict,
        user_profile: Dict,
        semantic_results: List[Dict]
    ) -> str:
        """Construit le contexte complet pour le LLM"""
        
        # Extraction des données
        score_global = analysis_results.get('score_global', 0)
        block_scores_raw = analysis_results.get('block_scores', {})
        
        # ✅ CORRECTION: Extraction des scores selon la structure
        block_scores = {}
        for bloc_name, bloc_data in block_scores_raw.items():
            if isinstance(bloc_data, dict):
                # Structure: {'score': 0.35, ...}
                block_scores[bloc_name] = bloc_data.get('score', 0)
            else:
                # Structure simple: 0.35
                block_scores[bloc_name] = bloc_data
        
        metiers = analysis_results.get('metiers_recommandes', [])[:3]
        competences = analysis_results.get('competences_a_developper', [])[:5]
        
        # Construction du texte
        context = f"""ANALYSE DU PROFIL UTILISATEUR
{'=' * 70}

INFORMATIONS GÉNÉRALES:
• Statut: {user_profile.get('statut', 'N/A')}
• Secteur: {user_profile.get('secteur', 'N/A')}
• Objectif: {user_profile.get('objectif', 'N/A')}

SCORE GLOBAL: {score_global:.0%}

SCORES PAR BLOC:
"""
        # Tri des blocs par score
        sorted_blocks = sorted(block_scores.items(), key=lambda x: x[1], reverse=True)
        for bloc, score in sorted_blocks:
            emoji = "🟢" if score >= 0.6 else "🟡" if score >= 0.4 else "🔴"
            context += f"{emoji} {bloc}: {score:.0%}\n"
        
        context += f"\nMÉTIERS RECOMMANDÉS:\n"
        for i, metier in enumerate(metiers, 1):
            match_score = metier.get('match_score', metier.get('match', 0))
            context += f"{i}. {metier['metier']} (Match: {match_score:.0%})\n"
        
        context += f"\nCOMPÉTENCES PRIORITAIRES À DÉVELOPPER:\n"
        for i, comp in enumerate(competences, 1):
            context += f"{i}. {comp['competence']} ({comp.get('bloc', '')})\n"
        
        # Ajout des résultats sémantiques
        if semantic_results:
            context += f"\n{'=' * 70}\n"
            context += "RÉSULTATS DE RECHERCHE SÉMANTIQUE\n"
            context += f"{'=' * 70}\n\n"
            context += f"Question: {user_message}\n\n"
            context += "Éléments pertinents du référentiel:\n"
            
            for i, result in enumerate(semantic_results, 1):
                context += f"{i}. {result['content']}\n"
                context += f"   └─ Similarité: {result['score']:.0%} | Bloc: {result['bloc']}\n\n"
        
        return context
    
    def _generate_response(self, context: str, mode: str) -> str:
        """Génère la réponse avec le LLM"""
        
        if not self.client:
            return self._fallback_response(context)
        
        # System prompt selon le mode
        system_prompts = {
            "conversational": """Tu es un conseiller carrière expert en Data Science, bienveillant et pédagogue.

RÈGLES CRITIQUES:
1. ANALYSE D'ABORD le profil utilisateur complet (scores, métiers, compétences)
2. PERSONNALISE ta réponse en fonction de ses scores réels
3. BASE-TOI sur les résultats sémantiques fournis
4. CITE les sources (compétences, blocs, scores)
5. TON: Encourageant, concret, actionnable
6. NE PAS inventer de données non présentes dans le contexte

Réponds comme un coach qui connaît parfaitement le profil de son client.""",

            "recommendation": """Tu es un conseiller carrière spécialisé en recommandations professionnelles.

RÈGLES:
1. ANALYSE le profil (scores, points forts/faibles)
2. RECOMMANDE des actions concrètes et priorisées
3. JUSTIFIE chaque recommandation avec les scores
4. PROPOSE un plan d'action structuré
5. TON: Professionnel, directif, orienté résultats

Format attendu:
- Diagnostic
- Recommandations priorisées
- Plan d'action
- Prochaines étapes""",

            "explanation": """Tu es un formateur expert qui explique les concepts de manière pédagogique.

RÈGLES:
1. EXPLIQUE pourquoi ces résultats ont été obtenus
2. DÉTAILLE le lien entre compétences et métiers
3. CONTEXTUALISE les scores et recommandations
4. AIDE à comprendre le profil en profondeur
5. TON: Pédagogue, patient, clair

Focus sur le "pourquoi" plutôt que le "quoi"."""
        }
        
        system_prompt = system_prompts.get(mode, system_prompts["conversational"])
        
        user_prompt = f"""{context}

{'=' * 70}
QUESTION DE L'UTILISATEUR
{'=' * 70}

{context.split('Question: ')[-1] if 'Question:' in context else 'Question non trouvée'}

CONSIGNES:
Réponds en tenant compte de l'ANALYSE COMPLÈTE du profil ci-dessus.
Personnalise ta réponse selon les scores, métiers recommandés et compétences à développer.

Ta réponse:"""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=800,
                temperature=0.7
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Erreur OpenAI: {e}")
            return self._fallback_response(context)
    
    def _fallback_response(self, context: str) -> str:
        """Réponse de secours si LLM indisponible"""
        # Extraction basique du contexte
        lines = context.split('\n')
        score_line = [l for l in lines if 'SCORE GLOBAL:' in l]
        metiers_lines = [l for l in lines if l.strip().startswith(('1.', '2.', '3.')) and 'Match:' in l]
        
        response = "**Analyse de votre profil:**\n\n"
        
        if score_line:
            response += score_line[0] + "\n\n"
        
        if metiers_lines:
            response += "**Métiers recommandés:**\n"
            response += "\n".join(metiers_lines[:3])
        
        response += "\n\n_Le service GenAI est actuellement indisponible. Réponse basique générée._"
        
        return response
    
    def _get_points_forts(self, analysis_results: Dict) -> List[str]:
        """Identifie les points forts (scores > 60%)"""
        block_scores_raw = analysis_results.get('block_scores', {})
        
        points_forts = []
        for bloc, data in block_scores_raw.items():
            score = data.get('score', 0) if isinstance(data, dict) else data
            if score >= 0.6:
                points_forts.append(bloc)
        
        return points_forts
    
    def _get_points_faibles(self, analysis_results: Dict) -> List[str]:
        """Identifie les points faibles (scores < 40%)"""
        block_scores_raw = analysis_results.get('block_scores', {})
        
        points_faibles = []
        for bloc, data in block_scores_raw.items():
            score = data.get('score', 0) if isinstance(data, dict) else data
            if score < 0.4:
                points_faibles.append(bloc)
        
        return points_faibles
    
    def get_smart_suggestions(self, analysis_results: Dict) -> List[str]:
        """Génère des suggestions de questions personnalisées"""
        suggestions = []
        
        score_global = analysis_results.get('score_global', 0)
        block_scores_raw = analysis_results.get('block_scores', {})
        
        # Extraction des scores
        block_scores = {}
        for bloc, data in block_scores_raw.items():
            score = data.get('score', 0) if isinstance(data, dict) else data
            block_scores[bloc] = score
        
        metiers = analysis_results.get('metiers_recommandes', [])
        competences = analysis_results.get('competences_a_developper', [])
        
        # Suggestion basée sur score
        if score_global < 0.5:
            suggestions.append("Comment améliorer rapidement mon score global ?")
        
        # Suggestion basée sur points faibles
        points_faibles = [bloc for bloc, score in block_scores.items() if score < 0.4]
        if points_faibles:
            suggestions.append(f"Quelles compétences développer en {points_faibles[0]} ?")
        
        # Suggestion basée sur métiers
        if metiers:
            metier_top = metiers[0]['metier']
            suggestions.append(f"Quel parcours pour devenir {metier_top} ?")
        
        # Suggestion basée sur compétences prioritaires
        if competences:
            comp_top = competences[0]['competence']
            suggestions.append(f"Comment me former à {comp_top} ?")
        
        # Suggestion générale
        suggestions.append("Quel plan d'action sur 6 mois me recommandes-tu ?")
        
        return suggestions[:5]