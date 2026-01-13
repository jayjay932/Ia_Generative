/**
 * Gestion du formulaire de profilage multi-étapes
 */

let currentSection = 1;
let totalSections = 4;
let formData = {};

/**
 * Initialisation au chargement de la page
 */
document.addEventListener('DOMContentLoaded', async () => {
    console.log('📋 Initialisation du formulaire de profilage');
    
    // Chargement de la configuration
    await loadConfiguration();
    
    // Génération des contrôles Likert pour les outils
    generateOutilsLikert();
    
    // Event listeners
    setupEventListeners();
    
    // Restauration des données si présentes
    restoreFormData();
});

/**
 * Charge la configuration depuis l'API
 */
async function loadConfiguration() {
    try {
        UI.setLoading(true, 'Chargement de la configuration...');
        
        const config = await API.getConfig();
        
        // Remplissage des select
        populateSelect('statut', config.statuts);
        populateSelect('secteur', config.secteurs);
        populateSelect('objectif', config.objectifs);
        
        // Stockage des outils pour génération Likert
        window.OUTILS_EVALUATION = config.outils;
        
        console.log('✅ Configuration chargée');
        
    } catch (error) {
        console.error('Erreur chargement config:', error);
        UI.showToast('Erreur lors du chargement de la configuration', 'error');
    } finally {
        UI.setLoading(false);
    }
}

/**
 * Remplit un élément select avec des options
 */
function populateSelect(selectId, options) {
    const select = document.getElementById(selectId);
    if (!select) return;
    
    options.forEach(option => {
        const opt = document.createElement('option');
        opt.value = option;
        opt.textContent = option;
        select.appendChild(opt);
    });
}

/**
 * Génère les contrôles Likert pour l'évaluation des outils
 */
function generateOutilsLikert() {
    const container = document.getElementById('outilsContainer');
    if (!container) return;
    
    const outils = window.OUTILS_EVALUATION || [
        'SQL', 'Python', 'R', 'Excel / Google Sheets', 
        'Power BI', 'Tableau', 'Spark / Hadoop', 
        'Docker / Kubernetes', 'Git / GitHub', 'Cloud (AWS/Azure/GCP)'
    ];
    
    container.innerHTML = '';
    
    outils.forEach(outil => {
        const likertItem = document.createElement('div');
        likertItem.className = 'likert-item';
        
        likertItem.innerHTML = `
            <div class="likert-label">
                <span style="font-weight: 600; color: var(--text-primary);">${outil}</span>
                <span class="badge badge-info" id="value-${slugify(outil)}">3</span>
            </div>
            <div class="likert-scale">
                <input 
                    type="range" 
                    min="0" 
                    max="5" 
                    value="3" 
                    step="1"
                    id="outil-${slugify(outil)}"
                    data-outil="${outil}"
                    oninput="updateLikertValue('${slugify(outil)}', this.value)"
                >
            </div>
            <div class="likert-labels">
                <span>0 - Aucune connaissance</span>
                <span>5 - Expert</span>
            </div>
        `;
        
        container.appendChild(likertItem);
    });
}

/**
 * Met à jour l'affichage de la valeur Likert
 */
function updateLikertValue(slug, value) {
    const badge = document.getElementById(`value-${slug}`);
    if (badge) {
        badge.textContent = value;
        
        // Changement de couleur selon le niveau
        badge.className = 'badge';
        if (value <= 1) badge.classList.add('badge-warning');
        else if (value <= 3) badge.classList.add('badge-info');
        else badge.classList.add('badge-success');
    }
}

/**
 * Utilitaire: convertit un texte en slug
 */
function slugify(text) {
    return text.toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-|-$/g, '');
}

/**
 * Navigation entre sections
 */
function nextSection(targetSection) {
    // Validation de la section actuelle
    if (!validateCurrentSection()) {
        return;
    }
    
    // Sauvegarde des données de la section
    saveCurrentSectionData();
    
    // Masquer la section actuelle
    const currentCard = document.querySelector(`.form-section[data-section="${currentSection}"]`);
    if (currentCard) {
        currentCard.classList.add('hidden');
    }
    
    // Afficher la nouvelle section
    const nextCard = document.querySelector(`.form-section[data-section="${targetSection}"]`);
    if (nextCard) {
        nextCard.classList.remove('hidden');
        nextCard.classList.add('fade-in');
        
        // Scroll vers le haut
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }
    
    // Si section 4 (récapitulatif), générer le résumé
    if (targetSection === 4) {
        generateRecapitulatif();
    }
    
    currentSection = targetSection;
    updateProgressBar();
}

function prevSection(targetSection) {
    nextSection(targetSection);
}

/**
 * Met à jour la barre de progression
 */
function updateProgressBar() {
    const progress = (currentSection / totalSections) * 100;
    const progressBar = document.getElementById('progressBar');
    if (progressBar) {
        progressBar.style.width = `${progress}%`;
    }
}

/**
 * Valide la section courante
 */
function validateCurrentSection() {
    const section = document.querySelector(`.form-section[data-section="${currentSection}"]`);
    if (!section) return true;
    
    // Récupération des champs requis
    const requiredFields = section.querySelectorAll('[required]');
    let isValid = true;
    
    requiredFields.forEach(field => {
        const formGroup = field.closest('.form-group');
        
        if (!field.value || field.value.trim() === '') {
            isValid = false;
            if (formGroup) {
                formGroup.classList.add('error');
            }
        } else {
            // Validation spécifique pour textarea
            if (field.tagName === 'TEXTAREA' && field.value.length < 50) {
                isValid = false;
                if (formGroup) {
                    formGroup.classList.add('error');
                }
            } else if (formGroup) {
                formGroup.classList.remove('error');
            }
        }
    });
    
    if (!isValid) {
        UI.showToast('Veuillez remplir tous les champs requis', 'warning');
    }
    
    return isValid;
}

