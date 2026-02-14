// Frontend Database Operations Handler
class DatabaseHandler {
    constructor(apiClient) {
        this.apiClient = apiClient;
        this.cache = new Map();
        this.cacheTimeout = 5 * 60 * 1000; // 5 minutes
        this.queryHistory = [];
        this.maxHistorySize = 100;
    }

    // Schema Operations
    async getSchema() {
        const cacheKey = 'database_schema';
        const cached = this.getFromCache(cacheKey);
        
        if (cached) {
            return cached;
        }

        try {
            const schema = await this.apiClient.get('/database/schema');
            this.setCache(cacheKey, schema);
            return schema;
        } catch (error) {
            console.error('Failed to fetch database schema:', error);
            throw new Error('Unable to retrieve database schema');
        }
    }

    async refreshSchema() {
        this.clearCache('database_schema');
        return await this.getSchema();
    }

    // Table Operations
    async getTables() {
        const cacheKey = 'database_tables';
        const cached = this.getFromCache(cacheKey);
        
        if (cached) {
            return cached;
        }

        try {
            const tables = await this.apiClient.get('/database/tables');
            this.setCache(cacheKey, tables);
            return tables;
        } catch (error) {
            console.error('Failed to fetch tables:', error);
            throw new Error('Unable to retrieve database tables');
        }
    }

    async getTableInfo(tableName) {
        if (!tableName) {
            throw new Error('Table name is required');
        }

        const cacheKey = `table_info_${tableName}`;
        const cached = this.getFromCache(cacheKey);
        
        if (cached) {
            return cached;
        }

        try {
            const tableInfo = await this.apiClient.get(`/database/tables/${tableName}/info`);
            this.setCache(cacheKey, tableInfo);
            return tableInfo;
        } catch (error) {
            console.error(`Failed to fetch table info for ${tableName}:`, error);
            throw new Error(`Unable to retrieve information for table: ${tableName}`);
        }
    }

    async getTableData(tableName, options = {}) {
        if (!tableName) {
            throw new Error('Table name is required');
        }

        const {
            limit = 100,
            offset = 0,
            orderBy = null,
            orderDirection = 'ASC',
            filters = {}
        } = options;

        try {
            const params = new URLSearchParams({
                limit: limit.toString(),
                offset: offset.toString()
            });

            if (orderBy) {
                params.append('orderBy', orderBy);
                params.append('orderDirection', orderDirection);
            }

            // Add filters
            Object.entries(filters).forEach(([key, value]) => {
                if (value !== null && value !== undefined && value !== '') {
                    params.append(`filter_${key}`, value);
                }
            });

            const data = await this.apiClient.get(`/database/tables/${tableName}/data?${params}`);
            return {
                data: data.rows || [],
                total: data.total || 0,
                columns: data.columns || [],
                tableName
            };
        } catch (error) {
            console.error(`Failed to fetch table data for ${tableName}:`, error);
            throw new Error(`Unable to retrieve data from table: ${tableName}`);
        }
    }

    async getTableColumns(tableName) {
        if (!tableName) {
            throw new Error('Table name is required');
        }

        const cacheKey = `table_columns_${tableName}`;
        const cached = this.getFromCache(cacheKey);
        
        if (cached) {
            return cached;
        }

        try {
            const columns = await this.apiClient.get(`/database/tables/${tableName}/columns`);
            this.setCache(cacheKey, columns);
            return columns;
        } catch (error) {
            console.error(`Failed to fetch columns for ${tableName}:`, error);
            throw new Error(`Unable to retrieve columns for table: ${tableName}`);
        }
    }

    // Query Operations
    async executeQuery(sql, options = {}) {
        if (!sql || typeof sql !== 'string') {
            throw new Error('Valid SQL query is required');
        }

        const {
            timeout = 30000, // 30 seconds
            explain = false,
            dryRun = false
        } = options;

        try {
            const payload = {
                sql: sql.trim(),
                options: {
                    timeout,
                    explain,
                    dryRun
                }
            };

            const startTime = Date.now();
            const result = await this.apiClient.post('/database/query', payload);
            const executionTime = Date.now() - startTime;

            // Add execution metadata
            const processedResult = {
                ...result,
                executionTime,
                sql,
                timestamp: new Date().toISOString()
            };

            // Add to history if successful and not a dry run
            if (!dryRun && !result.error) {
                this.addToQueryHistory(sql, processedResult);
            }

            return processedResult;
        } catch (error) {
            console.error('Query execution failed:', error);
            
            // Add failed query to history for debugging
            const failedResult = {
                error: error.message,
                sql,
                timestamp: new Date().toISOString(),
                executionTime: 0
            };
            this.addToQueryHistory(sql, failedResult);
            
            throw new Error(`Query execution failed: ${error.message}`);
        }
    }

