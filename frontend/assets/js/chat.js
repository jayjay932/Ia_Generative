/**
 * Gestion du chat conversationnel RAG avec analyse de profil
 * Version intégrée avec ProfileAwareChat
 */

let chatContext = null;
let messageHistory = [];
let currentMode = 'conversational'; // conversational, recommendation, explanation
let sessionId = null;
let isLoading = false;

/**
 * Initialisation
 */
document.addEventListener('DOMContentLoaded', () => {
    console.log('💬 Initialisation du chat avec analyse de profil');
    
    // Récupération du session_id
    initializeSession();
    
    // Chargement du contexte d'analyse
    loadChatContext();
    
    // Chargement du profil utilisateur
    loadUserProfile();
    
    // Chargement des suggestions intelligentes
    loadSmartSuggestions();
    
    // Event listeners
    setupChatListeners();
    
    // Message de bienvenue
    showWelcomeMessage();
});

/**
 * Initialisation de la session
 */
function initializeSession() {
    // Priorité 1: URL parameter
    const urlParams = new URLSearchParams(window.location.search);
    sessionId = urlParams.get('session_id');
    
    // Priorité 2: localStorage
    if (!sessionId) {
        sessionId = localStorage.getItem('aisca_session_id');
    }
    
    // Priorité 3: Storage.load (votre système existant)
    if (!sessionId) {
        const results = Storage.load('aisca_analysis_result');
        if (results && results.session_id) {
            sessionId = results.session_id;
        }
    }
    
    if (!sessionId) {
        console.warn('⚠️  Aucune session trouvée');
        showNoSessionWarning();
        return false;
    }
    
    console.log('✅ Session ID:', sessionId);
    return true;
}

/**
 * Affiche un avertissement si pas de session
 */
function showNoSessionWarning() {
    const container = document.getElementById('chatMessages');
    if (container) {
        container.innerHTML = `
            <div class="chat-message assistant-message" style="background: #fff3cd; border-left: 4px solid #ffc107;">
                <div class="message-avatar">⚠️</div>
                <div class="message-content">
                    <strong>Aucune session active</strong><br><br>
                    Pour utiliser le chat intelligent avec analyse de votre profil, 
                    veuillez d'abord compléter le questionnaire.<br><br>
                    <a href="/" style="color: #667eea; font-weight: 600;">→ Retour au questionnaire</a>
                </div>
            </div>
        `;
    }
    
    // Désactivation de l'input
    const input = document.getElementById('messageInput');
    const sendBtn = document.getElementById('sendBtn');
    if (input) input.disabled = true;
    if (sendBtn) sendBtn.disabled = true;
}

/**
 * Charge le contexte d'analyse pour le RAG
 */
function loadChatContext() {
    const results = Storage.load('aisca_analysis_result');
    
    if (results && results.analysis) {
        chatContext = {
            score_global: results.analysis.score_global,
            metiers_recommandes: results.analysis.metiers_recommandes,
            block_scores: results.analysis.block_scores,
            competences_a_developper: results.analysis.competences_a_developper,
            // ✅ AJOUT: Récupération du plan de progression déjà généré
            plan_progression: results.genai_outputs?.plan_progression,
            executive_summary: results.genai_outputs?.executive_summary
        };
        
        console.log('✅ Contexte chat chargé:', chatContext);
    } else {
        console.warn('⚠️  Aucun contexte d\'analyse disponible');
    }
}

/**
 * Charge le profil utilisateur (nouveau)
 */
async function loadUserProfile() {
    if (!sessionId) return;
    
    try {
        const response = await fetch(`/api/chat/profile-summary?session_id=${sessionId}`);
        const data = await response.json();
        
        if (data.success) {
            displayUserProfile(data.profile);
        } else {
            console.warn('Profil non disponible:', data.message);
        }
    } catch (error) {
        console.error('Erreur chargement profil:', error);
    }
}

/**
 * Affiche le profil utilisateur (si vous avez un panneau latéral)
 */
