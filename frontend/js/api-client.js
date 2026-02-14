class APIClient {
  constructor() {
    this.baseURL = process.env.NODE_ENV === 'production' 
      ? 'https://your-domain.com/api' 
      : 'http://localhost:3000/api';
    
    this.endpoints = {
      claude: '/ai/claude',
      openai: '/ai/openai',
      gemini: '/ai/gemini',
      cohere: '/ai/cohere',
      huggingface: '/ai/huggingface',
      schemas: '/db/schemas',
      generate: '/db/generate',
      export: '/db/export'
    };

    this.defaultHeaders = {
      'Content-Type': 'application/json',
      'Accept': 'application/json'
    };

    // Rate limiting
    this.rateLimits = new Map();
    this.maxRequestsPerMinute = 60;
  }

  // Helper method for rate limiting
  checkRateLimit(endpoint) {
    const now = Date.now();
    const key = endpoint;
    
    if (!this.rateLimits.has(key)) {
      this.rateLimits.set(key, { requests: [], lastCleanup: now });
    }

    const limit = this.rateLimits.get(key);
    
    // Clean up old requests (older than 1 minute)
    const oneMinuteAgo = now - 60000;
    limit.requests = limit.requests.filter(time => time > oneMinuteAgo);

    if (limit.requests.length >= this.maxRequestsPerMinute) {
      throw new Error(`Rate limit exceeded for ${endpoint}. Max ${this.maxRequestsPerMinute} requests per minute.`);
    }

    limit.requests.push(now);
  }

  // Generic request method
  async makeRequest(endpoint, options = {}) {
    try {
      this.checkRateLimit(endpoint);

      const config = {
        method: 'GET',
        headers: { ...this.defaultHeaders },
        ...options
      };

      if (config.body && typeof config.body === 'object') {
        config.body = JSON.stringify(config.body);
      }

      const response = await fetch(`${this.baseURL}${endpoint}`, config);
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
        throw new Error(`HTTP ${response.status}: ${errorData.error || response.statusText}`);
      }

      const contentType = response.headers.get('content-type');
      if (contentType && contentType.includes('application/json')) {
        return await response.json();
      }
      
      return await response.text();
    } catch (error) {
      console.error(`API request failed for ${endpoint}:`, error);
      throw error;
    }
  }

  // Claude API methods
  async getClaude(prompt, options = {}) {
    const payload = {
      prompt,
      model: options.model || 'claude-3-sonnet-20240229',
      max_tokens: options.maxTokens || 4000,
      temperature: options.temperature || 0.7,
      system: options.system || 'You are a helpful database design assistant.',
      ...options
    };

    return await this.makeRequest(this.endpoints.claude, {
      method: 'POST',
      body: payload
    });
  }

  async streamClaude(prompt, options = {}, onChunk) {
    const payload = {
      prompt,
      model: options.model || 'claude-3-sonnet-20240229',
      max_tokens: options.maxTokens || 4000,
      temperature: options.temperature || 0.7,
      stream: true,
      ...options
    };

    const response = await fetch(`${this.baseURL}${this.endpoints.claude}`, {
      method: 'POST',
      headers: this.defaultHeaders,
      body: JSON.stringify(payload)
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n').filter(line => line.trim());

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') return;
            
            try {
              const parsed = JSON.parse(data);
              if (onChunk) onChunk(parsed);
            } catch (e) {
              console.warn('Failed to parse chunk:', data);
            }
          }
        }
      }
    } finally {
      reader.releaseLock();
    }
  }

  // OpenAI ChatGPT API methods
  async getChatGPT(messages, options = {}) {
    const payload = {
      messages: Array.isArray(messages) ? messages : [{ role: 'user', content: messages }],
      model: options.model || 'gpt-4',
      max_tokens: options.maxTokens || 4000,
      temperature: options.temperature || 0.7,
      ...options
    };

    return await this.makeRequest(this.endpoints.openai, {
      method: 'POST',
      body: payload
    });
  }

  async streamChatGPT(messages, options = {}, onChunk) {
    const payload = {
      messages: Array.isArray(messages) ? messages : [{ role: 'user', content: messages }],
      model: options.model || 'gpt-4',
      max_tokens: options.maxTokens || 4000,
      temperature: options.temperature || 0.7,
      stream: true,
      ...options
    };

    const response = await fetch(`${this.baseURL}${this.endpoints.openai}`, {
      method: 'POST',
      headers: this.defaultHeaders,
      body: JSON.stringify(payload)
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n').filter(line => line.trim());

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') return;
            
            try {
              const parsed = JSON.parse(data);
              if (onChunk) onChunk(parsed);
            } catch (e) {
              console.warn('Failed to parse chunk:', data);
            }
          }
        }
      }
    } finally {
      reader.releaseLock();
    }
  }

  // Google Gemini API methods
  async getGemini(prompt, options = {}) {
    const payload = {
      prompt,
      model: options.model || 'gemini-pro',
      temperature: options.temperature || 0.7,
      maxOutputTokens: options.maxTokens || 4000,
      ...options
    };

    return await this.makeRequest(this.endpoints.gemini, {
      method: 'POST',
      body: payload
    });
  }

  // Cohere API methods
  async getCohere(prompt, options = {}) {
    const payload = {
      prompt,
      model: options.model || 'command',
      max_tokens: options.maxTokens || 4000,
      temperature: options.temperature || 0.7,
      ...options
    };

    return await this.makeRequest(this.endpoints.cohere, {
      method: 'POST',
      body: payload
    });
  }

  // HuggingFace API methods
  async getHuggingFace(prompt, options = {}) {
    const payload = {
      inputs: prompt,
      model: options.model || 'microsoft/DialoGPT-large',
      parameters: {
        max_length: options.maxTokens || 4000,
        temperature: options.temperature || 0.7,
        ...options.parameters
      },
      ...options
    };

    return await this.makeRequest(this.endpoints.huggingface, {
      method: 'POST',
      body: payload
    });
  }

  // Multi-AI comparison method
  async compareAIResponses(prompt, options = {}) {
    const aiServices = options.services || ['claude', 'openai', 'gemini'];
    const results = {};

    const promises = aiServices.map(async (service) => {
      try {
        let response;
        switch (service) {
          case 'claude':
            response = await this.getClaude(prompt, options.claude || {});
            break;
          case 'openai':
            response = await this.getChatGPT(prompt, options.openai || {});
            break;
          case 'gemini':
            response = await this.getGemini(prompt, options.gemini || {});
            break;
          case 'cohere':
            response = await this.getCohere(prompt, options.cohere || {});
            break;
          case 'huggingface':
            response = await this.getHuggingFace(prompt, options.huggingface || {});
            break;
          default:
            throw new Error(`Unsupported AI service: ${service}`);
        }
        results[service] = { success: true, data: response };
      } catch (error) {
        results[service] = { success: false, error: error.message };
      }
    });

    await Promise.allSettled(promises);
    return results;
  }

  // Database schema methods
  async getSchemas() {
    return await this.makeRequest(this.endpoints.schemas);
  }

  async getSchema(id) {
    return await this.makeRequest(`${this.endpoints.schemas}/${id}`);
  }

  async createSchema(schema) {
    return await this.makeRequest(this.endpoints.schemas, {
      method: 'POST',
      body: schema
    });
  }

  async updateSchema(id, schema) {
    return await this.makeRequest(`${this.endpoints.schemas}/${id}`, {
      method: 'PUT',
      body: schema
    });
  }

  async deleteSchema(id) {
    return await this.makeRequest(`${this.endpoints.schemas}/${id}`, {
      method: 'DELETE'
    });
  }

  // Database generation methods
  async generateDatabase(prompt, options = {}) {
    const payload = {
      prompt,
      aiProvider: options.aiProvider || 'claude',
      databaseType: options.databaseType || 'postgresql',
      includeData: options.includeData || false,
      ...options
    };

    return await this.makeRequest(this.endpoints.generate, {
      method: 'POST',
      body: payload
    });
  }

  async exportDatabase(schemaId, format = 'sql') {
    return await this.makeRequest(`${this.endpoints.export}/${schemaId}?format=${format}`);
  }

  // Utility methods
  async healthCheck() {
    return await this.makeRequest('/health');
  }

  async getAPIStatus() {
    return await this.makeRequest('/status');
  }

  // Batch operations
  async batchGenerate(prompts, options = {}) {
    const payload = {
      prompts,
      aiProvider: options.aiProvider || 'claude',
      ...options
    };

    return await this.makeRequest(`${this.endpoints.generate}/batch`, {
      method: 'POST',
      body: payload
    });
  }

  // Set authentication token
  setAuthToken(token) {
    this.defaultHeaders['Authorization'] = `Bearer ${token}`;
  }

  // Remove authentication token
  removeAuthToken() {
    delete this.defaultHeaders['Authorization'];
  }

  // Set custom headers
  setHeaders(headers) {
    this.defaultHeaders = { ...this.defaultHeaders, ...headers };
  }

  // Get current rate limit status
  getRateLimitStatus(endpoint) {
    const key = endpoint;
    if (!this.rateLimits.has(key)) {
      return { remaining: this.maxRequestsPerMinute, resetTime: null };
    }

    const limit = this.rateLimits.get(key);
    const now = Date.now();
    const oneMinuteAgo = now - 60000;
    const validRequests = limit.requests.filter(time => time > oneMinuteAgo);
    
    return {
      remaining: this.maxRequestsPerMinute - validRequests.length,
      resetTime: validRequests.length > 0 ? validRequests[0] + 60000 : null
    };
  }
}

// Export singleton instance
const apiClient = new APIClient();

// Export both class and instance
export { APIClient, apiClient };
export default apiClient;
