/**
 * Chatbot T-SQL I4PRO - Main JavaScript
 * Handles UI interactions and API communication
 */

// Global state
let currentAnalysis = null;
let analysisInProgress = false;

// DOM elements
const elements = {
    // File upload
    fileInput: document.getElementById('fileInput'),
    dropZone: document.getElementById('dropZone'),
    uploadArea: document.getElementById('uploadArea'),

    // Text input
    sqlText: document.getElementById('sqlText'),
    clearText: document.getElementById('clearText'),
    formatSQL: document.getElementById('formatSQL'),

    // Analysis options
    enableAI: document.getElementById('enableAI'),
    enableBusinessContext: document.getElementById('enableBusinessContext'),
    enablePerformance: document.getElementById('enablePerformance'),
    enableSecurity: document.getElementById('enableSecurity'),

    // Action buttons
    analyzeBtn: document.getElementById('analyzeBtn'),
    exampleBtn: document.getElementById('exampleBtn'),

    // Progress
    progressContainer: document.getElementById('progressContainer'),
    progressFill: document.getElementById('progressFill'),
    progressText: document.getElementById('progressText'),

    // Results
    resultsSection: document.getElementById('resultsSection'),
    exportBtn: document.getElementById('exportBtn'),
    newAnalysisBtn: document.getElementById('newAnalysisBtn'),

    // Status
    aiStatus: document.getElementById('aiStatus'),
    loadingOverlay: document.getElementById('loadingOverlay')
};

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

async function initializeApp() {
    console.log('🚀 Initializing Chatbot T-SQL I4PRO');

    // Setup event listeners
    setupEventListeners();

    // Check AI status
    await checkAIStatus();

    // Setup tabs
    setupTabs();

    // Setup character counter
    setupCharacterCounter();

    console.log('✅ Application initialized');
}

function setupEventListeners() {
    // File upload handling
    if (elements.fileInput && elements.dropZone) {
        elements.dropZone.addEventListener('click', () => elements.fileInput.click());
        elements.dropZone.addEventListener('dragover', handleDragOver);
        elements.dropZone.addEventListener('dragleave', handleDragLeave);
        elements.dropZone.addEventListener('drop', handleDrop);
        elements.fileInput.addEventListener('change', handleFileSelect);
    }

    // Text input handling
    if (elements.sqlText) {
        elements.sqlText.addEventListener('input', updateCharacterCount);
        elements.sqlText.addEventListener('paste', handlePaste);
    }

    if (elements.clearText) {
        elements.clearText.addEventListener('click', clearTextInput);
    }

    if (elements.formatSQL) {
        elements.formatSQL.addEventListener('click', formatSQLText);
    }

    // Analysis buttons
    if (elements.analyzeBtn) {
        elements.analyzeBtn.addEventListener('click', startAnalysis);
    }

    if (elements.exampleBtn) {
        elements.exampleBtn.addEventListener('click', loadExample);
    }

    // Results actions
    if (elements.exportBtn) {
        elements.exportBtn.addEventListener('click', exportResults);
    }

    if (elements.newAnalysisBtn) {
        elements.newAnalysisBtn.addEventListener('click', startNewAnalysis);
    }
}

async function checkAIStatus() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();

        if (elements.aiStatus) {
            const statusDot = elements.aiStatus.querySelector('.status-dot');
            const statusText = elements.aiStatus.querySelector('span');

            if (response.ok) {
                statusDot.style.backgroundColor = '#10B981'; // Green
                statusText.textContent = 'IA: Conectada';
            } else {
                statusDot.style.backgroundColor = '#EF4444'; // Red
                statusText.textContent = 'IA: Indisponível';
            }
        }
    } catch (error) {
        console.warn('Failed to check AI status:', error);
        if (elements.aiStatus) {
            const statusDot = elements.aiStatus.querySelector('.status-dot');
            const statusText = elements.aiStatus.querySelector('span');
            statusDot.style.backgroundColor = '#F59E0B'; // Yellow
            statusText.textContent = 'IA: Verificando...';
        }
    }
}

function setupTabs() {
    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabPanes = document.querySelectorAll('.tab-pane');

    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            const targetTab = button.getAttribute('data-tab');

            // Remove active class from all tabs
            tabButtons.forEach(btn => btn.classList.remove('active'));
            tabPanes.forEach(pane => pane.classList.remove('active'));

            // Add active class to clicked tab
            button.classList.add('active');
            document.getElementById(targetTab).classList.add('active');
        });
    });
}

