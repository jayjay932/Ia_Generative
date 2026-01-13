#!/usr/bin/env python3
"""
Script d'installation automatique AISCA DataCareer
Vérifie les dépendances et configure l'environnement
"""

import subprocess
import sys
import os
from pathlib import Path

def print_banner():
    """Affiche la bannière"""
    print("=" * 70)
    print("🚀 AISCA DataCareer - Installation Automatique")
    print("=" * 70)
    print()

def check_python_version():
    """Vérifie la version Python"""
    print("🔍 Vérification de la version Python...")
    version = sys.version_info
    
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"❌ Python {version.major}.{version.minor} détecté")
        print("   Python 3.10+ est requis")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} - OK")
    return True

def install_dependencies():
    """Installe les dépendances pip"""
    print("\n📦 Installation des dépendances...")
    
    try:
        subprocess.check_call([
            sys.executable, 
            "-m", 
            "pip", 
            "install", 
            "-r", 
            "requirements.txt",
            "--quiet"
        ])
        print("✅ Dépendances installées avec succès")
        return True
    except subprocess.CalledProcessError:
        print("❌ Erreur lors de l'installation des dépendances")
        return False

def setup_env_file():
    """Crée le fichier .env si nécessaire"""
    print("\n⚙️  Configuration de l'environnement...")
    
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        print("✅ Fichier .env déjà existant")
        return True
    
    if not env_example.exists():
        print("❌ Fichier .env.example introuvable")
        return False
    
    # Copie du template
    with open(env_example, 'r') as f:
        content = f.read()
    
    with open(env_file, 'w') as f:
        f.write(content)
    
    print("✅ Fichier .env créé depuis le template")
    print("⚠️  N'oubliez pas d'ajouter votre OPENAI_API_KEY dans .env")
    return True

def build_cache():
    """Génère le cache des embeddings"""
    print("\n🔄 Génération du cache des embeddings...")
    print("   (Cela peut prendre quelques minutes...)")
    
    try:
        subprocess.check_call([
            sys.executable,
            "backend/services/cache_builder.py"
        ])
        print("✅ Cache généré avec succès")
        return True
    except subprocess.CalledProcessError:
        print("❌ Erreur lors de la génération du cache")
        return False

def print_success():
    """Affiche le message de succès"""
    print("\n" + "=" * 70)
    print("✅ Installation terminée avec succès !")
    print("=" * 70)
    print("\n📝 Prochaines étapes :")
    print("   1. Éditez le fichier .env et ajoutez votre OPENAI_API_KEY")
    print("   2. Lancez l'application : python backend/app.py")
    print("   3. Ouvrez votre navigateur : http://localhost:5000")
    print("\n💡 Besoin d'aide ? Consultez le README.md")
    print()

def main():
    """Point d'entrée principal"""
    os.chdir(Path(__file__).parent)
    
    print_banner()
    
    # Vérifications et installation
    steps = [
        ("Version Python", check_python_version),
        ("Dépendances", install_dependencies),
        ("Environnement", setup_env_file),
        ("Cache embeddings", build_cache)
    ]
    
    for step_name, step_func in steps:
        if not step_func():
            print(f"\n❌ Erreur lors de l'étape: {step_name}")
            print("   Consultez la documentation pour plus d'informations")
            return 1
    
    print_success()
    return 0

if __name__ == "__main__":
    sys.exit(main())