    async validateQuery(sql) {
        if (!sql || typeof sql !== 'string') {
            throw new Error('Valid SQL query is required');
        }

        try {
            const result = await this.apiClient.post('/database/query/validate', { sql: sql.trim() });
            return {
                valid: result.valid || false,
                errors: result.errors || [],
                warnings: result.warnings || [],
                suggestions: result.suggestions || []
            };
        } catch (error) {
            console.error('Query validation failed:', error);
            return {
                valid: false,
                errors: [error.message],
                warnings: [],
                suggestions: []
            };
        }
    }

    async explainQuery(sql) {
        if (!sql || typeof sql !== 'string') {
            throw new Error('Valid SQL query is required');
        }

        try {
            const result = await this.apiClient.post('/database/query/explain', { sql: sql.trim() });
            return result;
        } catch (error) {
            console.error('Query explanation failed:', error);
            throw new Error(`Unable to explain query: ${error.message}`);
        }
    }

    // Query History Operations
    addToQueryHistory(sql, result) {
        const historyItem = {
            id: generateId(),
            sql,
            result,
            timestamp: new Date().toISOString(),
            success: !result.error
        };

        this.queryHistory.unshift(historyItem);

        // Limit history size
        if (this.queryHistory.length > this.maxHistorySize) {
            this.queryHistory = this.queryHistory.slice(0, this.maxHistorySize);
        }

        // Store in localStorage if available
        this.saveHistoryToStorage();
    }

    getQueryHistory(limit = 10) {
        return this.queryHistory.slice(0, limit);
    }

    clearQueryHistory() {
        this.queryHistory = [];
        this.saveHistoryToStorage();
    }

    getQueryById(id) {
        return this.queryHistory.find(query => query.id === id);
    }

    async getRecentQueries(limit = 20) {
        try {
            const queries = await this.apiClient.get(`/database/queries/recent?limit=${limit}`);
            return queries;
        } catch (error) {
            console.error('Failed to fetch recent queries:', error);
            // Fallback to local history
            return this.getQueryHistory(limit);
        }
    }

    async saveQuery(name, sql, description = '') {
        if (!name || !sql) {
            throw new Error('Query name and SQL are required');
        }

        try {
            const savedQuery = await this.apiClient.post('/database/queries/save', {
                name: name.trim(),
                sql: sql.trim(),
                description: description.trim()
            });
            
            // Clear cache to refresh saved queries list
            this.clearCache('saved_queries');
            
            return savedQuery;
        } catch (error) {
            console.error('Failed to save query:', error);
            throw new Error(`Unable to save query: ${error.message}`);
        }
    }

    async getSavedQueries() {
        const cacheKey = 'saved_queries';
        const cached = this.getFromCache(cacheKey);
        
        if (cached) {
            return cached;
        }

        try {
            const queries = await this.apiClient.get('/database/queries/saved');
            this.setCache(cacheKey, queries);
            return queries;
        } catch (error) {
            console.error('Failed to fetch saved queries:', error);
            throw new Error('Unable to retrieve saved queries');
        }
    }

    async deleteQuery(queryId) {
        if (!queryId) {
            throw new Error('Query ID is required');
        }

        try {
            await this.apiClient.delete(`/database/queries/${queryId}`);
            this.clearCache('saved_queries');
            return true;
        } catch (error) {
            console.error(`Failed to delete query ${queryId}:`, error);
            throw new Error('Unable to delete query');
        }
    }

    async saveQueryToHistory(sql, result) {
        // This saves to server-side history
        try {
            await this.apiClient.post('/database/queries/history', {
                sql: sql.trim(),
                result: {
                    rowCount: result.data?.length || 0,
                    executionTime: result.executionTime || 0,
                    success: !result.error
                }
            });
        } catch (error) {
            console.error('Failed to save query to server history:', error);
            // Continue silently - local history still works
        }
    }

    // Database Statistics
    async getDatabaseStats() {
        const cacheKey = 'database_stats';
        const cached = this.getFromCache(cacheKey);
        
        if (cached) {
            return cached;
        }

        try {
            const stats = await this.apiClient.get('/database/stats');
            this.setCache(cacheKey, stats, 60000); // Cache for 1 minute only
            return stats;
        } catch (error) {
            console.error('Failed to fetch database stats:', error);
            // Return default stats
            return {
                tableCount: 0,
                queriestoday: 0,
                totalRecords: 0,
                aiInteractions: 0
            };
        }
    }

