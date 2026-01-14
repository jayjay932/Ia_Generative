"""
API Flask AISCA-DataCareer
Routes principales pour le système de recommandation
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import logging
import json
from pathlib import Path
from datetime import datetime

from backend.config import CORS_ORIGINS, LOG_FORMAT, USERS_DIR
from backend.services.rag_profile_aware import ProfileAwareChat
from backend.services.nlp_engine import NLPEngine
from backend.services.genai_service import GenAIService
from backend.utils.validators import validate_user_input
from backend.utils.session_manager import SessionManager


print("✓ Import ProfileAwareChat réussi")



# Configuration logging
logging.basicConfig(format=LOG_FORMAT, level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialisation Flask
app = Flask(__name__, 
            static_folder='../frontend',
            static_url_path='')
CORS(app, origins=CORS_ORIGINS)

# Initialisation services
try:
    nlp_engine = NLPEngine()
    genai_service = GenAIService()
    session_manager = SessionManager()
    
    # NOUVEAU: Service de chat avec analyse de profil
    from backend.config import OPENAI_API_KEY
    profile_chat = ProfileAwareChat(
        openai_api_key=OPENAI_API_KEY,
        nlp_engine=nlp_engine
    )
    
    logger.info("✓ Services initialisés avec succès")
except Exception as e:
    logger.error(f"❌ Erreur initialisation services: {e}")
    raise

# === ROUTES FRONTEND ===

@app.route('/')
def index():
    """Page d'accueil - Questionnaire de profilage"""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/chat')
def chat():
    """Page chat conversationnel RAG"""
    return send_from_directory(app.static_folder, 'chat.html')

@app.route('/results')
def results():
    """Page résultats et recommandations"""
    return send_from_directory(app.static_folder, 'results.html')


# === API ROUTES ===

@app.route('/api/health', methods=['GET'])
def health_check():
    """Vérification santé de l'API"""
    return jsonify({
        "status": "ok",
        "services": {
            "nlp_engine": "active",
            "genai": "active" if genai_service.client else "disabled",
            "cache": "enabled"
        },
        "timestamp": datetime.now().isoformat()
    })


@app.route('/api/config', methods=['GET'])
def get_config():
    """Retourne la configuration frontend (statuts, secteurs, outils...)"""
    from backend.config import STATUTS, SECTEURS, OBJECTIFS, OUTILS_EVALUATION
    
    return jsonify({
        "statuts": STATUTS,
        "secteurs": SECTEURS,
        "objectifs": OBJECTIFS,
        "outils": OUTILS_EVALUATION
    })


@app.route('/api/analyze', methods=['POST'])
def analyze_profile():
    """
    Analyse complète du profil utilisateur
    
    Body JSON:
    {
        "session_id": "uuid",
        "statut": "Étudiant...",
        "secteur": "Tech...",
        "objectif": "Me spécialiser...",
        "texte_libre": "J'ai de l'expérience en Python...",
        "outils_scores": {
            "Python": 4,
            "SQL": 3,
            ...
        }
    }
    """
    try:
        data = request.json
        logger.info(f"📥 Nouvelle demande d'analyse: session {data.get('session_id', 'N/A')}")
        
        # Validation des entrées
        is_valid, error_msg = validate_user_input(data)
        if not is_valid:
            logger.warning(f"Validation échouée: {error_msg}")
            return jsonify({"error": error_msg}), 400
        
        # Enrichissement texte (si nécessaire)
        texte_libre = data.get('texte_libre', '')
        if len(texte_libre.split()) < 5:
            logger.info("Enrichissement du texte utilisateur...")
            texte_enrichi = genai_service.enrich_user_input(texte_libre)
            data['texte_libre'] = texte_enrichi
        
        # Analyse NLP sémantique
        logger.info("🔍 Analyse sémantique en cours...")
        analysis_result = nlp_engine.analyze_user_profile({
            'texte_libre': data['texte_libre'],
            'outils_scores': data.get('outils_scores', {}),
            'statut': data.get('statut', ''),
            'secteur': data.get('secteur', ''),
            'objectif': data.get('objectif', '')
        })
        
        if "error" in analysis_result:
            return jsonify(analysis_result), 400
        
        # Génération contenu GenAI
        logger.info("✨ Génération des textes personnalisés...")
        
        user_profile = {
            'statut': data.get('statut'),
            'secteur': data.get('secteur'),
            'objectif': data.get('objectif')
        }
        
        progression_plan = genai_service.generate_progression_plan(
            analysis_result, 
            user_profile
        )
        
        executive_summary = genai_service.generate_executive_summary(
            analysis_result,
            user_profile
        )
        
        # Construction de la réponse complète
        response = {
        "session_id": data.get('session_id'),
        "statut": data.get('statut'), 
        "secteur": data.get('secteur'),  
        "objectif": data.get('objectif'),  
        "analysis": {
            "block_scores": analysis_result['block_scores'],
            "score_global": analysis_result['score_global'],
            "metiers_recommandes": analysis_result['metiers_recommandes'],
            "competences_a_developper": analysis_result['competences_a_developper']
        },
        "genai_outputs": {
            "plan_progression": progression_plan,
            "executive_summary": executive_summary
        },
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "texte_enrichi": data['texte_libre'] != texte_libre
            }
        }
        
        # Sauvegarde session
        session_manager.save_session(data.get('session_id'), response)
        
        logger.info(f"✓ Analyse terminée - Score global: {analysis_result['score_global']:.1%}")
        
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'analyse: {str(e)}", exc_info=True)
        return jsonify({
            "error": "Une erreur est survenue lors de l'analyse",
            "details": str(e)
        }), 500


