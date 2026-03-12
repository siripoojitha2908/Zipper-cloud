/**
 * Cloud File Zipper - Dashboard Module
 * Handles dashboard functionality, file management, and uploads
 */

// State Management
const state = {
    user: null,
    files: [],
    analytics: null,
    uploadQueue: [],
    currentPage: 1,
    totalPages: 1,
    searchQuery: '',
    fileTypeFilter: '',
    sortBy: 'created_at',
    sortOrder: 'desc',
    isUploading: false
};

// DOM Elements
let elements = {};

/**
 * Initialize dashboard
 */
document.addEventListener('DOMContentLoaded', async () => {
    // Check authentication
    if (!api.isAuthenticated()) {
        window.location.href = '/login.html';
        return;
    }
    
    // Cache DOM elements
    cacheElements();
    
    // Setup event listeners
    setupEventListeners();
    
    // Load initial data
    await loadUserData();
    await loadAnalytics();
    await loadFiles();
    
    // Show default section
    showSection('dashboard');
});

/**
 * Cache frequently used DOM elements
 */
function cacheElements() {
    elements = {
        // Navigation
        navLinks: document.querySelectorAll('.nav-link'),
        sections: document.querySelectorAll('.section'),
        userNameEl: document.getElementById('userName'),
        userAvatarEl: document.getElementById('userAvatar'),
        userDropdown: document.getElementById('userDropdown'),
        
        // Analytics
        totalFilesEl: document.getElementById('totalFiles'),
        totalStorageEl: document.getElementById('totalStorage'),
        compressedStorageEl: document.getElementById('compressedStorage'),
        savingsPercentEl: document.getElementById('savingsPercent'),
        chartPercentEl: document.getElementById('chartPercent'),
        originalSizeEl: document.getElementById('originalSize'),
        compressedSizeEl: document.getElementById('compressedSize'),
        savedSizeEl: document.getElementById('savedSize'),
        donutChart: document.getElementById('donutChart'),
        
        // Files
        filesTableBody: document.getElementById('filesTableBody'),
        emptyState: document.getElementById('emptyState'),
        loadingState: document.getElementById('loadingState'),
        searchInput: document.getElementById('searchInput'),
        fileTypeFilter: document.getElementById('fileTypeFilter'),
        currentPageEl: document.getElementById('currentPage'),
        totalPagesEl: document.getElementById('totalPages'),
        prevPageBtn: document.getElementById('prevPage'),
        nextPageBtn: document.getElementById('nextPage'),
        
        // Upload
        fileInput: document.getElementById('fileInput'),
        uploadZone: document.getElementById('uploadZone'),
        quickDropZone: document.getElementById('quickDropZone'),
        uploadQueue: document.getElementById('uploadQueue'),
        queueList: document.getElementById('queueList'),
        uploadProgress: document.getElementById('uploadProgress'),
        progressBar: document.getElementById('progressBar'),
        progressPercent: document.getElementById('progressPercent'),
        progressFileName: document.getElementById('progressFileName'),
        progressSize: document.getElementById('progressSize'),
        clearQueueBtn: document.getElementById('clearQueue'),
        uploadAllBtn: document.getElementById('uploadAll'),
        
        // Modals
        deleteModal: document.getElementById('deleteModal'),
        deleteFileName: document.getElementById('deleteFileName'),
        confirmDeleteBtn: document.getElementById('confirmDelete'),
        
        // Toast container
        toastContainer: document.getElementById('toastContainer')
    };
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    // Navigation
    elements.navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const section = link.dataset.section;
            showSection(section);
        });
    });
    
    // User dropdown
    document.querySelector('.user-btn')?.addEventListener('click', (e) => {
        e.stopPropagation();
        elements.userDropdown.classList.toggle('show');
    });
    
    document.addEventListener('click', () => {
        elements.userDropdown?.classList.remove('show');
    });
    
    // Logout
    document.getElementById('logoutBtn')?.addEventListener('click', (e) => {
        e.preventDefault();
        api.logout();
    });
    
    // File upload zones
    setupUploadZone(elements.uploadZone);
    setupUploadZone(elements.quickDropZone);
    
    // File input change
    elements.fileInput?.addEventListener('change', handleFileSelect);
    
    // Upload actions
    elements.clearQueueBtn?.addEventListener('click', clearUploadQueue);
    elements.uploadAllBtn?.addEventListener('click', uploadAllFiles);
    
    // Search
    elements.searchInput?.addEventListener('input', debounce(handleSearch, 300));
    
    // Filter
    elements.fileTypeFilter?.addEventListener('change', handleFilterChange);
    
    // Pagination
    elements.prevPageBtn?.addEventListener('click', () => changePage(-1));
    elements.nextPageBtn?.addEventListener('click', () => changePage(1));
    
    // Delete modal
    document.querySelectorAll('[data-dismiss="modal"]').forEach(btn => {
        btn.addEventListener('click', closeModals);
    });
    
    elements.confirmDeleteBtn?.addEventListener('click', handleDeleteConfirm);
}

