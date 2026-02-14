// Utility Functions for AI SQL Database Application

// ============================
// DOM UTILITIES
// ============================

const DOMUtils = {
    /**
     * Get element by ID with error handling
     */
    getElementById(id) {
        const element = document.getElementById(id);
        if (!element) {
            console.warn(`Element with ID "${id}" not found`);
        }
        return element;
    },

    /**
     * Get elements by class name
     */
    getElementsByClass(className) {
        return Array.from(document.getElementsByClassName(className));
    },

    /**
     * Get elements by selector
     */
    queryAll(selector) {
        return Array.from(document.querySelectorAll(selector));
    },

    /**
     * Create element with attributes and content
     */
    createElement(tag, attributes = {}, content = '') {
        const element = document.createElement(tag);
        
        Object.entries(attributes).forEach(([key, value]) => {
            if (key === 'className') {
                element.className = value;
            } else if (key === 'innerHTML') {
                element.innerHTML = value;
            } else if (key === 'textContent') {
                element.textContent = value;
            } else {
                element.setAttribute(key, value);
            }
        });

        if (content) {
            element.innerHTML = content;
        }

        return element;
    },

    /**
     * Show element
     */
    show(element) {
        if (element) {
            element.classList.remove('hidden');
            element.style.display = '';
        }
    },

    /**
     * Hide element
     */
    hide(element) {
        if (element) {
            element.classList.add('hidden');
        }
    },

    /**
     * Toggle element visibility
     */
    toggle(element) {
        if (element) {
            element.classList.toggle('hidden');
        }
    },

    /**
     * Add event listener with error handling
     */
    addEventListener(element, event, handler, options = {}) {
        if (!element) {
            console.warn('Cannot add event listener to null element');
            return;
        }

        const wrappedHandler = (e) => {
            try {
                handler(e);
            } catch (error) {
                console.error(`Error in ${event} handler:`, error);
            }
        };

        element.addEventListener(event, wrappedHandler, options);
        return () => element.removeEventListener(event, wrappedHandler, options);
    },

    /**
     * Smooth scroll to element
     */
    scrollToElement(element, options = {}) {
        if (element) {
            element.scrollIntoView({
                behavior: 'smooth',
                block: 'start',
                inline: 'nearest',
                ...options
            });
        }
    }
};

// ============================
// STRING UTILITIES
// ============================

const StringUtils = {
    /**
     * Escape HTML characters
     */
    escapeHtml(str) {
        if (typeof str !== 'string') return '';
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    },

    /**
     * Strip HTML tags
     */
    stripHtml(str) {
        if (typeof str !== 'string') return '';
        const div = document.createElement('div');
        div.innerHTML = str;
        return div.textContent || div.innerText || '';
    },

    /**
     * Truncate string with ellipsis
     */
    truncate(str, length = 100, suffix = '...') {
        if (typeof str !== 'string') return '';
        if (str.length <= length) return str;
        return str.substring(0, length - suffix.length) + suffix;
    },

    /**
     * Capitalize first letter
     */
    capitalize(str) {
        if (typeof str !== 'string') return '';
        return str.charAt(0).toUpperCase() + str.slice(1).toLowerCase();
    },

    /**
     * Convert to title case
     */
    toTitleCase(str) {
        if (typeof str !== 'string') return '';
        return str.replace(/\w\S*/g, (txt) => 
            txt.charAt(0).toUpperCase() + txt.substr(1).toLowerCase()
        );
    },

    /**
     * Convert camelCase to kebab-case
     */
    camelToKebab(str) {
        if (typeof str !== 'string') return '';
        return str.replace(/([a-z0-9]|(?=[A-Z]))([A-Z])/g, '$1-$2').toLowerCase();
    },

    /**
     * Convert kebab-case to camelCase
     */
    kebabToCamel(str) {
        if (typeof str !== 'string') return '';
        return str.replace(/-([a-z])/g, (g) => g[1].toUpperCase());
    },

    /**
     * Generate random string
     */
    generateRandomString(length = 10, charset = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789') {
        let result = '';
        for (let i = 0; i < length; i++) {
            result += charset.charAt(Math.floor(Math.random() * charset.length));
        }
        return result;
    },

    /**
     * Generate UUID v4
     */
    generateUUID() {
        return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
            const r = Math.random() * 16 | 0;
            const v = c == 'x' ? r : (r & 0x3 | 0x8);
            return v.toString(16);
        });
    },

    /**
     * Slugify string for URLs
     */
    slugify(str) {
        if (typeof str !== 'string') return '';
        return str
            .toLowerCase()
            .trim()
            .replace(/[^\w\s-]/g, '')
            .replace(/[\s_-]+/g, '-')
            .replace(/^-+|-+$/g, '');
    }
};

