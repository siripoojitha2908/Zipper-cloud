/**
 * Cloud File Zipper - API Module
 * Handles all API communications with the backend
 */

class API {
    constructor() {
        this.baseUrl = CONFIG.API_BASE_URL;
    }
    
    /**
     * Get stored authentication token
     */
    getToken() {
        return localStorage.getItem(CONFIG.TOKEN_KEY);
    }
    
    /**
     * Set authentication token
     */
    setToken(token) {
        localStorage.setItem(CONFIG.TOKEN_KEY, token);
    }
    
    /**
     * Remove authentication token
     */
    removeToken() {
        localStorage.removeItem(CONFIG.TOKEN_KEY);
        localStorage.removeItem(CONFIG.USER_KEY);
    }
    
    /**
     * Get stored user data
     */
    getUser() {
        const userData = localStorage.getItem(CONFIG.USER_KEY);
        return userData ? JSON.parse(userData) : null;
    }
    
    /**
     * Set user data
     */
    setUser(user) {
        localStorage.setItem(CONFIG.USER_KEY, JSON.stringify(user));
    }
    
    /**
     * Check if user is authenticated
     */
    isAuthenticated() {
        return !!this.getToken();
    }
    
    /**
     * Build headers for API requests
     */
    getHeaders(includeAuth = true, isFormData = false) {
        const headers = {};
        
        if (!isFormData) {
            headers['Content-Type'] = 'application/json';
        }
        
        if (includeAuth && this.getToken()) {
            headers['Authorization'] = `Bearer ${this.getToken()}`;
        }
        
        return headers;
    }
    
    /**
     * Handle API response
     */
    async handleResponse(response) {
        const data = await response.json();
        
        if (!response.ok) {
            // Handle 401 - Unauthorized
            if (response.status === 401) {
                this.removeToken();
                window.location.href = '/login.html';
                throw new Error('Session expired. Please login again.');
            }
            
            throw new Error(data.error || data.message || 'An error occurred');
        }
        
        return data;
    }
    
    /**
     * Make API request
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        
        const config = {
            method: options.method || 'GET',
            headers: this.getHeaders(options.auth !== false, options.isFormData),
            ...options
        };
        
        if (options.body && !options.isFormData) {
            config.body = JSON.stringify(options.body);
        } else if (options.body && options.isFormData) {
            config.body = options.body;
        }
        
        const response = await fetch(url, config);
        return this.handleResponse(response);
    }
    
    // ==========================================
    // Authentication Endpoints
    // ==========================================
    
    /**
     * Register new user
     */
    async register(userData) {
        const response = await this.request('/register', {
            method: 'POST',
            body: userData,
            auth: false
        });
        
        const data = response.data || response;
        if (data.token) {
            this.setToken(data.token);
            this.setUser(data.user);
        }
        
        return response;
    }
    
    /**
     * Login user
     */
    async login(email, password) {
        const response = await this.request('/login', {
            method: 'POST',
            body: { email, password },
            auth: false
        });
        
        const data = response.data || response;
        if (data.token) {
            this.setToken(data.token);
            this.setUser(data.user);
        }
        
        return response;
    }
    
    /**
     * Logout user
     */
    logout() {
        this.removeToken();
        window.location.href = '/login.html';
    }
    
    /**
     * Verify token validity
     */
    async verifyToken() {
        try {
            return await this.request('/verify');
        } catch (error) {
            this.removeToken();
            return null;
        }
    }
    
    /**
     * Get user profile
     */
    async getProfile() {
        const response = await this.request('/profile');
        return response.data || response;
    }
    
    /**
     * Update user profile
     */
    async updateProfile(profileData) {
        const response = await this.request('/profile', {
            method: 'PUT',
            body: profileData
        });
        
        const data = response.data || response;
        if (data.user) {
            this.setUser(data.user);
        }
        
        return response;
    }
    
    // ==========================================
    // File Management Endpoints
    // ==========================================
    
    /**
     * Upload file(s)
     */
    async uploadFile(file, onProgress) {
        const formData = new FormData();
        formData.append('file', file);
        
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            
            xhr.upload.addEventListener('progress', (event) => {
                if (event.lengthComputable && onProgress) {
                    const progress = Math.round((event.loaded / event.total) * 100);
                    onProgress(progress);
                }
            });
            
            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    resolve(JSON.parse(xhr.responseText));
                } else {
                    try {
                        const error = JSON.parse(xhr.responseText);
                        reject(new Error(error.error || 'Upload failed'));
                    } catch {
                        reject(new Error('Upload failed'));
                    }
                }
            });
            
            xhr.addEventListener('error', () => {
                reject(new Error('Network error during upload'));
            });
            
            xhr.open('POST', `${this.baseUrl}/upload`);
            xhr.setRequestHeader('Authorization', `Bearer ${this.getToken()}`);
            xhr.send(formData);
        });
    }
    
    /**
     * Get list of user files
     */
    async getFiles(params = {}) {
        const queryParams = new URLSearchParams();
        
        if (params.page) queryParams.append('page', params.page);
        if (params.per_page) queryParams.append('per_page', params.per_page);
        if (params.search) queryParams.append('search', params.search);
        if (params.file_type) queryParams.append('file_type', params.file_type);
        if (params.sort_by) queryParams.append('sort_by', params.sort_by);
        if (params.sort_order) queryParams.append('sort_order', params.sort_order);
        
        const queryString = queryParams.toString();
        const endpoint = queryString ? `/files?${queryString}` : '/files';
        
        const response = await this.request(endpoint);
        
        // Normalize response structure for dashboard
        const data = response.data || response;
        return {
            files: data.files || [],
            page: data.pagination?.page || 1,
            pages: data.pagination?.total_pages || 1,
            total: data.pagination?.total_items || 0
        };
    }
    
    /**
     * Download file
     */
    async downloadFile(fileId) {
        const response = await fetch(`${this.baseUrl}/download/${fileId}`, {
            headers: {
                'Authorization': `Bearer ${this.getToken()}`
            }
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Download failed');
        }
        
        // Get filename from Content-Disposition header
        const contentDisposition = response.headers.get('Content-Disposition');
        let filename = 'download';
        
        if (contentDisposition) {
            const filenameMatch = contentDisposition.match(/filename="?([^";\n]+)"?/);
            if (filenameMatch) {
                filename = filenameMatch[1];
            }
        }
        
        // Create blob and download
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        return { success: true, filename };
    }
    
    /**
     * Delete file
     */
    async deleteFile(fileId) {
        return await this.request(`/files/${fileId}`, {
            method: 'DELETE'
        });
    }
    
    // ==========================================
    // Analytics Endpoints
    // ==========================================
    
    /**
     * Get user analytics
     */
    async getAnalytics() {
        const response = await this.request('/analytics');
        
        // Normalize response structure for dashboard
        const data = response.data?.analytics || response.analytics || response;
        return {
            total_files: data.total_files || 0,
            total_original_size: data.total_original_size || 0,
            total_compressed_size: data.total_compressed_size || 0,
            savings_percent: data.overall_savings_percentage || 0,
            total_storage_saved: data.total_storage_saved || 0
        };
    }
}

// Create global API instance
const api = new API();