@app.route('/api/chat/message', methods=['POST'])
def chat_with_profile():
    """
    Chat conversationnel avec analyse de profil préalable
    
    Body JSON:
    {
        "session_id": "uuid",
        "message": "Comment devenir Data Scientist ?",
        "response_mode": "conversational|recommendation|explanation"
    }
    """
    try:
        data = request.json
        message = data.get('message', '').strip()
        session_id = data.get('session_id')
        mode = data.get('response_mode', 'conversational')
        
        if not message:
            return jsonify({"error": "Message vide"}), 400
        
        if not session_id:
            return jsonify({"error": "Session ID requis"}), 400
        
        logger.info(f"💬 Chat - Session {session_id}: {message[:50]}...")
        
        # Récupération des résultats d'analyse depuis la session
        session_data = session_manager.load_session(session_id)
        
        if not session_data:
            return jsonify({
                "error": "Session non trouvée",
                "message": "Veuillez d'abord compléter le questionnaire",
                "redirect": "/"
            }), 404
        
        # Extraction des données nécessaires
        analysis_results = session_data.get('analysis', {})
        
        # Reconstruction du profil utilisateur
        # (à adapter selon ce que vous stockez dans la session)
        user_profile = {
            'statut': session_data.get('statut', 'N/A'),
            'secteur': session_data.get('secteur', 'N/A'),
            'objectif': session_data.get('objectif', 'N/A')
        }
        
        # Appel au service de chat avec analyse
        result = profile_chat.chat(
            user_message=message,
            analysis_results=analysis_results,
            user_profile=user_profile,
            mode=mode
        )
        
        logger.info(f"✓ Réponse générée (mode: {mode})")
        
        return jsonify({
            'success': True,
            'data': result
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur chat: {e}", exc_info=True)
        return jsonify({
            "error": "Erreur lors du traitement du message",
            "details": str(e)
        }), 500

@app.route('/api/session/<session_id>', methods=['GET'])
def get_session(session_id):
    """Récupère les données d'une session"""
    session_data = session_manager.load_session(session_id)
    
    if session_data:
        return jsonify(session_data), 200
    else:
        return jsonify({"error": "Session non trouvée"}), 404


@app.route('/api/metiers', methods=['GET'])
def get_metiers():
    """Liste tous les métiers disponibles dans le référentiel"""
    try:
        metiers = nlp_engine.metiers_data.to_dict('records') if nlp_engine.metiers_data is not None else []
        return jsonify({"metiers": metiers}), 200
    except Exception as e:
        logger.error(f"Erreur récupération métiers: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/competences', methods=['GET'])
def get_competences():
    """Liste toutes les compétences du référentiel"""
    try:
        competences = nlp_engine.competences_df.to_dict('records')
        return jsonify({"competences": competences}), 200
    except Exception as e:
        logger.error(f"Erreur récupération compétences: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/chat/profile-summary', methods=['GET'])
def get_profile_summary():
    """
    Récupère un résumé du profil analysé
    
    Query params: ?session_id=uuid
    """
    try:
        session_id = request.args.get('session_id')
        
        if not session_id:
            return jsonify({"error": "Session ID requis"}), 400
        
        session_data = session_manager.load_session(session_id)
        
        if not session_data:
            return jsonify({
                "success": False,
                "message": "Aucune analyse disponible"
            }), 404
        
        analysis = session_data.get('analysis', {})
        
        return jsonify({
            'success': True,
            'profile': {
                'score_global': analysis.get('score_global', 0),
                'block_scores': analysis.get('block_scores', {}),
                'metiers_top3': [
                    m['metier'] for m in analysis.get('metiers_recommandes', [])[:3]
                ],
                'competences_prioritaires': [
                    {
                        'competence': c['competence'],
                        'bloc': c.get('bloc', ''),
                        'priorite': c.get('priorite', 'MOYENNE')
                    }
                    for c in analysis.get('competences_a_developper', [])[:5]
                ],
                'points_forts': profile_chat._get_points_forts(analysis),
                'points_faibles': profile_chat._get_points_faibles(analysis)
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur récupération profil: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat/suggestions', methods=['GET'])
def get_smart_suggestions():
    """
    Génère des suggestions de questions personnalisées
    
    Query params: ?session_id=uuid
    """
    try:
        session_id = request.args.get('session_id')
        
        if not session_id:
            # Suggestions génériques
            return jsonify({
                'success': True,
                'suggestions': [
                    "Quelles sont les compétences essentielles pour un Data Scientist ?",
                    "Comment me former au Machine Learning ?",
                    "Quels métiers correspondent à mon profil ?",
                    "Quelle est la différence entre Data Engineer et Data Scientist ?"
                ]
            })
        
        session_data = session_manager.load_session(session_id)
        
        if not session_data:
            return jsonify({
                'success': True,
                'suggestions': [
                    "Complétez d'abord le questionnaire pour obtenir des suggestions personnalisées"
                ]
            })
        
        analysis = session_data.get('analysis', {})
        suggestions = profile_chat.get_smart_suggestions(analysis)
        
        return jsonify({
            'success': True,
            'suggestions': suggestions
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur suggestions: {e}")
        return jsonify({'error': str(e)}), 500

# === ERROR HANDLERS ===

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint non trouvé"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Erreur interne du serveur"}), 500


# === MAIN ===

if __name__ == '__main__':
    logger.info("🚀 Démarrage de l'application AISCA-DataCareer")
    logger.info("📍 Accès: http://localhost:5000")
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        threaded=True
    )