/**
 * Setup upload zone drag and drop
 */
function setupUploadZone(zone) {
    if (!zone) return;
    
    zone.addEventListener('click', () => elements.fileInput?.click());
    
    zone.addEventListener('dragover', (e) => {
        e.preventDefault();
        zone.classList.add('drag-over');
    });
    
    zone.addEventListener('dragleave', () => {
        zone.classList.remove('drag-over');
    });
    
    zone.addEventListener('drop', (e) => {
        e.preventDefault();
        zone.classList.remove('drag-over');
        handleFilesDrop(e.dataTransfer.files);
    });
}

/**
 * Show specific section
 */
function showSection(sectionId) {
    // Update navigation
    elements.navLinks.forEach(link => {
        link.classList.toggle('active', link.dataset.section === sectionId);
    });
    
    // Show section
    elements.sections.forEach(section => {
        section.classList.toggle('active', section.id === sectionId);
    });
}

/**
 * Load user data
 */
async function loadUserData() {
    try {
        const response = await api.getProfile();
        state.user = response.user;
        updateUserUI();
    } catch (error) {
        console.error('Failed to load user data:', error);
    }
}

/**
 * Update user UI elements
 */
function updateUserUI() {
    if (!state.user) return;
    
    const fullName = `${state.user.first_name} ${state.user.last_name}`;
    const initials = `${state.user.first_name[0]}${state.user.last_name[0]}`.toUpperCase();
    
    if (elements.userNameEl) {
        elements.userNameEl.textContent = fullName;
    }
    
    if (elements.userAvatarEl) {
        elements.userAvatarEl.textContent = initials;
    }
}

/**
 * Load analytics data
 */
async function loadAnalytics() {
    try {
        const response = await api.getAnalytics();
        state.analytics = response;
        updateAnalyticsUI();
    } catch (error) {
        console.error('Failed to load analytics:', error);
    }
}

/**
 * Update analytics UI
 */