// ============================
// DATA UTILITIES
// ============================

const DataUtils = {
    /**
     * Deep clone object
     */
    deepClone(obj) {
        if (obj === null || typeof obj !== 'object') return obj;
        if (obj instanceof Date) return new Date(obj.getTime());
        if (obj instanceof Array) return obj.map(item => this.deepClone(item));
        if (typeof obj === 'object') {
            const cloned = {};
            Object.keys(obj).forEach(key => {
                cloned[key] = this.deepClone(obj[key]);
            });
            return cloned;
        }
        return obj;
    },

    /**
     * Deep merge objects
     */
    deepMerge(target, ...sources) {
        if (!sources.length) return target;
        const source = sources.shift();

        if (this.isObject(target) && this.isObject(source)) {
            for (const key in source) {
                if (this.isObject(source[key])) {
                    if (!target[key]) Object.assign(target, { [key]: {} });
                    this.deepMerge(target[key], source[key]);
                } else {
                    Object.assign(target, { [key]: source[key] });
                }
            }
        }

        return this.deepMerge(target, ...sources);
    },

    /**
     * Check if value is object
     */
    isObject(item) {
        return item && typeof item === 'object' && !Array.isArray(item);
    },

    /**
     * Check if object is empty
     */
    isEmpty(obj) {
        if (obj == null) return true;
        if (Array.isArray(obj) || typeof obj === 'string') return obj.length === 0;
        if (typeof obj === 'object') return Object.keys(obj).length === 0;
        return false;
    },

    /**
     * Get nested object value safely
     */
    get(obj, path, defaultValue = undefined) {
        const keys = typeof path === 'string' ? path.split('.') : path;
        let result = obj;

        for (const key of keys) {
            if (result == null || typeof result !== 'object') {
                return defaultValue;
            }
            result = result[key];
        }

        return result === undefined ? defaultValue : result;
    },

    /**
     * Set nested object value safely
     */
    set(obj, path, value) {
        const keys = typeof path === 'string' ? path.split('.') : path;
        let current = obj;

        for (let i = 0; i < keys.length - 1; i++) {
            const key = keys[i];
            if (!(key in current) || typeof current[key] !== 'object') {
                current[key] = {};
            }
            current = current[key];
        }

        current[keys[keys.length - 1]] = value;
        return obj;
    },

    /**
     * Flatten object with dot notation keys
     */
    flatten(obj, prefix = '', result = {}) {
        Object.keys(obj).forEach(key => {
            const value = obj[key];
            const newKey = prefix ? `${prefix}.${key}` : key;

            if (value !== null && typeof value === 'object' && !Array.isArray(value)) {
                this.flatten(value, newKey, result);
            } else {
                result[newKey] = value;
            }
        });

        return result;
    },

    /**
     * Group array by key
     */
    groupBy(array, key) {
        return array.reduce((groups, item) => {
            const value = typeof key === 'function' ? key(item) : item[key];
            (groups[value] = groups[value] || []).push(item);
            return groups;
        }, {});
    },

    /**
     * Sort array by multiple keys
     */
    sortBy(array, ...keys) {
        return array.sort((a, b) => {
            for (const key of keys) {
                let aVal, bVal, desc = false;
                
                if (typeof key === 'string') {
                    if (key.startsWith('-')) {
                        desc = true;
                        aVal = this.get(a, key.slice(1));
                        bVal = this.get(b, key.slice(1));
                    } else {
                        aVal = this.get(a, key);
                        bVal = this.get(b, key);
                    }
                } else if (typeof key === 'function') {
                    aVal = key(a);
                    bVal = key(b);
                }

                if (aVal < bVal) return desc ? 1 : -1;
                if (aVal > bVal) return desc ? -1 : 1;
            }
            return 0;
        });
    },

    /**
     * Remove duplicates from array
     */
    unique(array, key = null) {
        if (!key) {
            return [...new Set(array)];
        }

        const seen = new Set();
        return array.filter(item => {
            const value = typeof key === 'function' ? key(item) : item[key];
            if (seen.has(value)) {
                return false;
            }
            seen.add(value);
            return true;
        });
    }
};

