// AI Interface for Database Generator - SQLGen Integration
class DatabaseGeneratorAI {
    constructor() {
        // Backend API configuration for SQLGen
        this.baseUrl = window.location.origin;
        this.sqlgenEndpoint = `${this.baseUrl}/api/sqlgen`;
        this.modelPath = '/models/sqlgen.bin';
        this.currentSchema = null;
        this.generationHistory = [];
        this.sqlgenStatus = null;
        this.isModelLoaded = false;
        this.init();
    }

    // Initialize the interface
    async init() {
        await this.initializeSQLGen();
        this.bindEvents();
        this.loadSavedData();
        this.setupAutoSave();
        this.initializeTooltips();
        this.startHealthMonitoring();
        console.log('Database Generator AI Interface initialized with SQLGen');
    }

    // Initialize SQLGen model
    async initializeSQLGen() {
        try {
            this.showModelStatus('Loading SQLGen model...', 'loading');
            
            const response = await fetch(`${this.sqlgenEndpoint}/initialize`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    model_path: this.modelPath,
                    load_on_startup: true,
                    optimization_level: 'balanced'
                })
            });

            if (!response.ok) {
                throw new Error(`Failed to initialize SQLGen: ${response.statusText}`);
            }

            const result = await response.json();
            this.sqlgenStatus = result;
            this.isModelLoaded = result.loaded;
            
            if (this.isModelLoaded) {
                this.showModelStatus('SQLGen ready!', 'ready');
                console.log('SQLGen initialized successfully:', result);
            } else {
                throw new Error('SQLGen failed to load');
            }
            
        } catch (error) {
            console.error('Error initializing SQLGen:', error);
            this.showModelStatus('SQLGen unavailable', 'error');
            this.showNotification('Failed to initialize SQLGen model. Please check if sqlgen.bin exists.', 'error');
        }
    }

    // Show model loading/status
    showModelStatus(message, status) {
        const statusIndicator = document.getElementById('sqlgen-status');
        if (statusIndicator) {
            statusIndicator.className = `model-status ${status}`;
            statusIndicator.innerHTML = `
                <span class="status-icon"></span>
                <span class="status-text">${message}</span>
            `;
        }
    }

    // Start health monitoring for SQLGen
    startHealthMonitoring() {
        // Check SQLGen health every 30 seconds
        setInterval(async () => {
            await this.checkSQLGenHealth();
        }, 30000);
    }

    // Check SQLGen health
    async checkSQLGenHealth() {
        try {
            const response = await fetch(`${this.sqlgenEndpoint}/health`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (response.ok) {
                const health = await response.json();
                this.sqlgenStatus = health;
                this.isModelLoaded = health.loaded && health.status === 'healthy';
                
                if (this.isModelLoaded) {
                    this.showModelStatus(`SQLGen ready (${health.uptime}s uptime)`, 'ready');
                } else {
                    this.showModelStatus('SQLGen degraded', 'warning');
                }
            } else {
                this.isModelLoaded = false;
                this.showModelStatus('SQLGen unavailable', 'error');
            }
        } catch (error) {
            this.isModelLoaded = false;
            this.showModelStatus('SQLGen connection lost', 'error');
        }
    }

    // Bind all event listeners
    bindEvents() {
        // Main generation button
        const generateBtn = document.getElementById('generate-schema');
        if (generateBtn) {
            generateBtn.addEventListener('click', (e) => this.handleGenerate(e));
        }

        // Schema type selector
        const schemaType = document.getElementById('schema-type');
        if (schemaType) {
            schemaType.addEventListener('change', (e) => this.handleSchemaTypeChange(e));
        }

        // Description input with debounce
        const description = document.getElementById('schema-description');
        if (description) {
            description.addEventListener('input', this.debounce((e) => this.handleDescriptionChange(e), 500));
        }

        // Advanced options toggle
        const advancedToggle = document.getElementById('advanced-toggle');
        if (advancedToggle) {
            advancedToggle.addEventListener('click', (e) => this.toggleAdvancedOptions(e));
        }

        // SQLGen specific controls
        const reloadModelBtn = document.getElementById('reload-sqlgen');
        if (reloadModelBtn) {
            reloadModelBtn.addEventListener('click', (e) => this.reloadSQLGen(e));
        }

        const optimizeBtn = document.getElementById('optimize-schema');
        if (optimizeBtn) {
            optimizeBtn.addEventListener('click', (e) => this.optimizeWithSQLGen(e));
        }

        // Export buttons
        const exportBtns = document.querySelectorAll('.export-btn');
        exportBtns.forEach(btn => {
            btn.addEventListener('click', (e) => this.handleExport(e));
        });

        // Clear/Reset button
        const resetBtn = document.getElementById('reset-schema');
        if (resetBtn) {
            resetBtn.addEventListener('click', (e) => this.handleReset(e));
        }

        // Copy to clipboard buttons
        const copyBtns = document.querySelectorAll('.copy-btn');
        copyBtns.forEach(btn => {
            btn.addEventListener('click', (e) => this.copyToClipboard(e));
        });

        // Schema validation
        const validateBtn = document.getElementById('validate-schema');
        if (validateBtn) {
            validateBtn.addEventListener('click', (e) => this.validateSchema(e));
        }
    }

    // Main schema generation handler
    async handleGenerate(event) {
        event.preventDefault();
        
        if (!this.isModelLoaded) {
            this.showNotification('SQLGen model is not loaded. Please wait for initialization or reload.', 'error');
            return;
        }
        
        const description = document.getElementById('schema-description')?.value?.trim();
        const schemaType = document.getElementById('schema-type')?.value || 'mysql';
        const includeIndexes = document.getElementById('include-indexes')?.checked || false;
        const includeSampleData = document.getElementById('include-sample-data')?.checked || false;
        const complexity = document.getElementById('complexity-level')?.value || 'medium';
        const tableCount = document.getElementById('table-count')?.value || 'auto';
        
        if (!description) {
            this.showNotification('Please enter a description for your database schema.', 'warning');
            return;
        }

        this.showLoading(true, 'SQLGen is generating your schema...');
        
        try {
            const schema = await this.generateWithSQLGen({
                description,
                schemaType,
                includeIndexes,
                includeSampleData,
                complexity,
                tableCount
            });

            this.currentSchema = schema;
            this.displaySchema(schema);
            this.addToHistory(schema);
            this.showNotification('Schema generated successfully by SQLGen!', 'success');
            
        } catch (error) {
            console.error('SQLGen generation error:', error);
            this.handleSQLGenError(error);
        } finally {
            this.showLoading(false);
        }
    }

    // Generate schema using SQLGen
    async generateWithSQLGen(params) {
        const requestBody = {
            task: 'generate_schema',
            input: {
                description: params.description,
                database_type: params.schemaType,
                complexity: params.complexity,
                table_count: params.tableCount === 'auto' ? null : parseInt(params.tableCount),
                include_indexes: params.includeIndexes,
                include_sample_data: params.includeSampleData,
                naming_convention: 'snake_case',
                include_timestamps: true,
                include_foreign_keys: true
            },
            options: {
                temperature: 0.7,
                max_tokens: 4000,
                format: 'structured',
                validate_sql: true
            }
        };

        const response = await fetch(`${this.sqlgenEndpoint}/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.error || `SQLGen request failed: ${response.statusText}`);
        }

        const data = await response.json();
        return this.parseSQLGenResponse(data, params);
    }

    // Parse SQLGen response
    parseSQLGenResponse(data, params) {
        try {
            const result = data.result || data;
            
            return {
                id: Date.now(),
                description: params.description,
                type: params.schemaType,
                tables: result.tables || [],
                relationships: result.relationships || [],
                sql: result.sql || result.ddl || '',
                sampleData: result.sample_data || result.dml || '',
                explanation: result.explanation || result.reasoning || '',
                createdAt: new Date().toISOString(),
                model: 'SQLGen',
                confidence: result.confidence || 0.95,
                generation_time: data.generation_time || 0,
                sql_validated: result.sql_valid || false,
                optimization_suggestions: result.optimizations || []
            };
        } catch (error) {
            console.error('Error parsing SQLGen response:', error);
            throw new Error('Failed to parse SQLGen response. The model may have returned invalid data.');
        }
    }

    // Handle SQLGen-specific errors
    handleSQLGenError(error) {
        let message = 'SQLGen failed to generate schema. ';
        
        if (error.message.includes('model_not_loaded')) {
            message += 'The SQLGen model is not loaded. Please reload the model.';
            this.isModelLoaded = false;
            this.showModelStatus('SQLGen not loaded', 'error');
        } else if (error.message.includes('out_of_memory')) {
            message += 'Insufficient memory to process request. Try reducing complexity.';
        } else if (error.message.includes('timeout')) {
            message += 'Generation timed out. Try a simpler description or reload the model.';
        } else if (error.message.includes('invalid_input')) {
            message += 'Invalid input provided. Please check your description and try again.';
        } else {
            message += error.message || 'Unknown error occurred.';
        }
        
        this.showNotification(message, 'error');
    }

    // Reload SQLGen model
    async reloadSQLGen(event) {
        event.preventDefault();
        this.showLoading(true, 'Reloading SQLGen model...');
        
        try {
            const response = await fetch(`${this.sqlgenEndpoint}/reload`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    model_path: this.modelPath,
                    force_reload: true
                })
            });

            if (!response.ok) {
                throw new Error(`Failed to reload SQLGen: ${response.statusText}`);
            }

            const result = await response.json();
            this.sqlgenStatus = result;
            this.isModelLoaded = result.loaded;
            
            if (this.isModelLoaded) {
                this.showModelStatus('SQLGen reloaded successfully!', 'ready');
                this.showNotification('SQLGen model reloaded successfully!', 'success');
            } else {
                throw new Error('SQLGen failed to reload');
            }
        } catch (error) {
            this.showModelStatus('SQLGen reload failed', 'error');
            this.showNotification('Failed to reload SQLGen model.', 'error');
        } finally {
            this.showLoading(false);
        }
    }

    // Optimize schema with SQLGen
    async optimizeWithSQLGen(event) {
        if (!this.currentSchema) {
            this.showNotification('No schema to optimize', 'warning');
            return;
        }

        if (!this.isModelLoaded) {
            this.showNotification('SQLGen model is not available for optimization', 'error');
            return;
        }

        try {
            this.showLoading(true, 'SQLGen is optimizing your schema...');

            const response = await fetch(`${this.sqlgenEndpoint}/optimize`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    task: 'optimize_schema',
                    input: {
                        schema: this.currentSchema,
                        optimization_goals: ['performance', 'maintainability', 'scalability'],
                        preserve_data: true
                    }
                })
            });

            if (!response.ok) {
                throw new Error('Schema optimization failed');
            }

            const result = await response.json();
            const optimizedSchema = this.parseSQLGenResponse(result, {
                description: this.currentSchema.description + ' (Optimized)',
                schemaType: this.currentSchema.type
            });

            this.currentSchema = optimizedSchema;
            this.displaySchema(optimizedSchema);
            this.showNotification('Schema optimized by SQLGen!', 'success');

        } catch (error) {
            this.showNotification('Failed to optimize schema with SQLGen', 'error');
        } finally {
            this.showLoading(false);
        }
    }

    // Display schema with SQLGen-specific information
    displaySchema(schema) {
        this.displayTables(schema.tables);
        this.displaySQL(schema.sql);
        this.displayRelationships(schema.relationships);
        this.displaySQLGenAnalysis(schema);
        this.updateSchemaInfo(schema);
        
        if (schema.sampleData) {
            this.displaySampleData(schema.sampleData);
        }
    }

    // Display SQLGen-specific analysis
    displaySQLGenAnalysis(schema) {
        const container = document.getElementById('sqlgen-analysis');
        if (!container) return;

        container.innerHTML = `
            <div class="sqlgen-analysis-card">
                <h3>SQLGen Analysis</h3>
                
                ${schema.explanation ? `
                    <div class="explanation-section">
                        <h4>Design Reasoning</h4>
                        <p>${schema.explanation}</p>
                    </div>
                ` : ''}
                
                <div class="metrics-section">
                    <div class="metric">
                        <span class="metric-label">Confidence:</span>
                        <span class="metric-value">${Math.round((schema.confidence || 0) * 100)}%</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Generation Time:</span>
                        <span class="metric-value">${schema.generation_time || 0}ms</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">SQL Validated:</span>
                        <span class="metric-value ${schema.sql_validated ? 'valid' : 'invalid'}">
                            ${schema.sql_validated ? 'Yes' : 'No'}
                        </span>
                    </div>
                </div>
                
                ${schema.optimization_suggestions && schema.optimization_suggestions.length > 0 ? `
                    <div class="suggestions-section">
                        <h4>Optimization Suggestions</h4>
                        <ul>
                            ${schema.optimization_suggestions.map(suggestion => `
                                <li>${suggestion}</li>
                            `).join('')}
                        </ul>
                    </div>
                ` : ''}
            </div>
        `;
    }

    // Display tables with SQLGen enhancements
    displayTables(tables) {
        const container = document.getElementById('tables-container');
        if (!container) return;

        container.innerHTML = '';

        tables.forEach(table => {
            const tableCard = document.createElement('div');
            tableCard.className = 'card table-card';
            tableCard.innerHTML = `
                <div class="card-header">
                    <h3 class="card-title">${table.name}</h3>
                    <div class="table-actions">
                        <button class="btn btn-secondary btn-sm" onclick="dbGenerator.editTableWithSQLGen('${table.name}')">
                            Edit with SQLGen
                        </button>
                        <button class="btn btn-secondary btn-sm" onclick="dbGenerator.optimizeTableWithSQLGen('${table.name}')">
                            Optimize
                        </button>
                    </div>
                </div>
                <div class="table-container">
                    <table>
                        <thead>
                            <tr>
                                <th>Column</th>
                                <th>Type</th>
                                <th>Constraints</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${table.columns.map(col => `
                                <tr>
                                    <td>${col.name}</td>
                                    <td>${col.type}</td>
                                    <td>${col.constraints || '-'}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
                ${table.indexes ? `
                    <div class="indexes-section">
                        <h4>Indexes</h4>
                        <ul>
                            ${table.indexes.map(index => `<li>${index}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
                ${table.estimated_rows ? `
                    <div class="table-stats">
                        <span class="stat">Estimated Rows: ${table.estimated_rows}</span>
                        <span class="stat">Storage: ${table.estimated_storage || 'Unknown'}</span>
                    </div>
                ` : ''}
            `;
            container.appendChild(tableCard);
        });
    }

    // Enhanced schema info with SQLGen details
    updateSchemaInfo(schema) {
        const info = document.getElementById('schema-info');
        if (!info) return;

        info.innerHTML = `
            <div class="schema-stats">
                <div class="stat">
                    <span class="stat-label">Tables:</span>
                    <span class="stat-value">${schema.tables.length}</span>
                </div>
                <div class="stat">
                    <span class="stat-label">Type:</span>
                    <span class="stat-value">${schema.type.toUpperCase()}</span>
                </div>
                <div class="stat">
                    <span class="stat-label">AI Model:</span>
                    <span class="stat-value">SQLGen</span>
                </div>
                <div class="stat">
                    <span class="stat-label">Confidence:</span>
                    <span class="stat-value">${Math.round((schema.confidence || 0) * 100)}%</span>
                </div>
                <div class="stat">
                    <span class="stat-label">Generated:</span>
                    <span class="stat-value">${new Date(schema.createdAt).toLocaleString()}</span>
                </div>
            </div>
        `;
    }

    // SQLGen-specific table operations
    async editTableWithSQLGen(tableName) {
        if (!this.isModelLoaded) {
            this.showNotification('SQLGen not available for table editing', 'error');
            return;
        }

        const newDescription = prompt(`Describe how you want to modify the ${tableName} table:`);
        if (!newDescription) return;

        try {
            this.showLoading(true, 'SQLGen is modifying the table...');

            const response = await fetch(`${this.sqlgenEndpoint}/modify-table`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    table_name: tableName,
                    current_schema: this.currentSchema,
                    modification_request: newDescription
                })
            });

            if (response.ok) {
                const result = await response.json();
                this.currentSchema = this.parseSQLGenResponse(result, {
                    description: this.currentSchema.description,
                    schemaType: this.currentSchema.type
                });
                this.displaySchema(this.currentSchema);
                this.showNotification('Table modified successfully!', 'success');
            } else {
                throw new Error('Table modification failed');
            }
        } catch (error) {
            this.showNotification('Failed to modify table with SQLGen', 'error');
        } finally {
            this.showLoading(false);
        }
    }

    async optimizeTableWithSQLGen(tableName) {
        if (!this.isModelLoaded) {
            this.showNotification('SQLGen not available for optimization', 'error');
            return;
        }

        try {
            this.showLoading(true, `SQLGen is optimizing ${tableName}...`);

            const response = await fetch(`${this.sqlgenEndpoint}/optimize-table`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    table_name: tableName,
                    current_schema: this.currentSchema
                })
            });

            if (response.ok) {
                const result = await response.json();
                this.displayOptimizationSuggestions(result.suggestions, tableName);
                this.showNotification(`Optimization suggestions generated for ${tableName}!`, 'success');
            } else {
                throw new Error('Table optimization failed');
            }
        } catch (error) {
            this.showNotification('Failed to optimize table', 'error');
        } finally {
            this.showLoading(false);
        }
    }

    displayOptimizationSuggestions(suggestions, tableName) {
        const container = document.getElementById('optimization-suggestions');
        if (!container) return;

        container.innerHTML = `
            <div class="optimization-card">
                <h3>Optimization Suggestions for ${tableName}</h3>
                <ul>
                    ${suggestions.map(suggestion => `
                        <li>
                            <strong>${suggestion.type}:</strong> ${suggestion.description}
                            ${suggestion.sql ? `<pre><code>${suggestion.sql}</code></pre>` : ''}
                        </li>
                    `).join('')}
                </ul>
            </div>
        `;
    }

    // Enhanced loading with SQLGen context
    showLoading(show, message = 'SQLGen is processing...') {
        const btn = document.getElementById('generate-schema');
        const loader = document.getElementById('loading-indicator');
        const status = document.getElementById('generation-status');
        
        if (btn) {
            btn.disabled = show;
            btn.innerHTML = show ? 
                '<span class="loading"></span> ' + message : 
                'Generate with SQLGen';
        }
        
        if (loader) {
            loader.style.display = show ? 'block' : 'none';
        }

        if (status && show) {
            status.innerHTML = `
                <div class="status-message sqlgen-status">
                    <span class="loading"></span>
                    ${message}
                    <br><small>SQLGen is analyzing your requirements...</small>
                </div>
            `;
        } else if (status) {
            status.innerHTML = '';
        }
    }

    // Continue with other methods...
    handleDescriptionChange(event) {
        const description = event.target.value;
        const wordCount = description.trim().split(/\s+/).length;
        
        const counter = document.getElementById('description-counter');
        if (counter) {
            counter.textContent = `${wordCount} words`;
        }

        // SQLGen-specific suggestions
        this.showSQLGenSuggestions(description);
    }

    showSQLGenSuggestions(description) {
        const suggestions = this.getSQLGenSuggestions(description.toLowerCase());
        const container = document.getElementById('suggestions-container');
        
        if (!container || suggestions.length === 0) return;

        container.innerHTML = `
            <h4>SQLGen Suggestions:</h4>
            <div class="suggestions-list">
                ${suggestions.map(suggestion => `
                    <button class="suggestion-btn sqlgen-suggestion" onclick="dbGenerator.applySuggestion('${suggestion}')">
                        ${suggestion}
                    </button>
                `).join('')}
            </div>
        `;
    }

    getSQLGenSuggestions(description) {
        const suggestions = [];
        const sqlgenKeywords = {
            'user': ['Add user authentication system', 'Include user roles and permissions', 'Add user profile management'],
            'product': ['Add product catalog structure', 'Include inventory tracking', 'Add product categorization'],
            'order': ['Add order processing workflow', 'Include payment tracking', 'Add order status management'],
            'blog': ['Add content management system', 'Include SEO optimization fields', 'Add comment moderation'],
            'inventory': ['Add stock level monitoring', 'Include supplier management', 'Add automated reordering'],
            'financial': ['Add transaction logging', 'Include audit trail', 'Add compliance reporting'],
            'analytics': ['Add event tracking', 'Include performance metrics', 'Add data aggregation tables']
        };

        Object.keys(sqlgenKeywords).forEach(key => {
            if (description.includes(key)) {
                suggestions.push(...sqlgenKeywords[key]);
            }
        });

        return [...new Set(suggestions)].slice(0, 3);
    }

    // Rest of the utility methods remain the same but with SQLGen branding
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type} sqlgen-notification`;
        notification.innerHTML = `
            <span class="notification-icon">⚡</span>
            <span class="notification-text">${message}</span>
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 4000);
    }

    // Continue with remaining methods...
    handleSchemaTypeChange(event) {
        const selectedType = event.target.value;
        this.updateAdvancedOptions(selectedType);
        this.showNotification(`SQLGen configured for ${selectedType.toUpperCase()}`, 'info');
    }

    updateAdvancedOptions(schemaType) {
        const advancedContainer = document.getElementById('advanced-options');
        if (!advancedContainer) return;

        const postgresOptions = advancedContainer.querySelectorAll('.postgres-only');
        const mysqlOptions = advancedContainer.querySelectorAll('.mysql-only');

        postgresOptions.forEach(option => {
            option.style.display = schemaType === 'postgresql' ? 'block' : 'none';
        });

        mysqlOptions.forEach(option => {
            option.style.display = schemaType === 'mysql' ? 'block' : 'none';
        });
    }

    toggleAdvancedOptions(event) {
        event.preventDefault();
        const container = document.getElementById('advanced-options');
        const toggle = event.target;
        
        if (container.style.display === 'none' || !container.style.display) {
            container.style.display = 'block';
            toggle.textContent = 'Hide Advanced Options';
        } else {
            container.style.display = 'none';
            toggle.textContent = 'Show Advanced Options';
        }
    }

    handleExport(event) {
        if (!this.currentSchema) {
            this.showNotification('No schema to export', 'warning');
            return;
        }

        const format = event.target.dataset.format;
        
        switch (format) {
            case 'sql':
                this.exportSQL();
                break;
            case 'json':
                this.exportJSON();
                break;
            case 'sqlgen':
                this.exportSQLGenFormat();
                break;
            default:
                this.showNotification('Export format not supported', 'error');
        }
    }

    exportSQLGenFormat() {
        const sqlgenData = {
            version: '1.0',
            generator: 'SQLGen',
            schema: this.currentSchema,
            metadata: {
                exported_at: new Date().toISOString(),
                sqlgen_version: this.sqlgenStatus?.version || 'unknown'
            }
        };
        
        const blob = new Blob([JSON.stringify(sqlgenData, null, 2)], { 
            type: 'application/json' 
        });
        this.downloadFile(blob, 'schema_sqlgen_format.json');
    }

    exportSQL() {
        const blob = new Blob([this.currentSchema.sql], { type: 'text/sql' });
        this.downloadFile(blob, 'sqlgen_schema.sql');
    }

    exportJSON() {
        const jsonData = JSON.stringify(this.currentSchema, null, 2);
        const blob = new Blob([jsonData], { type: 'application/json' });
        this.downloadFile(blob, 'sqlgen_schema.json');
    }

    downloadFile(blob, filename) {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        this.showNotification(`Downloaded ${filename}`, 'success');
    }

    async copyToClipboard(event) {
        const text = event.target.dataset.copy || event.target.textContent;
        
        try {
            await navigator.clipboard.writeText(text);
            this.showNotification('Copied to clipboard!', 'success');
        } catch (error) {
            const textArea = document.createElement('textarea');
            textArea.value = text;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            this.showNotification('Copied to clipboard!', 'success');
        }
    }

    handleReset(event) {
        if (confirm('Are you sure you want to clear the current schema?')) {
            this.currentSchema = null;
            document.getElementById('schema-description').value = '';
            document.getElementById('tables-container').innerHTML = '';
            document.getElementById('sql-output').innerHTML = '';
            document.getElementById('relationships-container').innerHTML = '';
            document.getElementById('sqlgen-analysis').innerHTML = '';
            this.showNotification('Schema cleared', 'info');
        }
    }

    validateSchema(event) {
        if (!this.currentSchema) {
            this.showNotification('No schema to validate', 'warning');
            return;
        }

        if (!this.isModelLoaded) {
            // Fallback validation without SQLGen
            const issues = this.findSchemaIssues(this.currentSchema);
            this.displayValidationResults(issues);
            return;
        }

        this.validateWithSQLGen();
    }

    async validateWithSQLGen() {
        try {
            this.showLoading(true, 'SQLGen is validating your schema...');

            const response = await fetch(`${this.sqlgenEndpoint}/validate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    task: 'validate_schema',
                    input: {
                        schema: this.currentSchema,
                        strict_mode: true,
                        check_performance: true,
                        check_best_practices: true
                    }
                })
            });

            if (response.ok) {
                const result = await response.json();
                this.displaySQLGenValidationResults(result);
                this.showNotification('Schema validation completed by SQLGen!', 'success');
            } else {
                throw new Error('Validation failed');
            }
        } catch (error) {
            this.showNotification('SQLGen validation failed, using fallback validation', 'warning');
            const issues = this.findSchemaIssues(this.currentSchema);
            this.displayValidationResults(issues);
        } finally {
            this.showLoading(false);
        }
    }

    displaySQLGenValidationResults(result) {
        const container = document.getElementById('validation-results');
        if (!container) return;

        const validation = result.validation || result;
        const score = validation.overall_score || 85;
        const issues = validation.issues || [];
        const suggestions = validation.suggestions || [];

        container.innerHTML = `
            <div class="sqlgen-validation-results">
                <div class="validation-header">
                    <h3>SQLGen Schema Validation</h3>
                    <div class="validation-score ${score >= 90 ? 'excellent' : score >= 70 ? 'good' : 'needs-improvement'}">
                        <span class="score-value">${score}</span>
                        <span class="score-label">/100</span>
                    </div>
                </div>

                ${issues.length > 0 ? `
                    <div class="validation-issues">
                        <h4>Issues Found (${issues.length})</h4>
                        ${issues.map(issue => `
                            <div class="validation-issue ${issue.severity}">
                                <div class="issue-header">
                                    <span class="issue-type">${issue.type}</span>
                                    <span class="issue-severity">${issue.severity}</span>
                                </div>
                                <div class="issue-message">${issue.message}</div>
                                ${issue.table ? `<div class="issue-location">Table: ${issue.table}</div>` : ''}
                                ${issue.column ? `<div class="issue-location">Column: ${issue.column}</div>` : ''}
                                ${issue.suggestion ? `<div class="issue-suggestion">💡 ${issue.suggestion}</div>` : ''}
                            </div>
                        `).join('')}
                    </div>
                ` : ''}

                ${suggestions.length > 0 ? `
                    <div class="validation-suggestions">
                        <h4>Optimization Suggestions</h4>
                        ${suggestions.map(suggestion => `
                            <div class="suggestion-item">
                                <div class="suggestion-type">${suggestion.category}</div>
                                <div class="suggestion-text">${suggestion.description}</div>
                                ${suggestion.impact ? `<div class="suggestion-impact">Expected Impact: ${suggestion.impact}</div>` : ''}
                            </div>
                        `).join('')}
                    </div>
                ` : ''}

                <div class="validation-summary">
                    <div class="summary-item">
                        <span class="label">SQL Syntax:</span>
                        <span class="value ${validation.sql_valid ? 'valid' : 'invalid'}">
                            ${validation.sql_valid ? 'Valid' : 'Invalid'}
                        </span>
                    </div>
                    <div class="summary-item">
                        <span class="label">Performance:</span>
                        <span class="value">${validation.performance_rating || 'Good'}</span>
                    </div>
                    <div class="summary-item">
                        <span class="label">Best Practices:</span>
                        <span class="value">${validation.best_practices_score || 85}%</span>
                    </div>
                </div>
            </div>
        `;
    }

    findSchemaIssues(schema) {
        const issues = [];

        schema.tables.forEach(table => {
            const hasPrimaryKey = table.columns.some(col => 
                col.constraints && col.constraints.includes('PRIMARY KEY')
            );
            if (!hasPrimaryKey) {
                issues.push({
                    type: 'warning',
                    table: table.name,
                    message: 'No primary key defined'
                });
            }

            const hasTimestamps = table.columns.some(col => 
                col.name === 'created_at' || col.name === 'updated_at'
            );
            if (!hasTimestamps) {
                issues.push({
                    type: 'info',
                    table: table.name,
                    message: 'Consider adding timestamp columns'
                });
            }
        });

        return issues;
    }

    displayValidationResults(issues) {
        const container = document.getElementById('validation-results');
        if (!container) return;

        if (issues.length === 0) {
            container.innerHTML = `
                <div class="validation-success">
                    ✓ Schema validation passed with no issues!
                </div>
            `;
            return;
        }

        container.innerHTML = `
            <div class="validation-issues">
                <h4>Validation Results (${issues.length} issues found)</h4>
                ${issues.map(issue => `
                    <div class="validation-issue ${issue.type}">
                        <strong>${issue.table}:</strong> ${issue.message}
                    </div>
                `).join('')}
            </div>
        `;
    }

    displayRelationships(relationships) {
        const container = document.getElementById('relationships-container');
        if (!container || !relationships) return;

        container.innerHTML = '<h3>Table Relationships</h3>';
        
        relationships.forEach(rel => {
            const relDiv = document.createElement('div');
            relDiv.className = 'relationship-item';
            relDiv.innerHTML = `
                <span class="table-name">${rel.from}</span>
                <span class="relationship-type">${rel.type}</span>
                <span class="table-name">${rel.to}</span>
                ${rel.column ? `<span class="relationship-column">via ${rel.column}</span>` : ''}
            `;
            container.appendChild(relDiv);
        });
    }

    displaySampleData(sampleData) {
        const container = document.getElementById('sample-data-container');
        if (!container || !sampleData) return;

        container.innerHTML = `
            <div class="code-output">
                <div class="code-header">
                    <span>SQLGen Sample Data</span>
                    <button class="btn btn-secondary btn-sm copy-btn" data-copy="${this.escapeHtml(sampleData)}">
                        Copy Sample Data
                    </button>
                </div>
                <pre><code>${this.escapeHtml(sampleData)}</code></pre>
            </div>
        `;

        const copyBtn = container.querySelector('.copy-btn');
        if (copyBtn) {
            copyBtn.addEventListener('click', (e) => this.copyToClipboard(e));
        }
    }

    displaySQL(sql) {
        const container = document.getElementById('sql-output');
        if (!container) return;

        container.innerHTML = `
            <div class="code-output">
                <div class="code-header">
                    <span>SQLGen Generated SQL</span>
                    <div class="code-actions">
                        <button class="btn btn-secondary btn-sm copy-btn" data-copy="${this.escapeHtml(sql)}">
                            Copy SQL
                        </button>
                        <button class="btn btn-secondary btn-sm" onclick="dbGenerator.formatSQLWithSQLGen()">
                            Format
                        </button>
                        <button class="btn btn-secondary btn-sm" onclick="dbGenerator.validateSQL()">
                            Validate
                        </button>
                    </div>
                </div>
                <pre><code class="sql">${this.escapeHtml(sql)}</code></pre>
            </div>
        `;

        const copyBtn = container.querySelector('.copy-btn');
        if (copyBtn) {
            copyBtn.addEventListener('click', (e) => this.copyToClipboard(e));
        }
    }

    async formatSQLWithSQLGen() {
        if (!this.currentSchema || !this.isModelLoaded) {
            this.showNotification('SQLGen not available for formatting', 'warning');
            return;
        }

        try {
            const response = await fetch(`${this.sqlgenEndpoint}/format`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    sql: this.currentSchema.sql,
                    style: 'standard'
                })
            });

            if (response.ok) {
                const result = await response.json();
                this.currentSchema.sql = result.formatted_sql;
                this.displaySQL(this.currentSchema.sql);
                this.showNotification('SQL formatted by SQLGen!', 'success');
            }
        } catch (error) {
            this.showNotification('Failed to format SQL', 'error');
        }
    }

    addToHistory(schema) {
        this.generationHistory.unshift({
            ...schema,
            timestamp: Date.now()
        });
        
        if (this.generationHistory.length > 10) {
            this.generationHistory = this.generationHistory.slice(0, 10);
        }
        
        this.updateHistoryDisplay();
        this.saveToStorage();
    }

    updateHistoryDisplay() {
        const container = document.getElementById('history-container');
        if (!container) return;

        container.innerHTML = `
            <h3>Recent SQLGen Generations</h3>
            ${this.generationHistory.map((item, index) => `
                <div class="history-item sqlgen-history" onclick="dbGenerator.loadFromHistory(${index})">
                    <div class="history-description">${item.description.substring(0, 50)}...</div>
                    <div class="history-meta">
                        ${new Date(item.timestamp).toLocaleDateString()} - 
                        SQLGen - 
                        ${item.tables.length} tables - 
                        ${Math.round((item.confidence || 0) * 100)}% confidence
                    </div>
                </div>
            `).join('')}
        `;
    }

    loadFromHistory(index) {
        const item = this.generationHistory[index];
        if (item) {
            this.currentSchema = item;
            this.displaySchema(item);
            document.getElementById('schema-description').value = item.description;
            this.showNotification('SQLGen schema loaded from history', 'success');
        }
    }

    saveToStorage() {
        try {
            const data = {
                history: this.generationHistory,
                currentSchema: this.currentSchema,
                sqlgenStatus: this.sqlgenStatus
            };
            this.sessionData = data;
        } catch (error) {
            console.log('Storage not available');
        }
    }

    loadSavedData() {
        try {
            if (this.sessionData) {
                this.generationHistory = this.sessionData.history || [];
                this.currentSchema = this.sessionData.currentSchema;
                this.sqlgenStatus = this.sessionData.sqlgenStatus;
                this.updateHistoryDisplay();
            }
        } catch (error) {
            console.log('No saved data found');
        }
    }

    setupAutoSave() {
        setInterval(() => {
            this.saveToStorage();
        }, 30000);
    }

    initializeTooltips() {
        const tooltips = document.querySelectorAll('[data-tooltip]');
        tooltips.forEach(element => {
            element.addEventListener('mouseenter', this.showTooltip.bind(this));
            element.addEventListener('mouseleave', this.hideTooltip.bind(this));
        });
    }

    showTooltip(event) {
        const text = event.target.dataset.tooltip;
        const tooltip = document.createElement('div');
        tooltip.className = 'tooltip sqlgen-tooltip';
        tooltip.textContent = text;
        document.body.appendChild(tooltip);
        
        const rect = event.target.getBoundingClientRect();
        tooltip.style.left = rect.left + 'px';
        tooltip.style.top = (rect.top - 30) + 'px';
        
        this.currentTooltip = tooltip;
    }

    hideTooltip() {
        if (this.currentTooltip) {
            this.currentTooltip.remove();
            this.currentTooltip = null;
        }
    }

    applySuggestion(suggestion) {
        const description = document.getElementById('schema-description');
        if (description) {
            description.value += ` ${suggestion}`;
            description.dispatchEvent(new Event('input'));
        }
    }

    // Utility functions
    debounce(func, wait) {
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

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, m => map[m]);
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.dbGenerator = new DatabaseGeneratorAI();
});

// Global utility functions for SQLGen integration
window.sqlgenUtils = {
    editTableWithSQLGen: (tableName) => {
        window.dbGenerator.editTableWithSQLGen(tableName);
    },
    
    optimizeTableWithSQLGen: (tableName) => {
        window.dbGenerator.optimizeTableWithSQLGen(tableName);
    },
    
    formatSQLWithSQLGen: () => {
        window.dbGenerator.formatSQLWithSQLGen();
    },
    
    reloadSQLGen: () => {
        const event = { preventDefault: () => {} };
        window.dbGenerator.reloadSQLGen(event);
    },
    
    checkSQLGenHealth: () => {
        window.dbGenerator.checkSQLGenHealth();
    }
};

// Make utility functions available globally
Object.assign(window.dbGenerator || {}, window.sqlgenUtils);
