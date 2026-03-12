/**
 * Cloud File Zipper - Configuration
 * API and application configuration settings
 */

const CONFIG = {
    // API Configuration
    API_BASE_URL: 'http://localhost:5000/api',
    
    // File Upload Limits
    MAX_FILE_SIZE: 100 * 1024 * 1024, // 100MB
    MAX_FILES_PER_UPLOAD: 10,
    
    // Supported File Types with Categories
    FILE_CATEGORIES: {
        text: {
            extensions: ['.txt', '.md', '.json', '.xml', '.csv', '.log', '.yml', '.yaml'],
            icon: 'fa-file-lines',
            compression: 'HUFFMAN'
        },
        document: {
            extensions: ['.doc', '.docx', '.pdf', '.rtf', '.odt'],
            icon: 'fa-file-word',
            compression: 'GZIP'
        },
        code: {
            extensions: ['.js', '.ts', '.py', '.java', '.cpp', '.c', '.h', '.cs', '.php', '.rb', '.go', '.rs', '.swift', '.kt', '.html', '.css', '.scss', '.less', '.sql'],
            icon: 'fa-file-code',
            compression: 'HUFFMAN'
        },
        image: {
            extensions: ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.ico'],
            icon: 'fa-file-image',
            compression: 'NONE'
        },
        audio: {
            extensions: ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma'],
            icon: 'fa-file-audio',
            compression: 'NONE'
        },
        video: {
            extensions: ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'],
            icon: 'fa-file-video',
            compression: 'NONE'
        },
        archive: {
            extensions: ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2'],
            icon: 'fa-file-zipper',
            compression: 'NONE'
        },
        spreadsheet: {
            extensions: ['.xls', '.xlsx', '.ods', '.csv'],
            icon: 'fa-file-excel',
            compression: 'GZIP'
        },
        presentation: {
            extensions: ['.ppt', '.pptx', '.odp'],
            icon: 'fa-file-powerpoint',
            compression: 'GZIP'
        },
        data: {
            extensions: ['.db', '.sqlite', '.sql'],
            icon: 'fa-database',
            compression: 'GZIP'
        }
    },
    
    // Auth Token Key
    TOKEN_KEY: 'zipper_cloud_token',
    USER_KEY: 'zipper_cloud_user',
    
    // Toast Configuration
    TOAST_DURATION: 5000,
    
    // Pagination
    DEFAULT_PAGE_SIZE: 10,
    PAGE_SIZE_OPTIONS: [10, 25, 50, 100]
};

/**
 * Get file category and icon based on extension
 */
function getFileCategory(filename) {
    const ext = '.' + filename.split('.').pop().toLowerCase();
    
    for (const [category, data] of Object.entries(CONFIG.FILE_CATEGORIES)) {
        if (data.extensions.includes(ext)) {
            return {
                category,
                icon: data.icon,
                compression: data.compression
            };
        }
    }
    
    return {
        category: 'other',
        icon: 'fa-file',
        compression: 'GZIP'
    };
}

/**
 * Format file size to human readable format
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

/**
 * Format date to readable format
 */
function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    
    // If less than 24 hours, show relative time
    if (diff < 86400000) {
        if (diff < 60000) return 'Just now';
        if (diff < 3600000) return Math.floor(diff / 60000) + ' min ago';
        return Math.floor(diff / 3600000) + ' hours ago';
    }
    
    // If less than 7 days, show day name
    if (diff < 604800000) {
        const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
        return days[date.getDay()] + ', ' + date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    }
    
    // Otherwise show full date
    return date.toLocaleDateString('en-US', { 
        month: 'short', 
        day: 'numeric',
        year: date.getFullYear() !== now.getFullYear() ? 'numeric' : undefined
    });
}

/**
 * Calculate savings percentage
 */
function calculateSavings(originalSize, compressedSize) {
    if (originalSize === 0) return 0;
    return Math.round(((originalSize - compressedSize) / originalSize) * 100);
}

/**
 * Validate email format
 */
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

/**
 * Check password strength
 */
function checkPasswordStrength(password) {
    let strength = 0;
    let feedback = [];
    
    if (password.length >= 8) {
        strength += 25;
    } else {
        feedback.push('At least 8 characters');
    }
    
    if (/[a-z]/.test(password)) {
        strength += 25;
    } else {
        feedback.push('Lowercase letter');
    }
    
    if (/[A-Z]/.test(password)) {
        strength += 25;
    } else {
        feedback.push('Uppercase letter');
    }
    
    if (/[0-9]/.test(password) || /[^a-zA-Z0-9]/.test(password)) {
        strength += 25;
    } else {
        feedback.push('Number or symbol');
    }
    
    let level = 'weak';
    let color = '#f45c43';
    
    if (strength >= 75) {
        level = 'strong';
        color = '#38ef7d';
    } else if (strength >= 50) {
        level = 'medium';
        color = '#f2994a';
    }
    
    return { strength, level, color, feedback };
}

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { CONFIG, getFileCategory, formatFileSize, formatDate, calculateSavings, isValidEmail, checkPasswordStrength };
}