// ============================
// FORMAT UTILITIES
// ============================

const FormatUtils = {
    /**
     * Format number with locale
     */
    number(num, options = {}) {
        if (typeof num !== 'number') return '0';
        return new Intl.NumberFormat('en-US', options).format(num);
    },

    /**
     * Format currency
     */
    currency(amount, currency = 'USD', locale = 'en-US') {
        if (typeof amount !== 'number') return '$0.00';
        return new Intl.NumberFormat(locale, {
            style: 'currency',
            currency: currency
        }).format(amount);
    },

    /**
     * Format percentage
     */
    percentage(value, decimals = 1) {
        if (typeof value !== 'number') return '0%';
        return (value * 100).toFixed(decimals) + '%';
    },

    /**
     * Format file size
     */
    fileSize(bytes, decimals = 2) {
        if (typeof bytes !== 'number') return '0 Bytes';
        if (bytes === 0) return '0 Bytes';

        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));

        return parseFloat((bytes / Math.pow(k, i)).toFixed(decimals)) + ' ' + sizes[i];
    },

    /**
     * Format duration in milliseconds
     */
    duration(ms, options = {}) {
        if (typeof ms !== 'number') return '0ms';
        
        const { long = false, precision = 2 } = options;
        
        if (ms < 1000) {
            return `${ms}${long ? ' milliseconds' : 'ms'}`;
        }
        
        const seconds = ms / 1000;
        if (seconds < 60) {
            return `${seconds.toFixed(precision)}${long ? ' seconds' : 's'}`;
        }
        
        const minutes = seconds / 60;
        if (minutes < 60) {
            return `${minutes.toFixed(precision)}${long ? ' minutes' : 'm'}`;
        }
        
        const hours = minutes / 60;
        return `${hours.toFixed(precision)}${long ? ' hours' : 'h'}`;
    },

    /**
     * Format date
     */
    date(date, options = {}) {
        if (!date) return '';
        
        const d = new Date(date);
        if (isNaN(d.getTime())) return '';
        
        const defaultOptions = {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        };
        
        return d.toLocaleDateString('en-US', { ...defaultOptions, ...options });
    },

    /**
     * Format datetime
     */
    datetime(date, options = {}) {
        if (!date) return '';
        
        const d = new Date(date);
        if (isNaN(d.getTime())) return '';
        
        const defaultOptions = {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        };
        
        return d.toLocaleDateString('en-US', { ...defaultOptions, ...options });
    },

    /**
     * Format relative time
     */
    relative(date) {
        if (!date) return '';
        
        const d = new Date(date);
        if (isNaN(d.getTime())) return '';
        
        const now = new Date();
        const diff = now - d;
        
        const seconds = Math.floor(diff / 1000);
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);
        
        if (days > 7) return this.date(date);
        if (days > 0) return `${days} day${days > 1 ? 's' : ''} ago`;
        if (hours > 0) return `${hours} hour${hours > 1 ? 's' : ''} ago`;
        if (minutes > 0) return `${minutes} minute${minutes > 1 ? 's' : ''} ago`;
        return 'Just now';
    }
};