    // Connection Operations
    async testConnection() {
        try {
            const result = await this.apiClient.get('/database/connection/test');
            return result.connected || false;
        } catch (error) {
            console.error('Connection test failed:', error);
            return false;
        }
    }

    async getConnectionInfo() {
        try {
            const info = await this.apiClient.get('/database/connection/info');
            return info;
        } catch (error) {
            console.error('Failed to get connection info:', error);
            throw new Error('Unable to retrieve connection information');
        }
    }

    // Search Operations
    async searchTables(searchTerm) {
        if (!searchTerm || typeof searchTerm !== 'string') {
            return [];
        }

        try {
            const results = await this.apiClient.get(`/database/search/tables?q=${encodeURIComponent(searchTerm.trim())}`);
            return results;
        } catch (error) {
            console.error('Table search failed:', error);
            return [];
        }
    }

    async searchColumns(searchTerm, tableName = null) {
        if (!searchTerm || typeof searchTerm !== 'string') {
            return [];
        }

        try {
            const params = new URLSearchParams({ q: searchTerm.trim() });
            if (tableName) {
                params.append('table', tableName);
            }

            const results = await this.apiClient.get(`/database/search/columns?${params}`);
            return results;
        } catch (error) {
            console.error('Column search failed:', error);
            return [];
        }
    }

    async searchData(searchTerm, options = {}) {
        if (!searchTerm || typeof searchTerm !== 'string') {
            return [];
        }

        const {
            tables = [],
            columns = [],
            limit = 50,
            caseSensitive = false
        } = options;

        try {
            const payload = {
                searchTerm: searchTerm.trim(),
                tables,
                columns,
                limit,
                caseSensitive
            };

            const results = await this.apiClient.post('/database/search/data', payload);
            return results;
        } catch (error) {
            console.error('Data search failed:', error);
            return [];
        }
    }