function updateAnalyticsUI() {
    if (!state.analytics) return;
    
    const { total_files, total_original_size, total_compressed_size, savings_percent, recent_files } = state.analytics;
    
    // Update stats cards
    if (elements.totalFilesEl) {
        elements.totalFilesEl.textContent = total_files.toLocaleString();
    }
    
    if (elements.totalStorageEl) {
        elements.totalStorageEl.textContent = formatFileSize(total_original_size);
    }
    
    if (elements.compressedStorageEl) {
        elements.compressedStorageEl.textContent = formatFileSize(total_compressed_size);
    }
    
    if (elements.savingsPercentEl) {
        elements.savingsPercentEl.textContent = `${savings_percent}%`;
    }
    
    // Update chart
    if (elements.chartPercentEl) {
        elements.chartPercentEl.textContent = `${savings_percent}%`;
    }
    
    const savedSize = total_original_size - total_compressed_size;
    
    if (elements.originalSizeEl) {
        elements.originalSizeEl.textContent = formatFileSize(total_original_size);
    }
    
    if (elements.compressedSizeEl) {
        elements.compressedSizeEl.textContent = formatFileSize(total_compressed_size);
    }
    
    if (elements.savedSizeEl) {
        elements.savedSizeEl.textContent = formatFileSize(savedSize);
    }
    
    // Update donut chart
    if (elements.donutChart && total_original_size > 0) {
        const compressedPercent = (total_compressed_size / total_original_size) * 100;
        const savedPercent = 100 - compressedPercent;
        
        elements.donutChart.style.background = `conic-gradient(
            #667eea 0deg ${compressedPercent * 3.6}deg,
            #38ef7d ${compressedPercent * 3.6}deg 360deg
        )`;
    }
}

/**
 * Load files list
 */
async function loadFiles() {
    try {
        showLoadingState();
        
        const response = await api.getFiles({
            page: state.currentPage,
            per_page: CONFIG.DEFAULT_PAGE_SIZE,
            search: state.searchQuery,
            file_type: state.fileTypeFilter,
            sort_by: state.sortBy,
            sort_order: state.sortOrder
        });
        
        state.files = response.files || [];
        state.currentPage = response.page || 1;
        state.totalPages = response.pages || 1;
        
        renderFilesTable();
        updatePagination();
        
    } catch (error) {
        console.error('Failed to load files:', error);
        showToast('error', 'Error', 'Failed to load files');
    }
}

/**
 * Show loading state
 */
function showLoadingState() {
    if (elements.loadingState) {
        elements.loadingState.classList.remove('hidden');
    }
    if (elements.filesTableBody) {
        elements.filesTableBody.innerHTML = '';
    }
    if (elements.emptyState) {
        elements.emptyState.classList.add('hidden');
    }
}

/**
 * Render files table
 */
function renderFilesTable() {
    if (elements.loadingState) {
        elements.loadingState.classList.add('hidden');
    }
    
    if (!state.files || state.files.length === 0) {
        if (elements.emptyState) {
            elements.emptyState.classList.remove('hidden');
        }
        return;
    }
    
    if (elements.emptyState) {
        elements.emptyState.classList.add('hidden');
    }
    
    const html = state.files.map(file => {
        const fileInfo = getFileCategory(file.original_name);
        const savings = calculateSavings(file.original_size, file.compressed_size);
        
        return `
            <tr data-file-id="${file.id}">
                <td>
                    <div class="file-name-cell">
                        <div class="file-icon">
                            <i class="fas ${fileInfo.icon}"></i>
                        </div>
                        <span>${escapeHtml(file.original_name)}</span>
                    </div>
                </td>
                <td><span class="type-badge">${file.file_type || fileInfo.category}</span></td>
                <td>${formatFileSize(file.original_size)}</td>
                <td>${formatFileSize(file.compressed_size)}</td>
                <td><span class="savings-badge">-${savings}%</span></td>
                <td><span class="method-badge ${(file.compression_method || 'none').toLowerCase()}">${file.compression_method || 'None'}</span></td>
                <td>${formatDate(file.created_at)}</td>
                <td>
                    <div class="action-buttons">
                        <button class="action-btn download" title="Download" onclick="downloadFile(${file.id})">
                            <i class="fas fa-download"></i>
                        </button>
                        <button class="action-btn delete" title="Delete" onclick="showDeleteModal(${file.id}, '${escapeHtml(file.original_name)}')">
                            <i class="fas fa-trash"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `;
    }).join('');
    
    if (elements.filesTableBody) {
        elements.filesTableBody.innerHTML = html;
    }
}

/**
 * Update pagination UI
 */