function setupCharacterCounter() {
    const textInputContainer = document.querySelector('.text-input-info');
    if (!textInputContainer) return;

    const charCount = textInputContainer.querySelector('.char-count');
    const lineCount = textInputContainer.querySelector('.line-count');

    if (elements.sqlText) {
        elements.sqlText.addEventListener('input', () => {
            const text = elements.sqlText.value;
            const characters = text.length;
            const lines = text.split('\n').length;

            if (charCount) charCount.textContent = `${characters} caracteres`;
            if (lineCount) lineCount.textContent = `${lines} linhas`;
        });
    }
}

// File upload handlers
function handleDragOver(e) {
    e.preventDefault();
    e.currentTarget.classList.add('drag-over');
}

function handleDragLeave(e) {
    e.preventDefault();
    e.currentTarget.classList.remove('drag-over');
}

function handleDrop(e) {
    e.preventDefault();
    e.currentTarget.classList.remove('drag-over');

    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFileSelect({ target: { files } });
    }
}

function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        const file = files[0];

        // Validate file
        if (!file.name.endsWith('.sql') && !file.name.endsWith('.txt')) {
            showNotification('Por favor, selecione apenas arquivos .sql ou .txt', 'error');
            return;
        }

        if (file.size > 5 * 1024 * 1024) { // 5MB
            showNotification('Arquivo muito grande. Tamanho máximo: 5MB', 'error');
            return;
        }

        // Read file
        const reader = new FileReader();
        reader.onload = (e) => {
            if (elements.sqlText) {
                elements.sqlText.value = e.target.result;
                updateCharacterCount();

                // Switch to text input tab
                switchToTextInput();

                showNotification('Arquivo carregado com sucesso!', 'success');
            }
        };
        reader.readAsText(file);
    }
}

function handlePaste(e) {
    // Handle paste events for SQL formatting
    setTimeout(() => {
        updateCharacterCount();
    }, 100);
}

// UI helpers
function updateCharacterCount() {
    if (elements.sqlText) {
        const text = elements.sqlText.value;
        const characters = text.length;
        const lines = text.split('\n').length;

        const charCount = document.querySelector('.char-count');
        const lineCount = document.querySelector('.line-count');

        if (charCount) charCount.textContent = `${characters} caracteres`;
        if (lineCount) lineCount.textContent = `${lines} linhas`;
    }
}

function clearTextInput() {
    if (elements.sqlText) {
        elements.sqlText.value = '';
        updateCharacterCount();
    }
}

function formatSQLText() {
    if (!elements.sqlText) return;

    let sql = elements.sqlText.value.trim();

    if (!sql) {
        showNotification('Nenhum código para formatar', 'warning');
        return;
    }

    try {
        // Basic SQL formatting (can be enhanced with sql-formatter library)
        sql = sql.replace(/\s+/g, ' '); // Normalize spaces
        sql = sql.replace(/\s*,\s*/g, ',\n    '); // Format commas
        sql = sql.replace(/\s*(\bSELECT\b|\bFROM\b|\bWHERE\b|\bJOIN\b|\bORDER BY\b|\bGROUP BY\b)\s+/gi, '\n$1 ');
        sql = sql.replace(/(\bAND\b|\bOR\b)\s+/gi, '\n    $1 ');

        elements.sqlText.value = sql;
        updateCharacterCount();
        showNotification('Código formatado!', 'success');
    } catch (error) {
        showNotification('Erro ao formatar código', 'error');
        console.error('SQL formatting error:', error);
    }
}

function switchToTextInput() {
    const textMethod = document.querySelector('.upload-method[data-method="text"]');
    const fileMethod = document.querySelector('.upload-method[data-method="file"]');

    if (textMethod && fileMethod) {
        fileMethod.classList.remove('active');
        textMethod.classList.add('active');
    }
}

async function startAnalysis() {
    if (analysisInProgress) return;

    // Get SQL content
    let sqlContent = '';
    if (elements.sqlText) {
        sqlContent = elements.sqlText.value.trim();
    }

    if (!sqlContent) {
        showNotification('Por favor, forneça o código T-SQL para análise', 'warning');
        return;
    }

    // Validate content
    if (sqlContent.length > 5 * 1024 * 1024) { // 5MB
        showNotification('Código muito longo. Tamanho máximo: 5MB', 'error');
        return;
    }

    // Start analysis
    analysisInProgress = true;
    showLoadingState(true, 'Preparando análise...');

    try {
        // Prepare request data
        const requestData = {
            sql_content: sqlContent,
            analysis_type: 'full',
            include_ai_analysis: elements.enableAI?.checked ?? true,
            include_business_context: elements.enableBusinessContext?.checked ?? true,
            include_performance_analysis: elements.enablePerformance?.checked ?? true,
            include_security_analysis: elements.enableSecurity?.checked ?? true
        };

        // Show progress
        simulateProgress();

        // Make API call
        const response = await fetch('/api/analyze-json', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData)
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const result = await response.json();
        currentAnalysis = result;

        // Display results
        await displayAnalysisResults(result);

        showNotification('Análise concluída com sucesso!', 'success');

    } catch (error) {
        console.error('Analysis error:', error);
        showNotification(`Erro na análise: ${error.message}`, 'error');
    } finally {
        analysisInProgress = false;
        showLoadingState(false);
    }
}