function displayUserProfile(profile) {
    console.log('📊 Profil chargé:', profile);
    
    // Si vous avez un élément pour afficher le profil
    const profileContainer = document.getElementById('profileSummary');
    if (profileContainer) {
        profileContainer.innerHTML = `
            <div class="profile-card">
                <h3>📊 Votre Profil</h3>
                <div class="score-display">
                    <div class="score-circle" style="--score: ${profile.score_global}">
                        <span>${(profile.score_global * 100).toFixed(0)}%</span>
                    </div>
                </div>
                <div class="profile-info">
                    <strong>Métiers recommandés:</strong>
                    <ul>
                        ${profile.metiers_top3.map(m => `<li>${m}</li>`).join('')}
                    </ul>
                </div>
            </div>
        `;
    }
}

/**
 * Charge les suggestions intelligentes personnalisées
 */
async function loadSmartSuggestions() {
    if (!sessionId) return;
    
    try {
        const response = await fetch(`/api/chat/suggestions?session_id=${sessionId}`);
        const data = await response.json();
        
        if (data.success && data.suggestions) {
            displaySuggestions(data.suggestions);
        }
    } catch (error) {
        console.error('Erreur chargement suggestions:', error);
    }
}

/**
 * Affiche les suggestions de questions
 */
function displaySuggestions(suggestions) {
    const container = document.getElementById('suggestionButtons');
    if (!container) return;
    
    container.innerHTML = suggestions.map(suggestion => 
        `<button class="suggestion-btn" onclick="sendSuggestion('${escapeQuotes(suggestion)}')">
            ${suggestion}
        </button>`
    ).join('');
}

/**
 * Message de bienvenue et affichage du plan de progression
 */
function showWelcomeMessage() {
    if (!sessionId || !chatContext) return;
    
    // ✅ OPTION 1: Affichage du plan de progression déjà généré
    if (chatContext.plan_progression) {
        addAssistantMessage(
            `Voici l'analyse complète de votre profil :\n\n` +
            `${chatContext.plan_progression}\n\n` +
            `---\n\n` +
            `💬 Vous avez des questions ? Je suis là pour vous aider !`
        );
        return;
    }
    
    // ✅ OPTION 2: Si pas de plan, génération automatique
    addAssistantMessage(
        `**Bonjour ! 👋**\n\n` +
        `J'ai chargé votre profil (score: ${(chatContext.score_global * 100).toFixed(0)}%).\n\n` +
        `Laissez-moi vous présenter une analyse complète...`
    );
    
    setTimeout(() => {
        generateAutomaticAnalysis();
    }, 1000);
}

/**
 * Génère automatiquement une analyse complète du profil
 */
async function generateAutomaticAnalysis() {
    if (!sessionId) return;
    
    console.log('🔍 Génération automatique de l\'analyse du profil...');
    
    // Message de chargement
    const loaderId = showLoadingMessage();
    setLoadingState(true);
    
    try {
        // ✅ Envoi d'une requête automatique pour l'analyse
        const response = await fetch('/api/chat/message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: sessionId,
                message: "Fais-moi une analyse complète et détaillée de mon profil avec mes scores par bloc, mes métiers recommandés, mes compétences à développer en priorité, et donne-moi un plan d'action concret.",
                response_mode: 'recommendation' // Mode recommandation pour analyse structurée
            })
        });
        
        if (!response.ok) {
            throw new Error(`Erreur HTTP: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Suppression du loader
        removeLoadingMessage(loaderId);
        
        if (data.success) {
            // Affichage de l'analyse complète
            addAssistantMessage(data.data.response);
            
            // Affichage du contexte profil
            if (data.data.profile_summary) {
                displayProfileContext(data.data.profile_summary);
            }
            
            // Message de suivi
            setTimeout(() => {
                addAssistantMessage(
                    `N'hésitez pas à me poser des questions pour approfondir certains points ! 😊`
                );
            }, 500);
            
            // Sauvegarde dans l'historique
            messageHistory.push({
                role: 'assistant',
                content: data.data.response,
                timestamp: new Date().toISOString(),
                auto_generated: true
            });
            
            saveChatHistory();
        } else {
            addAssistantMessage(
                `❌ Erreur lors de l'analyse automatique. Vous pouvez me poser des questions directement !`,
                true
            );
        }
        
    } catch (error) {
        console.error('Erreur analyse automatique:', error);
        removeLoadingMessage(loaderId);
        
        // Fallback : message basique avec les infos disponibles
        addAssistantMessage(
            `Je rencontre une difficulté technique pour générer l'analyse complète.\n\n` +
            `Voici ce que je peux vous dire :\n` +
            `• Score global : ${(chatContext.score_global * 100).toFixed(0)}%\n` +
            `• Métiers recommandés : ${chatContext.metiers_recommandes.map(m => m.metier).join(', ')}\n\n` +
            `Posez-moi vos questions pour en savoir plus !`
        );
    } finally {
        setLoadingState(false);
    }
}

