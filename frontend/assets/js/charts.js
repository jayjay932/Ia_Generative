/**
 * Gestion des visualisations Chart.js
 * Graphiques radar et barres pour l'analyse de profil
 */

let radarChartInstance = null;
let barChartInstance = null;

/**
 * Crée le graphique radar des compétences par bloc
 */
function createRadarChart(blockScores) {
    const canvas = document.getElementById('radarChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');

    // Préparation des données
    const labels = Object.keys(blockScores);
    const scores = labels.map(label => blockScores[label].score * 100);

    // Destruction de l'ancienne instance si existe
    if (radarChartInstance) {
        radarChartInstance.destroy();
    }

    // Configuration
    radarChartInstance = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Score de Couverture (%)',
                data: scores,
                backgroundColor: 'rgba(0, 102, 255, 0.2)',
                borderColor: 'rgba(0, 102, 255, 1)',
                borderWidth: 2,
                pointBackgroundColor: 'rgba(0, 102, 255, 1)',
                pointBorderColor: '#fff',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: 'rgba(0, 102, 255, 1)',
                pointRadius: 5,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            scales: {
                r: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        stepSize: 20,
                        callback: function(value) {
                            return value + '%';
                        },
                        font: {
                            size: 11
                        }
                    },
                    pointLabels: {
                        font: {
                            size: 12,
                            weight: '600'
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.1)'
                    }
                }
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'bottom',
                    labels: {
                        font: {
                            size: 13
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.label}: ${context.parsed.r.toFixed(1)}%`;
                        }
                    },
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    titleFont: {
                        size: 14
                    },
                    bodyFont: {
                        size: 13
                    },
                    padding: 12,
                    cornerRadius: 8
                }
            }
        }
    });

    console.log('✅ Graphique radar créé');
}

/**
 * Crée le graphique en barres des scores détaillés
 */
function createBarChart(blockScores) {
    const canvas = document.getElementById('barChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');

    // Préparation des données triées
    const sortedBlocks = Object.entries(blockScores)
        .sort((a, b) => b[1].score - a[1].score);

    const labels = sortedBlocks.map(([name]) => name);
    const scores = sortedBlocks.map(([, data]) => data.score * 100);

    // Couleurs conditionnelles (vert si > 70%, orange si 50-70%, rouge si < 50%)
    const backgroundColors = scores.map(score => {
        if (score >= 70) return 'rgba(0, 196, 140, 0.8)';
        if (score >= 50) return 'rgba(255, 167, 38, 0.8)';
        return 'rgba(255, 59, 48, 0.8)';
    });

    const borderColors = scores.map(score => {
        if (score >= 70) return 'rgba(0, 196, 140, 1)';
        if (score >= 50) return 'rgba(255, 167, 38, 1)';
        return 'rgba(255, 59, 48, 1)';
    });

    // Destruction de l'ancienne instance
    if (barChartInstance) {
        barChartInstance.destroy();
    }

    // Configuration
    barChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Score (%)',
                data: scores,
                backgroundColor: backgroundColors,
                borderColor: borderColors,
                borderWidth: 2,
                borderRadius: 8,
                barPercentage: 0.7
            }]
        },
        options: {
            indexAxis: 'y', // Barres horizontales
            responsive: true,
            maintainAspectRatio: true,
            scales: {
                x: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        callback: function(value) {
                            return value + '%';
                        },
                        font: {
                            size: 11
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                y: {
                    ticks: {
                        font: {
                            size: 12,
                            weight: '600'
                        }
                    },
                    grid: {
                        display: false
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const score = context.parsed.x.toFixed(1);
                            let level = 'Faible';
                            if (score >= 70) level = 'Excellent';
                            else if (score >= 50) level = 'Bon';
                            
                            return `Score: ${score}% (${level})`;
                        }
                    },
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    titleFont: {
                        size: 14
                    },
                    bodyFont: {
                        size: 13
                    },
                    padding: 12,
                    cornerRadius: 8
                }
            }
        }
    });

    console.log('✅ Graphique en barres créé');
}

/**
 * Crée un graphique doughnut pour la distribution des compétences
 * (Optionnel - peut être ajouté si besoin)
 */
function createDoughnutChart(data, canvasId) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    const ctx = canvas.getContext('2d');

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.labels,
            datasets: [{
                data: data.values,
                backgroundColor: [
                    'rgba(0, 102, 255, 0.8)',
                    'rgba(0, 212, 255, 0.8)',
                    'rgba(0, 196, 140, 0.8)',
                    'rgba(255, 167, 38, 0.8)',
                    'rgba(255, 59, 48, 0.8)'
                ],
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        font: {
                            size: 12
                        },
                        padding: 15
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((context.parsed / total) * 100).toFixed(1);
                            return `${context.label}: ${context.parsed} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

/**
 * Utilitaire: Génère une couleur aléatoire
 */
function getRandomColor(opacity = 0.8) {
    const r = Math.floor(Math.random() * 255);
    const g = Math.floor(Math.random() * 255);
    const b = Math.floor(Math.random() * 255);
    return `rgba(${r}, ${g}, ${b}, ${opacity})`;
}

/**
 * Détruit tous les graphiques
 */
function destroyAllCharts() {
    if (radarChartInstance) {
        radarChartInstance.destroy();
        radarChartInstance = null;
    }
    if (barChartInstance) {
        barChartInstance.destroy();
        barChartInstance = null;
    }
}

// Export des fonctions
window.createRadarChart = createRadarChart;
window.createBarChart = createBarChart;
window.createDoughnutChart = createDoughnutChart;
window.destroyAllCharts = destroyAllCharts;