async function loadExample() {
    try {
        // Load example SQL from file
        const response = await fetch('/static/examples/examplesql.sql');
        if (!response.ok) {
            throw new Error('Example file not found');
        }

        const exampleSQL = await response.text();

        if (elements.sqlText) {
            elements.sqlText.value = exampleSQL;
            updateCharacterCount();
            switchToTextInput();
            showNotification('Exemplo carregado! Clique em "Analisar" para processar.', 'info');
        }
    } catch (error) {
        console.error('Failed to load example:', error);
        showNotification('Erro ao carregar exemplo', 'error');
    }
}

function simulateProgress() {
    if (!elements.progressContainer || !elements.progressFill || !elements.progressText) return;

    let progress = 0;
    const progressInterval = setInterval(() => {
        progress += Math.random() * 15;

        if (progress > 90) {
            progress = 90; // Max 90% until actual completion
        }

        elements.progressFill.style.width = `${progress}%`;
        elements.progressText.textContent = `Analisando... ${Math.round(progress)}%`;

        if (!analysisInProgress) {
            clearInterval(progressInterval);
        }
    }, 200);
}

async function displayAnalysisResults(result) {
    // Show results section
    if (elements.resultsSection) {
        elements.resultsSection.style.display = 'block';
        elements.resultsSection.scrollIntoView({ behavior: 'smooth' });
    }

    // Update summary cards
    updateSummaryCards(result);

    // Update detailed results
    updateDetailedResults(result);

    // Update stats
    updateStats(result);
}

function updateSummaryCards(result) {
    // Lines of code
    const linesElement = document.getElementById('summaryLines');
    if (linesElement) linesElement.textContent = result.total_lines || 0;

    // Complexity score
    const complexityElement = document.getElementById('summaryComplexity');
    if (complexityElement) {
        const score = result.complexity_score || 0;
        complexityElement.textContent = `${score.toFixed(1)}/100`;

        // Color based on complexity
        if (score > 50) {
            complexityElement.style.color = '#EF4444'; // Red
        } else if (score > 25) {
            complexityElement.style.color = '#F59E0B'; // Yellow
        } else {
            complexityElement.style.color = '#10B981'; // Green
        }
    }

    // Parameters
    const paramsElement = document.getElementById('summaryParams');
    if (paramsElement) paramsElement.textContent = result.parameters?.length || 0;

    // Tables
    const tablesElement = document.getElementById('summaryTables');
    if (tablesElement) tablesElement.textContent = result.tables_referenced?.length || 0;
}

function updateDetailedResults(result) {
    // Overview tab
    updateOverviewTab(result);

    // Parameters tab
    updateParametersTab(result);

    // Structure tab
    updateStructureTab(result);

    // Business tab
    updateBusinessTab(result);

    // Performance tab
    updatePerformanceTab(result);

    // Security tab
    updateSecurityTab(result);

    // Suggestions tab
    updateSuggestionsTab(result);
}

function updateOverviewTab(result) {
    // Procedure name
    const procNameElement = document.getElementById('procName');
    if (procNameElement) procNameElement.textContent = result.procedure_name || 'Não identificado';

    // Analysis time
    const analysisTimeElement = document.getElementById('analysisTime');
    if (analysisTimeElement) {
        analysisTimeElement.textContent = `${result.analysis_duration_seconds?.toFixed(2) || 0}s`;
    }

    // Semantic summary
    const semanticSummaryElement = document.getElementById('semanticSummary');
    if (semanticSummaryElement) {
        semanticSummaryElement.textContent = result.semantic_summary || 'Não disponível';
    }

    // Business context
    const businessContextElement = document.getElementById('businessContext');
    if (businessContextElement) {
        businessContextElement.textContent = result.business_context_summary || 'Não disponível';
    }
}

