/**
 * Gestion du chat conversationnel RAG
 */

let chatContext = null;
let messageHistory = [];

/**
 * Initialisation
 */
document.addEventListener('DOMContentLoaded', () => {
    console.log('💬 Initialisation du chat');
    
    // Chargement du contexte d'analyse
    loadChatContext();
    
    // Event listeners
    setupChatListeners();
    
    // Restauration de l'historique
    restoreChatHistory();
});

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
            competences_a_developper: results.analysis.competences_a_developper
        };
        
        console.log('✅ Contexte chat chargé:', chatContext);
    } else {
        console.warn('⚠️  Aucun contexte d\'analyse disponible');
        
        // Message d'avertissement
        addAssistantMessage(
            "⚠️ Je n'ai pas encore accès à votre analyse de profil. " +
            "Je peux quand même répondre à vos questions générales sur les métiers data, " +
            "mais pour des conseils personnalisés, veuillez d'abord compléter le questionnaire."
        );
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
        // Auto-focus sur l'input
        input.focus();
        
        // Gestion de la touche Enter
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                form.dispatchEvent(new Event('submit'));
            }
        });
    }
}

/**
 * Gestion de la soumission du message
 */
async function handleChatSubmit(event) {
    event.preventDefault();
    
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message) return;
    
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
    
    // Désactivation du bouton pendant le traitement
    const sendBtn = document.getElementById('sendBtn');
    const originalText = sendBtn.innerHTML;
    sendBtn.disabled = true;
    sendBtn.innerHTML = '⏳ ...';
    
    try {
        // Appel API
        const response = await API.sendChatMessage(message, chatContext);
        
        // Affichage de la réponse
        addAssistantMessage(response.response);
        
        // Ajout à l'historique
        messageHistory.push({
            role: 'assistant',
            content: response.response,
            timestamp: response.timestamp
        });
        
        // Sauvegarde de l'historique
        saveChatHistory();
        
    } catch (error) {
        console.error('Erreur chat:', error);
        addAssistantMessage(
            "❌ Désolé, une erreur est survenue. Veuillez réessayer.",
            true
        );
    } finally {
        // Réactivation du bouton
        sendBtn.disabled = false;
        sendBtn.innerHTML = originalText;
    }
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
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            ${formatMessage(text)}
        </div>
    `;
    
    container.appendChild(messageDiv);
    scrollToBottom();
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
        .replace(/\n/g, '<br>')
        .replace(/- (.*?)(?=<br>|$)/g, '• $1');
    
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
        // Garde uniquement le message de bienvenue
        const welcomeMessage = container.querySelector('.assistant-message');
        container.innerHTML = '';
        if (welcomeMessage) {
            container.appendChild(welcomeMessage);
        }
    }
    
    messageHistory = [];
    Storage.remove('aisca_chat_history');
    
    UI.showToast('Conversation effacée', 'success');
}

/**
 * Sauvegarde l'historique du chat
 */
function saveChatHistory() {
    Storage.save('aisca_chat_history', messageHistory);
}

/**
 * Restaure l'historique du chat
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