// ============================
// VALIDATION UTILITIES
// ============================

const ValidateUtils = {
    /**
     * Validate email
     */
    email(email) {
        const pattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return pattern.test(email);
    },

    /**
     * Validate URL
     */
    url(url) {
        try {
            new URL(url);
            return true;
        } catch {
            return false;
        }
    },

    /**
     * Validate SQL table name
     */
    tableName(name) {
        if (!name || typeof name !== 'string') return false;
        return /^[a-zA-Z_][a-zA-Z0-9_]*$/.test(name);
    },

    /**
     * Validate SQL column name
     */
    columnName(name) {
        if (!name || typeof name !== 'string') return false;
        return /^[a-zA-Z_][a-zA-Z0-9_]*$/.test(name);
    },

    /**
     * Validate JSON string
     */
    json(str) {
        try {
            JSON.parse(str);
            return true;
        } catch {
            return false;
        }
    },

    /**
     * Validate required fields
     */
    required(value) {
        if (value === null || value === undefined) return false;
        if (typeof value === 'string') return value.trim().length > 0;
        if (Array.isArray(value)) return value.length > 0;
        if (typeof value === 'object') return Object.keys(value).length > 0;
        return true;
    },

    /**
     * Validate string length
     */
    length(str, min = 0, max = Infinity) {
        if (typeof str !== 'string') return false;
        return str.length >= min && str.length <= max;
    },

    /**
     * Validate number range
     */
    range(num, min = -Infinity, max = Infinity) {
        if (typeof num !== 'number' || isNaN(num)) return false;
        return num >= min && num <= max;
    }
};

// ============================
// STORAGE UTILITIES
// ============================

const StorageUtils = {
    /**
     * Local storage with error handling
     */
    local: {
        get(key, defaultValue = null) {
            try {
                const item = localStorage.getItem(key);
                return item ? JSON.parse(item) : defaultValue;
            } catch (error) {
                console.warn(`Failed to get from localStorage: ${key}`, error);
                return defaultValue;
            }
        },

        set(key, value) {
            try {
                localStorage.setItem(key, JSON.stringify(value));
                return true;
            } catch (error) {
                console.warn(`Failed to set localStorage: ${key}`, error);
                return false;
            }
        },

        remove(key) {
            try {
                sessionStorage.removeItem(key);
                return true;
            } catch (error) {
                console.warn(`Failed to remove from sessionStorage: ${key}`, error);
                return false;
            }
        },

        clear() {
            try {
                sessionStorage.clear();
                return true;
            } catch (error) {
                console.warn('Failed to clear sessionStorage', error);
                return false;
            }
        }
    }
};

// ============================
// API UTILITIES
// ============================