/**
 * Sauvegarde les données de la section courante
 */
function saveCurrentSectionData() {
    if (currentSection === 1) {
        formData.statut = document.getElementById('statut').value;
        formData.secteur = document.getElementById('secteur').value;
        formData.objectif = document.getElementById('objectif').value;
    }
    
    if (currentSection === 2) {
        formData.texte_libre = document.getElementById('texte_libre').value;
    }
    
    if (currentSection === 3) {
        formData.outils_scores = {};
        const outilsInputs = document.querySelectorAll('[data-outil]');
        outilsInputs.forEach(input => {
            formData.outils_scores[input.dataset.outil] = parseInt(input.value);
        });
    }
    
    // Sauvegarde locale
    Storage.save('aisca_form_data', formData);
}

/**
 * Restaure les données du formulaire depuis le storage
 */
function restoreFormData() {
    const savedData = Storage.load('aisca_form_data');
    if (!savedData) return;
    
    console.log('📂 Restauration des données du formulaire');
    
    if (savedData.statut) document.getElementById('statut').value = savedData.statut;
    if (savedData.secteur) document.getElementById('secteur').value = savedData.secteur;
    if (savedData.objectif) document.getElementById('objectif').value = savedData.objectif;
    if (savedData.texte_libre) document.getElementById('texte_libre').value = savedData.texte_libre;
    
    if (savedData.outils_scores) {
        Object.entries(savedData.outils_scores).forEach(([outil, score]) => {
            const slug = slugify(outil);
            const input = document.getElementById(`outil-${slug}`);
            if (input) {
                input.value = score;
                updateLikertValue(slug, score);
            }
        });
    }
    
    formData = savedData;
}

/**
 * Génère le récapitulatif dans la section 4
 */
function generateRecapitulatif() {
    const container = document.getElementById('recapitulatif');
    if (!container) return;
    
    const outilsHTML = Object.entries(formData.outils_scores || {})
        .filter(([outil, score]) => score > 0)
        .sort((a, b) => b[1] - a[1])
        .map(([outil, score]) => `
            <div style="display: flex; justify-content: space-between; padding: 0.5rem 0; border-bottom: 1px solid var(--bg-gray);">
                <span>${outil}</span>
                <span class="badge ${score >= 4 ? 'badge-success' : score >= 2 ? 'badge-info' : 'badge-warning'}">
                    ${score}/5
                </span>
            </div>
        `).join('');
    
    container.innerHTML = `
        <div style="margin-bottom: 1.5rem;">
            <h4 style="color: var(--primary-color); margin-bottom: 0.5rem;">📋 Profil</h4>
            <p><strong>Statut:</strong> ${formData.statut}</p>
            <p><strong>Secteur:</strong> ${formData.secteur}</p>
            <p><strong>Objectif:</strong> ${formData.objectif}</p>
        </div>
        
        <div style="margin-bottom: 1.5rem;">
            <h4 style="color: var(--primary-color); margin-bottom: 0.5rem;">✍️ Description</h4>
            <p style="background: var(--bg-light); padding: 1rem; border-radius: var(--border-radius-small); font-size: 0.95rem;">
                ${formData.texte_libre.substring(0, 200)}${formData.texte_libre.length > 200 ? '...' : ''}
            </p>
        </div>
        
        <div>
            <h4 style="color: var(--primary-color); margin-bottom: 0.5rem;">🛠️ Outils maîtrisés</h4>
            ${outilsHTML}
        </div>
    `;
}

/**
 * Configuration des event listeners
 */
function setupEventListeners() {
    // Soumission du formulaire
    const form = document.getElementById('profileForm');
    if (form) {
        form.addEventListener('submit', handleFormSubmit);
    }
    
    // Suppression de l'erreur au focus
    document.querySelectorAll('.form-input, .form-textarea, .form-select').forEach(field => {
        field.addEventListener('focus', function() {
            const formGroup = this.closest('.form-group');
            if (formGroup) {
                formGroup.classList.remove('error');
            }
        });
    });
}

/**
 * Gère la soumission du formulaire
 */
async function handleFormSubmit(event) {
    event.preventDefault();
    
    console.log('🚀 Soumission du formulaire');
    
    // Validation finale
    if (!validateCurrentSection()) {
        return;
    }
    
    // Sauvegarde des données
    saveCurrentSectionData();
    
    try {
        UI.setLoading(true, 'Analyse de votre profil en cours...');
        
        // Appel API
        const result = await API.analyzeProfile(formData);
        
        console.log('✅ Analyse terminée:', result);
        
        // Sauvegarde des résultats
        Storage.save('aisca_analysis_result', result);
        
        // Redirection vers la page de résultats
        setTimeout(() => {
            window.location.href = '/results';
        }, 500);
        
    } catch (error) {
        console.error('❌ Erreur analyse:', error);
        UI.showToast(error.message || 'Une erreur est survenue', 'error');
    } finally {
        UI.setLoading(false);
    }
}

// Export des fonctions pour utilisation inline
window.nextSection = nextSection;
window.prevSection = prevSection;
window.updateLikertValue = updateLikertValue;
