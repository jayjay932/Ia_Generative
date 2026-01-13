"""
Cache Builder - Génération des embeddings SBERT
Exécuter ce script lors de la première installation
"""

import sys
import os
from pathlib import Path

# Ajouter le dossier backend au path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.nlp_engine import NLPEngine
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """
    Génère et sauvegarde le cache des embeddings
    """
    print("=" * 60)
    print("AISCA DataCareer - Cache Builder")
    print("=" * 60)
    print()
    
    try:
        logger.info("🚀 Initialisation du moteur NLP...")
        
        # Initialisation du moteur (génère automatiquement le cache)
        engine = NLPEngine()
        
        logger.info("✅ Cache des embeddings généré avec succès !")
        logger.info(f"📊 Compétences encodées: {len(engine.competences_df)}")
        
        if engine.metiers_data is not None:
            logger.info(f"💼 Métiers encodés: {len(engine.metiers_data)}")
        
        print()
        print("=" * 60)
        print("✅ Initialisation terminée - Vous pouvez lancer l'app")
        print("=" * 60)
        
        return 0
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de la génération du cache: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
