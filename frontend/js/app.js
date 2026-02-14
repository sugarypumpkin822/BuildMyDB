// Main Application Logic
class AIDatabase {
    constructor() {
        this.isInitialized = false;
        this.currentView = 'dashboard';
        this.apiClient = null;
        this.database = null;
        this.aiInterface = null;
        
        this.init();
    }

    async init() {
        try {
            // Wait for DOM to be ready
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', () => this.initialize());
            } else {
                await this.initialize();
            }
        } catch (error) {
            console.error('Failed to initialize application:', error);
            this.showError('Failed to initialize application');
        }
    }

    async initialize() {
        try {
            // Initialize API client
            this.apiClient = new APIClient('/api');
            
            // Initialize database handler
            this.database = new DatabaseHandler(this.apiClient);
            
            // Initialize AI interface
            this.aiInterface = new AIInterface(this.apiClient);
            
            // Setup event listeners
            this.setupEventListeners();
            
            // Load initial data
            await this.loadInitialData();
            
            // Render initial view
            this.renderDashboard();
            
            this.isInitialized = true;
            console.log('Application initialized successfully');
            
        } catch (error) {
            console.error('Initialization error:', error);
            this.showError('Failed to initialize application components');
        }
    }

    setupEventListeners() {
        // Navigation events
        document.addEventListener('click', (e) => {
            if (e.target.matches('[data-nav]')) {
                const view = e.target.dataset.nav;
                this.navigateToView(view);
            }
        });

        // Database operations
        document.addEventListener('click', (e) => {
            if (e.target.matches('[data-action="execute-query"]')) {
                this.handleQueryExecution();
            }
            if (e.target.matches('[data-action="clear-query"]')) {
                this.clearQuery();
            }
            if (e.target.matches('[data-action="save-query"]')) {
                this.saveQuery();
            }
        });

        // AI chat events
        document.addEventListener('submit', (e) => {
            if (e.target.matches('#ai-chat-form')) {
                e.preventDefault();
                this.handleAIChat();
            }
        });

        // Table management
        document.addEventListener('click', (e) => {
            if (e.target.matches('[data-action="view-table"]')) {
                const tableName = e.target.dataset.table;
                this.viewTable(tableName);
            }
            if (e.target.matches('[data-action="refresh-tables"]')) {
                this.refreshTables();
            }
        });

        // Query history
        document.addEventListener('click', (e) => {
            if (e.target.matches('[data-action="load-query"]')) {
                const queryId = e.target.dataset.queryId;
                this.loadQuery(queryId);
            }
        });

        // Error handling
        window.addEventListener('error', (e) => {
            console.error('Global error:', e.error);
            this.showError('An unexpected error occurred');
        });
    }

    async loadInitialData() {
        try {
            // Load database schema
            const schema = await this.database.getSchema();
            this.updateSchemaView(schema);

            // Load recent queries
            const recentQueries = await this.database.getRecentQueries();
            this.updateQueryHistory(recentQueries);

            // Initialize AI chat
            await this.aiInterface.initialize();
            
        } catch (error) {
            console.error('Failed to load initial data:', error);
        }
    }

    navigateToView(view) {
        if (this.currentView === view) return;

        // Update navigation state
        document.querySelectorAll('[data-nav]').forEach(nav => {
            nav.classList.remove('active');
        });
        document.querySelector(`[data-nav="${view}"]`)?.classList.add('active');

        // Hide all views
        document.querySelectorAll('.view').forEach(viewEl => {
            viewEl.classList.add('hidden');
        });

        // Show target view
        const targetView = document.getElementById(`${view}-view`);
        if (targetView) {
            targetView.classList.remove('hidden');
        }

        this.currentView = view;

        // Load view-specific data
        this.loadViewData(view);
    }

    async loadViewData(view) {
        try {
            switch (view) {
                case 'dashboard':
                    await this.loadDashboardData();
                    break;
                case 'query':
                    await this.loadQueryData();
                    break;
                case 'tables':
                    await this.loadTablesData();
                    break;
                case 'ai-chat':
                    await this.loadAIChatData();
                    break;
            }
        } catch (error) {
            console.error(`Failed to load ${view} data:`, error);
        }
    }

    async loadDashboardData() {
        try {
            const stats = await this.database.getDatabaseStats();
            this.updateDashboardStats(stats);
        } catch (error) {
            console.error('Failed to load dashboard data:', error);
        }
    }

    async loadQueryData() {
        // Query editor is ready, focus on textarea
        const queryEditor = document.getElementById('query-editor');
        if (queryEditor) {
            queryEditor.focus();
        }
    }

    async loadTablesData() {
        try {
            const tables = await this.database.getTables();
            this.updateTablesView(tables);
        } catch (error) {
            console.error('Failed to load tables data:', error);
        }
    }

    async loadAIChatData() {
        // AI chat interface should already be initialized
        const chatInput = document.getElementById('ai-chat-input');
        if (chatInput) {
            chatInput.focus();
        }
    }

    async handleQueryExecution() {
        const queryEditor = document.getElementById('query-editor');
        if (!queryEditor) return;

        const query = queryEditor.value.trim();
        if (!query) {
            this.showError('Please enter a SQL query');
            return;
        }

        this.showLoading('Executing query...');

        try {
            const result = await this.database.executeQuery(query);
            this.displayQueryResult(result);
            
            // Add to history
            await this.database.saveQueryToHistory(query, result);
            
        } catch (error) {
            console.error('Query execution failed:', error);
            this.showError(`Query failed: ${error.message}`);
        } finally {
            this.hideLoading();
        }
    }

    async handleAIChat() {
        const chatInput = document.getElementById('ai-chat-input');
        if (!chatInput) return;

        const message = chatInput.value.trim();
        if (!message) return;

        chatInput.value = '';
        
        // Add user message to chat
        this.aiInterface.addMessage('user', message);
        
        this.showLoading('AI is thinking...');

        try {
            const response = await this.aiInterface.sendMessage(message);
            this.aiInterface.addMessage('ai', response.message);
            
            // If AI generated SQL, offer to execute it
            if (response.sql) {
                this.aiInterface.addSQLSuggestion(response.sql);
            }
            
        } catch (error) {
            console.error('AI chat failed:', error);
            this.aiInterface.addMessage('ai', 'Sorry, I encountered an error. Please try again.');
        } finally {
            this.hideLoading();
        }
    }

    clearQuery() {
        const queryEditor = document.getElementById('query-editor');
        if (queryEditor) {
            queryEditor.value = '';
            queryEditor.focus();
        }
        this.clearQueryResult();
    }

    async saveQuery() {
        const queryEditor = document.getElementById('query-editor');
        if (!queryEditor) return;

        const query = queryEditor.value.trim();
        if (!query) {
            this.showError('No query to save');
            return;
        }

        const name = prompt('Enter a name for this query:');
        if (!name) return;

        try {
            await this.database.saveQuery(name, query);
            this.showSuccess('Query saved successfully');
            await this.refreshQueryHistory();
        } catch (error) {
            console.error('Failed to save query:', error);
            this.showError('Failed to save query');
        }
    }

    async viewTable(tableName) {
        this.showLoading(`Loading table: ${tableName}`);
        
        try {
            const data = await this.database.getTableData(tableName);
            this.displayTableData(tableName, data);
        } catch (error) {
            console.error('Failed to load table data:', error);
            this.showError(`Failed to load table: ${tableName}`);
        } finally {
            this.hideLoading();
        }
    }

    async refreshTables() {
        try {
            const tables = await this.database.getTables();
            this.updateTablesView(tables);
            this.showSuccess('Tables refreshed');
        } catch (error) {
            console.error('Failed to refresh tables:', error);
            this.showError('Failed to refresh tables');
        }
    }

    async loadQuery(queryId) {
        try {
            const query = await this.database.getQueryById(queryId);
            const queryEditor = document.getElementById('query-editor');
            if (queryEditor && query) {
                queryEditor.value = query.sql;
                this.navigateToView('query');
            }
        } catch (error) {
            console.error('Failed to load query:', error);
            this.showError('Failed to load query');
        }
    }

    // UI Update Methods
    renderDashboard() {
        // Dashboard is rendered by default, just ensure it's visible
        this.navigateToView('dashboard');
    }

    updateDashboardStats(stats) {
        const statsContainer = document.getElementById('dashboard-stats');
        if (!statsContainer) return;

        statsContainer.innerHTML = `
            <div class="stat-card">
                <h3>Tables</h3>
                <span class="stat-value">${stats.tableCount || 0}</span>
            </div>
            <div class="stat-card">
                <h3>Queries Today</h3>
                <span class="stat-value">${stats.queriestoday || 0}</span>
            </div>
            <div class="stat-card">
                <h3>Records</h3>
                <span class="stat-value">${formatNumber(stats.totalRecords || 0)}</span>
            </div>
            <div class="stat-card">
                <h3>AI Interactions</h3>
                <span class="stat-value">${stats.aiInteractions || 0}</span>
            </div>
        `;
    }

    updateSchemaView(schema) {
        const schemaContainer = document.getElementById('schema-view');
        if (!schemaContainer) return;

        let html = '<div class="schema-tree">';
        
        for (const table of schema.tables || []) {
            html += `
                <div class="table-node">
                    <h4 class="table-name">${table.name}</h4>
                    <div class="columns">
                        ${table.columns.map(col => `
                            <div class="column">
                                <span class="column-name">${col.name}</span>
                                <span class="column-type">${col.type}</span>
                                ${col.primary_key ? '<span class="pk-badge">PK</span>' : ''}
                                ${col.foreign_key ? '<span class="fk-badge">FK</span>' : ''}
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
        }
        
        html += '</div>';
        schemaContainer.innerHTML = html;
    }

    displayQueryResult(result) {
        const resultContainer = document.getElementById('query-result');
        if (!resultContainer) return;

        if (result.error) {
            resultContainer.innerHTML = `
                <div class="error-message">
                    <h4>Query Error</h4>
                    <p>${result.error}</p>
                </div>
            `;
            return;
        }

        if (!result.data || result.data.length === 0) {
            resultContainer.innerHTML = `
                <div class="empty-result">
                    <p>Query executed successfully. No rows returned.</p>
                    <small>Rows affected: ${result.rowsAffected || 0}</small>
                </div>
            `;
            return;
        }

        // Create table for results
        const columns = Object.keys(result.data[0]);
        let html = `
            <div class="result-header">
                <h4>Query Results</h4>
                <span class="result-count">${result.data.length} rows</span>
            </div>
            <div class="result-table-container">
                <table class="result-table">
                    <thead>
                        <tr>
                            ${columns.map(col => `<th>${col}</th>`).join('')}
                        </tr>
                    </thead>
                    <tbody>
                        ${result.data.map(row => `
                            <tr>
                                ${columns.map(col => `<td>${sanitizeHTML(row[col])}</td>`).join('')}
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;

        resultContainer.innerHTML = html;
    }

    clearQueryResult() {
        const resultContainer = document.getElementById('query-result');
        if (resultContainer) {
            resultContainer.innerHTML = '';
        }
    }

    updateTablesView(tables) {
        const tablesContainer = document.getElementById('tables-list');
        if (!tablesContainer) return;

        let html = '<div class="tables-grid">';
        
        for (const table of tables || []) {
            html += `
                <div class="table-card">
                    <h3>${table.name}</h3>
                    <p>Rows: ${formatNumber(table.row_count || 0)}</p>
                    <p>Columns: ${table.column_count || 0}</p>
                    <div class="table-actions">
                        <button data-action="view-table" data-table="${table.name}" class="btn btn-primary">View Data</button>
                    </div>
                </div>
            `;
        }
        
        html += '</div>';
        tablesContainer.innerHTML = html;
    }

    displayTableData(tableName, data) {
        // Switch to query view and display the data
        this.navigateToView('query');
        
        const queryEditor = document.getElementById('query-editor');
        if (queryEditor) {
            queryEditor.value = `SELECT * FROM ${tableName} LIMIT 100;`;
        }
        
        this.displayQueryResult(data);
    }

    updateQueryHistory(queries) {
        const historyContainer = document.getElementById('query-history');
        if (!historyContainer) return;

        let html = '<div class="query-history-list">';
        
        for (const query of queries || []) {
            html += `
                <div class="query-history-item">
                    <div class="query-preview">${query.sql.substring(0, 100)}...</div>
                    <div class="query-meta">
                        <span class="query-date">${formatDate(query.created_at)}</span>
                        <button data-action="load-query" data-query-id="${query.id}" class="btn btn-sm">Load</button>
                    </div>
                </div>
            `;
        }
        
        html += '</div>';
        historyContainer.innerHTML = html;
    }

    async refreshQueryHistory() {
        try {
            const queries = await this.database.getRecentQueries();
            this.updateQueryHistory(queries);
        } catch (error) {
            console.error('Failed to refresh query history:', error);
        }
    }

    // Utility Methods
    showLoading(message = 'Loading...') {
        const loader = document.getElementById('loading-overlay') || this.createLoader();
        loader.querySelector('.loading-message').textContent = message;
        loader.classList.remove('hidden');
    }

    hideLoading() {
        const loader = document.getElementById('loading-overlay');
        if (loader) {
            loader.classList.add('hidden');
        }
    }

    createLoader() {
        const loader = document.createElement('div');
        loader.id = 'loading-overlay';
        loader.className = 'loading-overlay hidden';
        loader.innerHTML = `
            <div class="loading-content">
                <div class="spinner"></div>
                <div class="loading-message">Loading...</div>
            </div>
        `;
        document.body.appendChild(loader);
        return loader;
    }

    showError(message) {
        this.showNotification(message, 'error');
    }

    showSuccess(message) {
        this.showNotification(message, 'success');
    }

    showInfo(message) {
        this.showNotification(message, 'info');
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <span class="notification-message">${message}</span>
            <button class="notification-close">&times;</button>
        `;

        const container = document.getElementById('notifications') || this.createNotificationContainer();
        container.appendChild(notification);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 5000);

        // Manual close
        notification.querySelector('.notification-close').addEventListener('click', () => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        });
    }

    createNotificationContainer() {
        const container = document.createElement('div');
        container.id = 'notifications';
        container.className = 'notifications-container';
        document.body.appendChild(container);
        return container;
    }
}

// Initialize application when script loads
const app = new AIDatabase();