/**
 * Configuration des event listeners
 */
function setupChatListeners() {
    const form = document.getElementById('chatForm');
    const input = document.getElementById('messageInput');
    
    if (form) {
        form.addEventListener('submit', handleChatSubmit);
    }
    
    if (input) {
        input.focus();
        
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                form.dispatchEvent(new Event('submit'));
            }
        });
    }
    
    // Sélecteur de mode (si vous l'avez dans votre HTML)
    document.querySelectorAll('.mode-selector button').forEach(btn => {
        btn.addEventListener('click', function() {
            document.querySelectorAll('.mode-selector button').forEach(b => 
                b.classList.remove('active')
            );
            this.classList.add('active');
            currentMode = this.dataset.mode;
            console.log('Mode changé:', currentMode);
        });
    });
}

/**
 * Gestion de la soumission du message
 */
async function handleChatSubmit(event) {
    event.preventDefault();
    
    if (!sessionId) {
        UI.showToast('Veuillez d\'abord compléter le questionnaire', 'error');
        return;
    }
    
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message || isLoading) return;
    
    // Affichage du message utilisateur
    addUserMessage(message);
    
    // Nettoyage de l'input
    input.value = '';
    input.focus();
    
    // Ajout à l'historique
    messageHistory.push({
        role: 'user',
        content: message,
        timestamp: new Date().toISOString()
    });
    
    // État de chargement
    setLoadingState(true);
    const loaderId = showLoadingMessage();
    
    try {
        // ✅ CORRECTION: Appel à la nouvelle route avec session_id
        const response = await fetch('/api/chat/message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: sessionId,
                message: message,
                response_mode: currentMode
            })
        });
        
        if (!response.ok) {
            throw new Error(`Erreur HTTP: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Suppression du loader
        removeLoadingMessage(loaderId);
        
        if (data.success) {
            // Affichage de la réponse
            addAssistantMessage(data.data.response);
            
            // Affichage du contexte profil (optionnel)
            if (data.data.profile_summary) {
                displayProfileContext(data.data.profile_summary);
            }
            
            // Ajout à l'historique
            messageHistory.push({
                role: 'assistant',
                content: data.data.response,
                timestamp: new Date().toISOString()
            });
            
            // Sauvegarde de l'historique
            saveChatHistory();
        } else {
            addAssistantMessage(
                `❌ Erreur: ${data.error || 'Une erreur est survenue'}`,
                true
            );
        }
        
    } catch (error) {
        console.error('Erreur chat:', error);
        removeLoadingMessage(loaderId);
        addAssistantMessage(
            `❌ Désolé, une erreur est survenue: ${error.message}\n\nVeuillez réessayer.`,
            true
        );
    } finally {
        setLoadingState(false);
    }
}

/**
 * Affiche le contexte du profil (optionnel)
 */
function displayProfileContext(profileSummary) {
    const container = document.getElementById('chatMessages');
    
    const contextDiv = document.createElement('div');
    contextDiv.className = 'profile-context-box fade-in';
    contextDiv.innerHTML = `
        <div style="font-size: 0.85rem; padding: 10px; background: #e7f3ff; border-left: 3px solid #667eea; border-radius: 4px; margin: 10px 0;">
            <strong>📊 Contexte de votre profil:</strong><br>
            Score global: ${(profileSummary.score_global * 100).toFixed(0)}% | 
            Points forts: ${profileSummary.points_forts.join(', ') || 'N/A'}
        </div>
    `;
    
    container.appendChild(contextDiv);
    scrollToBottom();
}

/**
 * Ajoute un message utilisateur au chat
 */
function addUserMessage(text) {
    const container = document.getElementById('chatMessages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'chat-message user-message fade-in';
    messageDiv.innerHTML = `
        <div class="message-content">
            ${escapeHtml(text)}
        </div>
        <div class="message-avatar">👤</div>
    `;
    
    container.appendChild(messageDiv);
    scrollToBottom();
}

/**
 * Ajoute un message assistant au chat
 */
function addAssistantMessage(text, isError = false) {
    const container = document.getElementById('chatMessages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'chat-message assistant-message fade-in';
    
    if (isError) {
        messageDiv.style.backgroundColor = '#FFF3E0';
        messageDiv.style.borderLeft = '4px solid var(--warning-color)';
    }
    
    messageDiv.innerHTML = `
        <div class="message-content">
            ${formatMessage(text)}
        </div>
    `;
    
    container.appendChild(messageDiv);
    scrollToBottom();
}

/**
 * Affiche un message de chargement
 */
function showLoadingMessage() {
    const container = document.getElementById('chatMessages');
    const loaderId = 'loader-' + Date.now();
    
    const loaderDiv = document.createElement('div');
    loaderDiv.id = loaderId;
    loaderDiv.className = 'chat-message assistant-message fade-in';
    loaderDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div style="color: #667eea;">
                ✨ Analyse de votre profil en cours...
            </div>
        </div>
    `;
    
    container.appendChild(loaderDiv);
    scrollToBottom();
    
    return loaderId;
}

/**
 * Supprime le message de chargement
 */
function removeLoadingMessage(loaderId) {
    const loader = document.getElementById(loaderId);
    if (loader) {
        loader.remove();
    }
}

/**
 * Gestion de l'état de chargement
 */
function setLoadingState(loading) {
    isLoading = loading;
    
    const sendBtn = document.getElementById('sendBtn');
    const input = document.getElementById('messageInput');
    
    if (sendBtn) {
        sendBtn.disabled = loading;
        sendBtn.innerHTML = loading ? '⏳ ...' : '➤ Envoyer';
    }
    
    if (input) {
        input.disabled = loading;
    }
}

/**
 * Formate le message (markdown basique)
 */
function formatMessage(text) {
    // Échappement HTML
    text = escapeHtml(text);
    
    // Conversion basique markdown
    text = text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/\n\n/g, '<br><br>')
        .replace(/\n/g, '<br>')
        .replace(/^• (.*?)(?=<br>|$)/gm, '<li>$1</li>')
        .replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>');
    
    return text;
}

