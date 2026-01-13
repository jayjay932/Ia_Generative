/**
 * AISCA DataCareer - Client API et utilitaires globaux
 */

// ✅ Configuration (corrigée)
// - fonctionne en local (127.0.0.1), en réseau (172.x.x.x), et en prod
// - évite le bug "localhost" quand on ouvre depuis un autre appareil
const API_BASE_URL = `${window.location.origin}/api`;

// Génération d'un ID de session unique
function generateSessionId() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
    const r = (Math.random() * 16) | 0;
    const v = c === 'x' ? r : ((r & 0x3) | 0x8);
    return v.toString(16);
  });
}

// Session ID persistante (localStorage)
let SESSION_ID = localStorage.getItem('aisca_session_id');
if (!SESSION_ID) {
  SESSION_ID = generateSessionId();
  localStorage.setItem('aisca_session_id', SESSION_ID);
}

console.log('Session ID:', SESSION_ID);
console.log('API Base URL:', API_BASE_URL);

/**
 * API Client
 */
const API = {
  /**
   * Récupère la configuration (statuts, secteurs, outils...)
   */
  async getConfig() {
    try {
      const response = await fetch(`${API_BASE_URL}/config`);
      if (!response.ok) throw new Error('Erreur réseau');
      return await response.json();
    } catch (error) {
      console.error('Erreur getConfig:', error);
      throw error;
    }
  },

  /**
   * Envoie le profil utilisateur pour analyse
   */
  async analyzeProfile(profileData) {
    try {
      const response = await fetch(`${API_BASE_URL}/analyze`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          session_id: SESSION_ID,
          ...profileData,
        }),
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.error || "Erreur lors de l'analyse");
      }

      return await response.json();
    } catch (error) {
      console.error('Erreur analyzeProfile:', error);
      throw error;
    }
  },

  /**
   * Envoie un message au chat RAG
   */
  async sendChatMessage(message, context = {}) {
    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          session_id: SESSION_ID,
          message: message,
          context: context,
        }),
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.error || 'Erreur chat');
      }

      return await response.json();
    } catch (error) {
      console.error('Erreur sendChatMessage:', error);
      throw error;
    }
  },

  /**
   * Récupère les données d'une session
   */
  async getSession(sessionId = SESSION_ID) {
    try {
      const response = await fetch(`${API_BASE_URL}/session/${sessionId}`);
      if (!response.ok) return null;
      return await response.json();
    } catch (error) {
      console.error('Erreur getSession:', error);
      return null;
    }
  },

  /**
   * Vérifie la santé de l'API
   */
  async healthCheck() {
    try {
      const response = await fetch(`${API_BASE_URL}/health`, { cache: 'no-store' });
      return response.ok;
    } catch (error) {
      return false;
    }
  },
};

/**
 * Utilitaires UI
 */
const UI = {
  /**
   * Affiche/cache le loading overlay
   */
  setLoading(show, message = 'Chargement...') {
    const overlay = document.getElementById('loadingOverlay');
    const loadingText = overlay?.querySelector('.loading-text');

    if (overlay) {
      if (show) {
        overlay.classList.remove('hidden');
        if (loadingText) loadingText.textContent = message;
      } else {
        overlay.classList.add('hidden');
      }
    }
  },

  /**
   * Affiche une notification toast
   */
  showToast(message, type = 'info') {
    // Simple alert pour le moment (peut être amélioré avec une lib)
    const styles = {
      success: '✅',
      error: '❌',
      warning: '⚠️',
      info: 'ℹ️',
    };

    alert(`${styles[type] || styles.info} ${message}`);
  },

  /**
   * Smooth scroll vers un élément
   */
  scrollTo(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  },

  /**
   * Valide un email
   */
  isValidEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
  },

  /**
   * Format nombre avec séparateurs
   */
  formatNumber(num) {
    return new Intl.NumberFormat('fr-FR').format(num);
  },

  /**
   * Format pourcentage
   */
  formatPercent(value) {
    return `${Math.round(value * 100)}%`;
  },

  /**
   * Copie dans le presse-papier
   */
  async copyToClipboard(text) {
    try {
      await navigator.clipboard.writeText(text);
      this.showToast('Copié dans le presse-papier', 'success');
    } catch (error) {
      console.error('Erreur copie:', error);
      this.showToast('Erreur lors de la copie', 'error');
    }
  },

  /**
   * Télécharge un fichier JSON
   */
  downloadJSON(data, filename = 'data.json') {
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  },
};

/**
 * Storage Manager (localStorage)
 */
const Storage = {
  /**
   * Sauvegarde des données
   */
  save(key, data) {
    try {
      localStorage.setItem(key, JSON.stringify(data));
      return true;
    } catch (error) {
      console.error('Erreur Storage.save:', error);
      return false;
    }
  },

  /**
   * Récupération des données
   */
  load(key) {
    try {
      const data = localStorage.getItem(key);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      console.error('Erreur Storage.load:', error);
      return null;
    }
  },

  /**
   * Suppression
   */
  remove(key) {
    localStorage.removeItem(key);
  },

  /**
   * Nettoyage complet
   */
  clear() {
    localStorage.clear();
  },
};

/**
 * Vérification de l'API au chargement
 */
document.addEventListener('DOMContentLoaded', async () => {
  console.log('🚀 AISCA DataCareer initialisé');

  // Vérification santé API
  const isHealthy = await API.healthCheck();
  if (!isHealthy) {
    console.warn('⚠️  API non disponible');
    UI.showToast('Impossible de se connecter au serveur', 'error');
  } else {
    console.log('✅ API disponible');
  }
});

/**
 * Gestion des erreurs globales
 */
window.addEventListener('error', (event) => {
  console.error('Erreur globale:', event.error);
});

window.addEventListener('unhandledrejection', (event) => {
  console.error('Promise non gérée:', event.reason);
});

// Export pour utilisation dans d'autres scripts
window.AISCA = {
  API,
  UI,
  Storage,
  SESSION_ID,
};