function updateParametersTab(result) {
    // Required parameters
    const requiredParamsElement = document.getElementById('requiredParams');
    if (requiredParamsElement) {
        const required = result.required_parameters || [];
        if (required.length > 0) {
            requiredParamsElement.innerHTML = required.map(param =>
                `<div class="param-item required">
                    <code>@${param}</code>
                    <span>Parâmetro obrigatório</span>
                </div>`
            ).join('');
        } else {
            requiredParamsElement.innerHTML = '<p class="no-data">Nenhum parâmetro obrigatório identificado</p>';
        }
    }

    // Optional parameters
    const optionalParamsElement = document.getElementById('optionalParams');
    if (optionalParamsElement) {
        const optional = result.optional_parameters || [];
        if (optional.length > 0) {
            optionalParamsElement.innerHTML = optional.map(param =>
                `<div class="param-item optional">
                    <code>@${param}</code>
                    <span>Parâmetro opcional</span>
                </div>`
            ).join('');
        } else {
            optionalParamsElement.innerHTML = '<p class="no-data">Nenhum parâmetro opcional identificado</p>';
        }
    }
}

function updateStructureTab(result) {
    // Referenced tables
    const tablesElement = document.getElementById('referencedTables');
    if (tablesElement) {
        const tables = result.tables_referenced || [];
        if (tables.length > 0) {
            tablesElement.innerHTML = tables.map(table =>
                `<div class="table-item">
                    <code>${table.name}</code>
                    ${table.schema ? `<span>Schema: ${table.schema}</span>` : ''}
                    ${table.is_temporary ? '<span class="badge temp">Temporária</span>' : ''}
                    ${table.is_global_temporary ? '<span class="badge global">Global</span>' : ''}
                </div>`
            ).join('');
        } else {
            tablesElement.innerHTML = '<p class="no-data">Nenhuma tabela identificada</p>';
        }
    }

    // Structure info
    const structureElement = document.getElementById('structureInfo');
    if (structureElement) {
        const info = [];

        if (result.has_transactions) {
            info.push(`✅ Usa transações (${result.transaction_count} operações)`);
        }

        if (result.has_try_catch) {
            info.push('✅ Tratamento avançado de erros (TRY/CATCH)');
        }

        if (result.temporary_tables?.length > 0) {
            info.push(`🏗️ ${result.temporary_tables.length} tabelas temporárias`);
        }

        if (result.rollback_points?.length > 0) {
            info.push(`↩️ ${result.rollback_points.length} pontos de rollback`);
        }

        structureElement.innerHTML = info.length > 0
            ? info.map(item => `<div class="structure-point">${item}</div>`).join('')
            : '<p class="no-data">Nenhuma informação estrutural específica</p>';
    }
}

function updateBusinessTab(result) {
    // Business rules
    const rulesElement = document.getElementById('businessRules');
    if (rulesElement) {
        const rules = result.business_rules || [];
        if (rules.length > 0) {
            rulesElement.innerHTML = rules.map(rule =>
                `<div class="rule-item">
                    <h5>${rule.rule_type}</h5>
                    <p>${rule.description}</p>
                </div>`
            ).join('');
        } else {
            rulesElement.innerHTML = '<p class="no-data">Nenhuma regra de negócio específica identificada</p>';
        }
    }

    // Return codes
    const codesElement = document.getElementById('returnCodes');
    if (codesElement) {
        const codes = result.return_codes || [];
        if (codes.length > 0) {
            codesElement.innerHTML = codes.map(code =>
                `<div class="code-item">
                    <code>@cd_retorno = ${code}</code>
                </div>`
            ).join('');
        } else {
            codesElement.innerHTML = '<p class="no-data">Nenhum código de retorno identificado</p>';
        }
    }
}

function updatePerformanceTab(result) {
    const issuesElement = document.getElementById('performanceIssues');
    if (issuesElement) {
        const issues = result.performance_issues || [];
        if (issues.length > 0) {
            issuesElement.innerHTML = issues.map(issue =>
                `<div class="issue-item ${issue.severity}">
                    <div class="issue-header">
                        <span class="issue-type">${issue.issue_type}</span>
                        <span class="severity-badge ${issue.severity}">${issue.severity.toUpperCase()}</span>
                    </div>
                    <p class="issue-description">${issue.description}</p>
                    <p class="issue-suggestion">💡 ${issue.suggestion}</p>
                </div>`
            ).join('');
        } else {
            issuesElement.innerHTML = '<p class="no-data">Nenhum problema de performance identificado</p>';
        }
    }
}