/**
 * Échappement HTML
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Échappement des guillemets pour les attributs HTML
 */
function escapeQuotes(text) {
    return text.replace(/'/g, "\\'").replace(/"/g, '&quot;');
}

/**
 * Scroll vers le bas du chat
 */
function scrollToBottom() {
    const container = document.getElementById('chatMessages');
    if (container) {
        setTimeout(() => {
            container.scrollTop = container.scrollHeight;
        }, 100);
    }
}

/**
 * Envoie une suggestion (bouton de question prédéfinie)
 */
function sendSuggestion(text) {
    const input = document.getElementById('messageInput');
    if (input) {
        input.value = text;
        document.getElementById('chatForm').dispatchEvent(new Event('submit'));
    }
}

/**
 * Efface la conversation
 */
function clearChat() {
    if (!confirm('Êtes-vous sûr de vouloir effacer la conversation ?')) {
        return;
    }
    
    const container = document.getElementById('chatMessages');
    if (container) {
        container.innerHTML = '';
        showWelcomeMessage();
    }
    
    messageHistory = [];
    Storage.remove('aisca_chat_history');
    
    if (window.UI && UI.showToast) {
        UI.showToast('Conversation effacée', 'success');
    }
}

/**
 * Sauvegarde l'historique du chat
 */
function saveChatHistory() {
    Storage.save('aisca_chat_history', messageHistory);
}

/**
 * Restaure l'historique du chat (optionnel)
 */
function restoreChatHistory() {
    const history = Storage.load('aisca_chat_history');
    
    if (!history || history.length === 0) return;
    
    console.log('📂 Restauration de l\'historique du chat');
    
    history.forEach(msg => {
        if (msg.role === 'user') {
            addUserMessage(msg.content);
        } else {
            addAssistantMessage(msg.content);
        }
    });
    
    messageHistory = history;
}

// Export des fonctions pour utilisation inline
window.sendSuggestion = sendSuggestion;
window.clearChat = clearChat;