    // Export Operations
    async exportTable(tableName, format = 'csv', options = {}) {
        if (!tableName) {
            throw new Error('Table name is required');
        }

        const validFormats = ['csv', 'json', 'xlsx'];
        if (!validFormats.includes(format)) {
            throw new Error(`Unsupported export format: ${format}`);
        }

        try {
            const params = new URLSearchParams({
                format,
                ...options
            });

            const response = await this.apiClient.get(`/database/tables/${tableName}/export?${params}`, {
                responseType: 'blob'
            });

            // Create download link
            const blob = new Blob([response], { 
                type: format === 'csv' ? 'text/csv' : 
                      format === 'json' ? 'application/json' : 
                      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            });
            
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = `${tableName}.${format}`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);

            return true;
        } catch (error) {
            console.error(`Failed to export table ${tableName}:`, error);
            throw new Error(`Unable to export table: ${tableName}`);
        }
    }

    async exportQueryResult(sql, format = 'csv', filename = null) {
        if (!sql) {
            throw new Error('SQL query is required');
        }

        const validFormats = ['csv', 'json', 'xlsx'];
        if (!validFormats.includes(format)) {
            throw new Error(`Unsupported export format: ${format}`);
        }

        try {
            const payload = {
                sql: sql.trim(),
                format
            };

            const response = await this.apiClient.post('/database/query/export', payload, {
                responseType: 'blob'
            });

            // Create download link
            const blob = new Blob([response], { 
                type: format === 'csv' ? 'text/csv' : 
                      format === 'json' ? 'application/json' : 
                      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            });
            
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = filename || `query_result.${format}`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            window.URL.revokeObjectURL(url);

            return true;
        } catch (error) {
            console.error('Failed to export query result:', error);
            throw new Error('Unable to export query result');
        }
    }

    // Cache Management
    getFromCache(key) {
        const cached = this.cache.get(key);
        if (!cached) return null;

        const { data, timestamp, ttl } = cached;
        const now = Date.now();

        if (now - timestamp > ttl) {
            this.cache.delete(key);
            return null;
        }

        return data;
    }

    setCache(key, data, ttl = this.cacheTimeout) {
        this.cache.set(key, {
            data,
            timestamp: Date.now(),
            ttl
        });
    }

    clearCache(key = null) {
        if (key) {
            this.cache.delete(key);
        } else {
            this.cache.clear();
        }
    }

    getCacheStats() {
        return {
            size: this.cache.size,
            keys: Array.from(this.cache.keys())
        };
    }

    // Local Storage Operations
    saveHistoryToStorage() {
        if (typeof Storage !== 'undefined') {
            try {
                localStorage.setItem('ai_database_query_history', JSON.stringify(this.queryHistory));
            } catch (error) {
                console.warn('Failed to save query history to localStorage:', error);
            }
        }
    }

    loadHistoryFromStorage() {
        if (typeof Storage !== 'undefined') {
            try {
                const stored = localStorage.getItem('ai_database_query_history');
                if (stored) {
                    this.queryHistory = JSON.parse(stored);
                }
            } catch (error) {
                console.warn('Failed to load query history from localStorage:', error);
                this.queryHistory = [];
            }
        }
    }

    // SQL Helper Methods
    formatSQL(sql) {
        if (!sql || typeof sql !== 'string') {
            return '';
        }

        // Basic SQL formatting
        return sql
            .replace(/\s+/g, ' ')
            .replace(/\s*,\s*/g, ',\n    ')
            .replace(/\bSELECT\b/gi, 'SELECT')
            .replace(/\bFROM\b/gi, '\nFROM')
            .replace(/\bWHERE\b/gi, '\nWHERE')
            .replace(/\bJOIN\b/gi, '\nJOIN')
            .replace(/\bINNER JOIN\b/gi, '\nINNER JOIN')
            .replace(/\bLEFT JOIN\b/gi, '\nLEFT JOIN')
            .replace(/\bRIGHT JOIN\b/gi, '\nRIGHT JOIN')
            .replace(/\bORDER BY\b/gi, '\nORDER BY')
            .replace(/\bGROUP BY\b/gi, '\nGROUP BY')
            .replace(/\bHAVING\b/gi, '\nHAVING')
            .replace(/\bUNION\b/gi, '\nUNION')
            .trim();
    }

    generateTableSQL(tableName, columns) {
        if (!tableName || !Array.isArray(columns) || columns.length === 0) {
            return '';
        }

        const columnDefs = columns.map(col => {
            let def = `${col.name} ${col.type}`;
            if (col.primary_key) def += ' PRIMARY KEY';
            if (col.not_null && !col.primary_key) def += ' NOT NULL';
            if (col.default_value) def += ` DEFAULT ${col.default_value}`;
            return `    ${def}`;
        }).join(',\n');

        return `CREATE TABLE ${tableName} (\n${columnDefs}\n);`;
    }

    generateSelectSQL(tableName, columns = ['*'], conditions = {}) {
        if (!tableName) {
            return '';
        }

        let sql = `SELECT ${Array.isArray(columns) ? columns.join(', ') : columns}\nFROM ${tableName}`;

        if (Object.keys(conditions).length > 0) {
            const whereClauses = Object.entries(conditions)
                .filter(([, value]) => value !== null && value !== undefined && value !== '')
                .map(([key, value]) => {
                    if (typeof value === 'string') {
                        return `${key} = '${value.replace(/'/g, "''")}'`;
                    }
                    return `${key} = ${value}`;
                });

            if (whereClauses.length > 0) {
                sql += `\nWHERE ${whereClauses.join(' AND ')}`;
            }
        }

        return sql + ';';
    }

    // Utility Methods
    isValidTableName(name) {
        if (!name || typeof name !== 'string') return false;
        // Basic validation - alphanumeric and underscores, starting with letter
        return /^[a-zA-Z][a-zA-Z0-9_]*$/.test(name);
    }

    isValidColumnName(name) {
        if (!name || typeof name !== 'string') return false;
        // Basic validation - alphanumeric and underscores, starting with letter
        return /^[a-zA-Z][a-zA-Z0-9_]*$/.test(name);
    }

    sanitizeTableName(name) {
        if (!name || typeof name !== 'string') return '';
        return name.replace(/[^a-zA-Z0-9_]/g, '_').replace(/^[0-9]/, '_    async searchColumns(searchTerm, tableName = null) {
        if (!searchTerm || typeof searchTerm !== '');
    }

    sanitizeColumnName(name) {
        if (!name || typeof name !== 'string') return '';
        return name.replace(/[^a-zA-Z0-9_]/g, '_').replace(/^[0-9]/, '_    async searchColumns(searchTerm, tableName = null) {
        if (!searchTerm || typeof searchTerm !== '');
    }

    // Initialize from storage
    init() {
        this.loadHistoryFromStorage();
    }
}

// Utility functions
function generateId() {
    return Date.now().toString(36) + Math.random().toString(36).substr(2);
}

function formatNumber(num) {
    if (typeof num !== 'number') return '0';
    return num.toLocaleString();
}

function formatDate(dateString) {
    if (!dateString) return '';
    try {
        const date = new Date(dateString);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
    } catch (error) {
        return dateString;
    }
}

function sanitizeHTML(str) {
    if (str === null || str === undefined) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}