function updatePagination() {
    if (elements.currentPageEl) {
        elements.currentPageEl.textContent = state.currentPage;
    }
    if (elements.totalPagesEl) {
        elements.totalPagesEl.textContent = state.totalPages;
    }
    if (elements.prevPageBtn) {
        elements.prevPageBtn.disabled = state.currentPage <= 1;
    }
    if (elements.nextPageBtn) {
        elements.nextPageBtn.disabled = state.currentPage >= state.totalPages;
    }
}

/**
 * Change page
 */
function changePage(delta) {
    const newPage = state.currentPage + delta;
    if (newPage >= 1 && newPage <= state.totalPages) {
        state.currentPage = newPage;
        loadFiles();
    }
}

/**
 * Handle search input
 */
function handleSearch(e) {
    state.searchQuery = e.target.value;
    state.currentPage = 1;
    loadFiles();
}

/**
 * Handle filter change
 */
function handleFilterChange(e) {
    state.fileTypeFilter = e.target.value;
    state.currentPage = 1;
    loadFiles();
}

/**
 * Handle file selection
 */
function handleFileSelect(e) {
    handleFilesDrop(e.target.files);
    e.target.value = ''; // Reset input
}

/**
 * Handle files drop
 */
function handleFilesDrop(files) {
    const fileList = Array.from(files);
    
    // Validate files
    for (const file of fileList) {
        if (file.size > CONFIG.MAX_FILE_SIZE) {
            showToast('error', 'File Too Large', `${file.name} exceeds ${formatFileSize(CONFIG.MAX_FILE_SIZE)} limit`);
            continue;
        }
        
        // Add to queue
        addToUploadQueue(file);
    }
    
    // Show upload queue
    if (state.uploadQueue.length > 0 && elements.uploadQueue) {
        elements.uploadQueue.classList.remove('hidden');
    }
}

/**
 * Add file to upload queue
 */
function addToUploadQueue(file) {
    // Check if already in queue
    if (state.uploadQueue.find(f => f.name === file.name && f.size === file.size)) {
        showToast('info', 'Already Added', `${file.name} is already in the queue`);
        return;
    }
    
    // Check queue limit
    if (state.uploadQueue.length >= CONFIG.MAX_FILES_PER_UPLOAD) {
        showToast('error', 'Queue Full', `Maximum ${CONFIG.MAX_FILES_PER_UPLOAD} files per upload`);
        return;
    }
    
    state.uploadQueue.push(file);
    renderUploadQueue();
}

/**
 * Render upload queue
 */