const APIUtils = {
    /**
     * Create fetch wrapper with default options
     */
    createClient(baseURL, defaultOptions = {}) {
        return {
            async request(endpoint, options = {}) {
                const url = baseURL + endpoint;
                const config = {
                    headers: {
                        'Content-Type': 'application/json',
                        ...defaultOptions.headers,
                        ...options.headers
                    },
                    ...defaultOptions,
                    ...options
                };

                try {
                    const response = await fetch(url, config);
                    
                    if (!response.ok) {
                        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                    }

                    const contentType = response.headers.get('content-type');
                    if (contentType && contentType.includes('application/json')) {
                        return await response.json();
                    }

                    return await response.text();
                } catch (error) {
                    console.error(`API request failed: ${url}`, error);
                    throw error;
                }
            },

            async get(endpoint, params = {}) {
                const query = new URLSearchParams(params).toString();
                const url = query ? `${endpoint}?${query}` : endpoint;
                return this.request(url, { method: 'GET' });
            },

            async post(endpoint, data = {}) {
                return this.request(endpoint, {
                    method: 'POST',
                    body: JSON.stringify(data)
                });
            },

            async put(endpoint, data = {}) {
                return this.request(endpoint, {
                    method: 'PUT',
                    body: JSON.stringify(data)
                });
            },

            async patch(endpoint, data = {}) {
                return this.request(endpoint, {
                    method: 'PATCH',
                    body: JSON.stringify(data)
                });
            },

            async delete(endpoint) {
                return this.request(endpoint, { method: 'DELETE' });
            }
        };
    },

    /**
     * Handle API errors consistently
     */
    handleError(error) {
        if (error.name === 'AbortError') {
            return { message: 'Request was cancelled', type: 'cancelled' };
        }
        
        if (error.message.includes('Failed to fetch')) {
            return { message: 'Network error - please check your connection', type: 'network' };
        }
        
        if (error.message.includes('HTTP 401')) {
            return { message: 'Authentication required', type: 'auth' };
        }
        
        if (error.message.includes('HTTP 403')) {
            return { message: 'Access denied', type: 'forbidden' };
        }
        
        if (error.message.includes('HTTP 404')) {
            return { message: 'Resource not found', type: 'notfound' };
        }
        
        if (error.message.includes('HTTP 500')) {
            return { message: 'Server error - please try again later', type: 'server' };
        }
        
        return { message: error.message || 'An unexpected error occurred', type: 'unknown' };
    }
};

// ============================
// ASYNC UTILITIES
// ============================

const AsyncUtils = {
    /**
     * Delay execution
     */
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    },

    /**
     * Timeout promise
     */
    timeout(promise, ms) {
        const timeoutPromise = new Promise((_, reject) => {
            setTimeout(() => reject(new Error('Operation timed out')), ms);
        });
        
        return Promise.race([promise, timeoutPromise]);
    },

    /**
     * Retry with exponential backoff
     */
    async retry(fn, options = {}) {
        const {
            maxAttempts = 3,
            baseDelay = 1000,
            maxDelay = 10000,
            backoffFactor = 2
        } = options;

        let lastError;
        
        for (let attempt = 1; attempt <= maxAttempts; attempt++) {
            try {
                return await fn();
            } catch (error) {
                lastError = error;
                
                if (attempt === maxAttempts) {
                    throw error;
                }
                
                const delay = Math.min(
                    baseDelay * Math.pow(backoffFactor, attempt - 1),
                    maxDelay
                );
                
                await this.delay(delay);
            }
        }
        
        throw lastError;
    },

    /**
     * Debounce function
     */
    debounce(func, delay) {
        let timeoutId;
        return function (...args) {
            clearTimeout(timeoutId);
            timeoutId = setTimeout(() => func.apply(this, args), delay);
        };
    },

    /**
     * Throttle function
     */
    throttle(func, delay) {
        let inThrottle;
        return function (...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, delay);
            }
        };
    },

    /**
     * Execute functions in sequence
     */
    async sequence(functions) {
        const results = [];
        for (const func of functions) {
            results.push(await func());
        }
        return results;
    },

    /**
     * Execute functions in parallel with concurrency limit
     */
    async parallel(functions, concurrency = 5) {
        const results = [];
        const executing = [];
        
        for (const func of functions) {
            const promise = func().then(result => {
                executing.splice(executing.indexOf(promise), 1);
                return result;
            });
            
            results.push(promise);
            executing.push(promise);
            
            if (executing.length >= concurrency) {
                await Promise.race(executing);
            }
        }
        
        return Promise.all(results);
    }
};

// ============================
// EVENT UTILITIES
// ============================