function updateSecurityTab(result) {
    const issuesElement = document.getElementById('securityIssues');
    if (issuesElement) {
        const issues = result.security_issues || [];
        if (issues.length > 0) {
            issuesElement.innerHTML = issues.map(issue =>
                `<div class="issue-item ${issue.severity}">
                    <div class="issue-header">
                        <span class="issue-type">${issue.issue_type}</span>
                        <span class="severity-badge ${issue.severity}">${issue.severity.toUpperCase()}</span>
                    </div>
                    <p class="issue-description">${issue.description}</p>
                    <p class="issue-suggestion">🔒 ${issue.suggestion}</p>
                </div>`
            ).join('');
        } else {
            issuesElement.innerHTML = '<p class="no-data">Nenhum problema de segurança identificado</p>';
        }
    }
}

function updateSuggestionsTab(result) {
    const suggestionsElement = document.getElementById('suggestionsList');
    if (suggestionsElement) {
        const suggestions = result.suggestions || [];
        if (suggestions.length > 0) {
            suggestionsElement.innerHTML = suggestions.map(suggestion =>
                `<div class="suggestion-item">
                    <div class="suggestion-icon">💡</div>
                    <p>${suggestion}</p>
                </div>`
            ).join('');
        } else {
            suggestionsElement.innerHTML = '<p class="no-data">Nenhuma sugestão disponível</p>';
        }
    }
}

function updateStats(result) {
    // Update stats in about section
    const proceduresElement = document.getElementById('statProcedures');
    const linesElement = document.getElementById('statLines');

    if (proceduresElement) proceduresElement.textContent = '1';
    if (linesElement) linesElement.textContent = result.total_lines || '0';
}

function showLoadingState(show, message = 'Processando...') {
    const btnText = elements.analyzeBtn?.querySelector('.btn-text');
    const btnLoading = elements.analyzeBtn?.querySelector('.btn-loading');

    if (show) {
        if (btnText) btnText.style.display = 'none';
        if (btnLoading) btnLoading.style.display = 'flex';
        elements.analyzeBtn.disabled = true;

        if (elements.loadingOverlay) {
            elements.loadingOverlay.style.display = 'flex';
        }
    } else {
        if (btnText) btnText.style.display = 'flex';
        if (btnLoading) btnLoading.style.display = 'none';
        elements.analyzeBtn.disabled = false;

        if (elements.loadingOverlay) {
            elements.loadingOverlay.style.display = 'none';
        }
    }
}

function startNewAnalysis() {
    // Hide results
    if (elements.resultsSection) {
        elements.resultsSection.style.display = 'none';
    }

    // Clear current analysis
    currentAnalysis = null;

    // Scroll to upload section
    document.getElementById('analise')?.scrollIntoView({ behavior: 'smooth' });

    showNotification('Pronto para nova análise!', 'info');
}

function exportResults() {
    if (!currentAnalysis) {
        showNotification('Nenhum resultado para exportar', 'warning');
        return;
    }

    try {
        const dataStr = JSON.stringify(currentAnalysis, null, 2);
        const dataBlob = new Blob([dataStr], { type: 'application/json' });

        const url = URL.createObjectURL(dataBlob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `analise_${currentAnalysis.procedure_name}_${new Date().toISOString().slice(0, 10)}.json`;

        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);

        URL.revokeObjectURL(url);

        showNotification('Resultados exportados com sucesso!', 'success');
    } catch (error) {
        console.error('Export error:', error);
        showNotification('Erro ao exportar resultados', 'error');
    }
}

// Notification system
function showNotification(message, type = 'info') {
    // Remove existing notifications
    const existing = document.querySelector('.notification');
    if (existing) {
        existing.remove();
    }

    // Create notification
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <span class="notification-message">${message}</span>
            <button class="notification-close">&times;</button>
        </div>
    `;

    // Add to DOM
    document.body.appendChild(notification);

    // Setup close button
    const closeBtn = notification.querySelector('.notification-close');
    closeBtn.addEventListener('click', () => {
        notification.remove();
    });

    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);

    console.log(`Notification [${type}]: ${message}`);
}

// Error handling
window.addEventListener('error', function(e) {
    console.error('JavaScript error:', e.error);
    showNotification('Erro interno da aplicação', 'error');
});

window.addEventListener('unhandledrejection', function(e) {
    console.error('Unhandled promise rejection:', e.reason);
    showNotification('Erro de conexão com o servidor', 'error');
});

// Utility functions
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Export functions for use in other scripts
window.ChatbotTSQL = {
    showNotification,
    startAnalysis,
    loadExample,
    exportResults,
    currentAnalysis: () => currentAnalysis
};