function renderUploadQueue() {
    if (!elements.queueList) return;
    
    const html = state.uploadQueue.map((file, index) => {
        const fileInfo = getFileCategory(file.name);
        
        return `
            <div class="queue-item" data-index="${index}">
                <div class="queue-item-info">
                    <div class="queue-item-icon">
                        <i class="fas ${fileInfo.icon}"></i>
                    </div>
                    <div>
                        <div class="queue-item-name">${escapeHtml(file.name)}</div>
                        <div class="queue-item-size">${formatFileSize(file.size)}</div>
                    </div>
                </div>
                <button class="queue-item-remove" onclick="removeFromQueue(${index})">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;
    }).join('');
    
    elements.queueList.innerHTML = html;
}

/**
 * Remove file from queue
 */
function removeFromQueue(index) {
    state.uploadQueue.splice(index, 1);
    renderUploadQueue();
    
    if (state.uploadQueue.length === 0 && elements.uploadQueue) {
        elements.uploadQueue.classList.add('hidden');
    }
}

/**
 * Clear upload queue
 */
function clearUploadQueue() {
    state.uploadQueue = [];
    renderUploadQueue();
    
    if (elements.uploadQueue) {
        elements.uploadQueue.classList.add('hidden');
    }
}

/**
 * Upload all files in queue
 */
async function uploadAllFiles() {
    if (state.uploadQueue.length === 0 || state.isUploading) return;
    
    state.isUploading = true;
    
    if (elements.uploadProgress) {
        elements.uploadProgress.classList.remove('hidden');
    }
    
    let successCount = 0;
    let failCount = 0;
    
    for (let i = 0; i < state.uploadQueue.length; i++) {
        const file = state.uploadQueue[i];
        
        if (elements.progressFileName) {
            elements.progressFileName.textContent = file.name;
        }
        if (elements.progressSize) {
            elements.progressSize.textContent = formatFileSize(file.size);
        }
        
        try {
            await api.uploadFile(file, (progress) => {
                updateUploadProgress(progress);
            });
            
            successCount++;
            
        } catch (error) {
            failCount++;
            showToast('error', 'Upload Failed', `${file.name}: ${error.message}`);
        }
    }
    
    state.isUploading = false;
    state.uploadQueue = [];
    
    if (elements.uploadQueue) {
        elements.uploadQueue.classList.add('hidden');
    }
    if (elements.uploadProgress) {
        elements.uploadProgress.classList.add('hidden');
    }
    
    // Show summary
    if (successCount > 0) {
        showToast('success', 'Upload Complete', `${successCount} file(s) uploaded successfully`);
    }
    
    // Refresh data
    await loadAnalytics();
    await loadFiles();
}

/**
 * Update upload progress bar
 */
function updateUploadProgress(progress) {
    if (elements.progressBar) {
        elements.progressBar.style.width = progress + '%';
    }
    if (elements.progressPercent) {
        elements.progressPercent.textContent = progress + '%';
    }
}

/**
 * Download file
 */
async function downloadFile(fileId) {
    try {
        showToast('info', 'Downloading', 'Preparing your file...');
        await api.downloadFile(fileId);
        showToast('success', 'Download Started', 'Your file download has begun');
    } catch (error) {
        showToast('error', 'Download Failed', error.message);
    }
}

/**
 * Show delete confirmation modal
 */
function showDeleteModal(fileId, fileName) {
    state.deleteFileId = fileId;
    
    if (elements.deleteFileName) {
        elements.deleteFileName.textContent = fileName;
    }
    
    if (elements.deleteModal) {
        elements.deleteModal.classList.remove('hidden');
    }
}

/**
 * Close all modals
 */
function closeModals() {
    document.querySelectorAll('.modal').forEach(modal => {
        modal.classList.add('hidden');
    });
    state.deleteFileId = null;
}

/**
 * Handle delete confirmation
 */
async function handleDeleteConfirm() {
    if (!state.deleteFileId) return;
    
    try {
        await api.deleteFile(state.deleteFileId);
        showToast('success', 'File Deleted', 'File has been permanently deleted');
        
        closeModals();
        await loadAnalytics();
        await loadFiles();
        
    } catch (error) {
        showToast('error', 'Delete Failed', error.message);
    }
}

/**
 * Show toast notification
 */
function showToast(type, title, message) {
    if (!elements.toastContainer) {
        // Create container if doesn't exist
        const container = document.createElement('div');
        container.id = 'toastContainer';
        container.className = 'toast-container';
        document.body.appendChild(container);
        elements.toastContainer = container;
    }
    
    const icons = {
        success: 'check',
        error: 'exclamation-triangle',
        info: 'info-circle'
    };
    
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <div class="toast-icon">
            <i class="fas fa-${icons[type]}"></i>
        </div>
        <div class="toast-content">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button class="toast-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    elements.toastContainer.appendChild(toast);
    
    // Auto remove after duration
    setTimeout(() => {
        toast.classList.add('toast-out');
        setTimeout(() => toast.remove(), 300);
    }, CONFIG.TOAST_DURATION);
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Debounce function
 */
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

// Make functions globally available
window.downloadFile = downloadFile;
window.showDeleteModal = showDeleteModal;
window.removeFromQueue = removeFromQueue;