const EventUtils = {
    /**
     * Simple event emitter
     */
    createEmitter() {
        const listeners = new Map();
        
        return {
            on(event, callback) {
                if (!listeners.has(event)) {
                    listeners.set(event, []);
                }
                listeners.get(event).push(callback);
                
                // Return unsubscribe function
                return () => {
                    const eventListeners = listeners.get(event);
                    if (eventListeners) {
                        const index = eventListeners.indexOf(callback);
                        if (index > -1) {
                            eventListeners.splice(index, 1);
                        }
                    }
                };
            },
            
            emit(event, ...args) {
                const eventListeners = listeners.get(event);
                if (eventListeners) {
                    eventListeners.forEach(callback => {
                        try {
                            callback(...args);
                        } catch (error) {
                            console.error(`Error in event listener for "${event}":`, error);
                        }
                    });
                }
            },
            
            once(event, callback) {
                const unsubscribe = this.on(event, (...args) => {
                    unsubscribe();
                    callback(...args);
                });
                return unsubscribe;
            },
            
            off(event, callback) {
                const eventListeners = listeners.get(event);
                if (eventListeners) {
                    const index = eventListeners.indexOf(callback);
                    if (index > -1) {
                        eventListeners.splice(index, 1);
                    }
                }
            },
            
            clear(event) {
                if (event) {
                    listeners.delete(event);
                } else {
                    listeners.clear();
                }
            }
        };
    },

    /**
     * Custom event dispatcher
     */
    dispatch(element, eventName, detail = null) {
        const event = new CustomEvent(eventName, { detail });
        element.dispatchEvent(event);
    }
};

// ============================
// SQL UTILITIES
// ============================

const SQLUtils = {
    /**
     * Basic SQL formatter
     */
    format(sql) {
        if (!sql || typeof sql !== 'string') return '';
        
        return sql
            .replace(/\s+/g, ' ')
            .replace(/\s*,\s*/g, ',\n    ')
            .replace(/\b(SELECT|FROM|WHERE|JOIN|INNER\s+JOIN|LEFT\s+JOIN|RIGHT\s+JOIN|ORDER\s+BY|GROUP\s+BY|HAVING|UNION|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP)\b/gi, '\n$1')
            .replace(/\bAND\b/gi, '\n    AND')
            .replace(/\bOR\b/gi, '\n    OR')
            .trim();
    },

    /**
     * Extract table names from SQL
     */
    extractTables(sql) {
        if (!sql || typeof sql !== 'string') return [];
        
        const patterns = [
            /FROM\s+([a-zA-Z_][a-zA-Z0-9_]*)/gi,
            /JOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)/gi,
            /UPDATE\s+([a-zA-Z_][a-zA-Z0-9_]*)/gi,
            /INSERT\s+INTO\s+([a-zA-Z_][a-zA-Z0-9_]*)/gi
        ];
        
        const tables = new Set();
        
        patterns.forEach(pattern => {
            let match;
            while ((match = pattern.exec(sql)) !== null) {
                tables.add(match[1]);
            }
        });
        
        return Array.from(tables);
    },

    /**
     * Validate SQL identifier
     */
    validateIdentifier(name) {
        if (!name || typeof name !== 'string') return false;
        return /^[a-zA-Z_][a-zA-Z0-9_]*$/.test(name);
    },

    /**
     * Escape SQL string
     */
    escapeString(str) {
        if (typeof str !== 'string') return str;
        return str.replace(/'/g, "''");
    },

    /**
     * Quote identifier if needed
     */
    quoteIdentifier(name) {
        if (!name || typeof name !== 'string') return name;
        
        // If contains special characters or is a reserved word
        if (!/^[a-zA-Z_][a-zA-Z0-9_]*$/.test(name) || this.isReservedWord(name)) {
            return `"${name}"`;
        }
        
        return name;
    },

    /**
     * Check if word is SQL reserved
     */
    isReservedWord(word) {
        const reserved = [
            'SELECT', 'FROM', 'WHERE', 'INSERT', 'UPDATE', 'DELETE', 'CREATE',
            'ALTER', 'DROP', 'TABLE', 'INDEX', 'VIEW', 'DATABASE', 'SCHEMA',
            'PRIMARY', 'KEY', 'FOREIGN', 'UNIQUE', 'NOT', 'NULL', 'DEFAULT',
            'AUTO_INCREMENT', 'TIMESTAMP', 'CURRENT_TIMESTAMP'
        ];
        
        return reserved.includes(word.toUpperCase());
    }
};

// ============================
// EXPORT ALL UTILITIES
// ============================

// Export utilities for use in other modules
window.Utils = {
    DOM: DOMUtils,
    String: StringUtils,
    Data: DataUtils,
    Format: FormatUtils,
    Validate: ValidateUtils,
    Storage: StorageUtils,
    API: APIUtils,
    Async: AsyncUtils,
    Event: EventUtils,
    SQL: SQLUtils
};

// Also export individual utilities for convenience
window.DOMUtils = DOMUtils;
window.StringUtils = StringUtils;
window.DataUtils = DataUtils;
window.FormatUtils = FormatUtils;
window.ValidateUtils = ValidateUtils;
window.StorageUtils = StorageUtils;
window.APIUtils = APIUtils;
window.AsyncUtils = AsyncUtils;
window.EventUtils = EventUtils;
window.SQLUtils = SQLUtils;

// ============================
// GLOBAL HELPER FUNCTIONS
// ============================

/**
 * Global helper functions for common operations
 */

// Quick DOM selection
window.$ = (selector) => document.querySelector(selector);
window.$ = (selector) => document.querySelectorAll(selector);

// Quick ID selection
window.byId = (id) => document.getElementById(id);

// Quick class selection
window.byClass = (className) => document.getElementsByClassName(className);

// Quick element creation
window.create = (tag, attributes, content) => DOMUtils.createElement(tag, attributes, content);

// Quick event handling
window.on = (element, event, handler) => DOMUtils.addEventListener(element, event, handler);

// Quick logging with timestamp
window.log = (...args) => console.log(`[${new Date().toISOString()}]`, ...args);

// Quick error logging
window.logError = (...args) => console.error(`[${new Date().toISOString()}]`, ...args);

// Quick warning logging
window.logWarn = (...args) => console.warn(`[${new Date().toISOString()}]`, ...args);

// Console logging with styling for development
if (typeof window !== 'undefined' && window.location && window.location.hostname === 'localhost') {
    window.devLog = (message, type = 'info') => {
        const styles = {
            info: 'color: #2196F3; font-weight: bold;',
            success: 'color: #4CAF50; font-weight: bold;',
            warning: 'color: #FF9800; font-weight: bold;',
            error: 'color: #F44336; font-weight: bold;',
            debug: 'color: #9C27B0; font-weight: bold;'
        };
        
        console.log(`%c[${type.toUpperCase()}] ${message}`, styles[type] || styles.info);
    };
} else {
    window.devLog = () => {}; // No-op in production
}

// Initialize utility system
document.addEventListener('DOMContentLoaded', () => {
    window.devLog('Utils system initialized', 'success');
});

// Export for module systems if available
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        DOMUtils,
        StringUtils,
        DataUtils,
        FormatUtils,
        ValidateUtils,
        StorageUtils,
        APIUtils,
        AsyncUtils,
        EventUtils,
        SQLUtils
    };
} {
                localStorage.removeItem(key);
                return true;
            } catch (error) {
                console.warn(`Failed to remove from localStorage: ${key}`, error);
                return false;
            }
        },

        clear() {
            try {
                localStorage.clear();
                return true;
            } catch (error) {
                console.warn('Failed to clear localStorage', error);
                return false;
            }
        }
    },

    /**
     * Session storage with error handling
     */
    session: {
        get(key, defaultValue = null) {
            try {
                const item = sessionStorage.getItem(key);
                return item ? JSON.parse(item) : defaultValue;
            } catch (error) {
                console.warn(`Failed to get from sessionStorage: ${key}`, error);
                return defaultValue;
            }
        },

        set(key, value) {
            try {
                sessionStorage.setItem(key, JSON.stringify(value));
                return true;
            } catch (error) {
                console.warn(`Failed to set sessionStorage: ${key}`, error);
                return false;
            }
        },

        remove(key) {
            try
