-- ============================================
-- Cloud File Zipper - Database Schema
-- Storage Optimization System
-- ============================================

-- Create database
CREATE DATABASE IF NOT EXISTS cloud_file_zipper;
USE cloud_file_zipper;

-- ============================================
-- Users Table
-- Stores user authentication information
-- ============================================
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_email (email),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- Files Table
-- Stores file metadata and compression stats
-- ============================================
CREATE TABLE IF NOT EXISTS files (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    original_name VARCHAR(255) NOT NULL,
    compressed_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    mime_type VARCHAR(100),
    original_size BIGINT NOT NULL,
    compressed_size BIGINT NOT NULL,
    compression_ratio DECIMAL(5, 2) NOT NULL,
    storage_saved BIGINT NOT NULL,
    compression_method VARCHAR(50) NOT NULL,
    s3_url VARCHAR(512) NOT NULL,
    s3_key VARCHAR(255) NOT NULL,
    is_deleted BOOLEAN DEFAULT FALSE,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_file_type (file_type),
    INDEX idx_uploaded_at (uploaded_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- User Analytics Table
-- Aggregated storage statistics per user
-- ============================================
CREATE TABLE IF NOT EXISTS user_analytics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    total_files INT DEFAULT 0,
    total_original_size BIGINT DEFAULT 0,
    total_compressed_size BIGINT DEFAULT 0,
    total_storage_saved BIGINT DEFAULT 0,
    average_compression_ratio DECIMAL(5, 2) DEFAULT 0.00,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_analytics_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- Compression Logs Table
-- Detailed compression operation logs
-- ============================================
CREATE TABLE IF NOT EXISTS compression_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    file_id INT NOT NULL,
    user_id INT NOT NULL,
    operation_type ENUM('compress', 'decompress') NOT NULL,
    status ENUM('pending', 'processing', 'completed', 'failed') NOT NULL,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP NULL,
    processing_time_ms INT,
    error_message TEXT,
    
    FOREIGN KEY (file_id) REFERENCES files(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_compression_logs_file_id (file_id),
    INDEX idx_compression_logs_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- Triggers for Auto-updating Analytics
-- ============================================

DELIMITER //

-- Trigger: Update analytics after file insert
CREATE TRIGGER after_file_insert
AFTER INSERT ON files
FOR EACH ROW
BEGIN
    INSERT INTO user_analytics (user_id, total_files, total_original_size, total_compressed_size, total_storage_saved, average_compression_ratio)
    VALUES (NEW.user_id, 1, NEW.original_size, NEW.compressed_size, NEW.storage_saved, NEW.compression_ratio)
    ON DUPLICATE KEY UPDATE
        total_files = total_files + 1,
        total_original_size = total_original_size + NEW.original_size,
        total_compressed_size = total_compressed_size + NEW.compressed_size,
        total_storage_saved = total_storage_saved + NEW.storage_saved,
        average_compression_ratio = (total_compressed_size / total_original_size) * 100;
END //

-- Trigger: Update analytics after file delete
CREATE TRIGGER after_file_delete
AFTER DELETE ON files
FOR EACH ROW
BEGIN
    UPDATE user_analytics
    SET 
        total_files = GREATEST(total_files - 1, 0),
        total_original_size = GREATEST(total_original_size - OLD.original_size, 0),
        total_compressed_size = GREATEST(total_compressed_size - OLD.compressed_size, 0),
        total_storage_saved = GREATEST(total_storage_saved - OLD.storage_saved, 0),
        average_compression_ratio = CASE 
            WHEN total_original_size > 0 THEN (total_compressed_size / total_original_size) * 100
            ELSE 0 
        END
    WHERE user_id = OLD.user_id;
END //

DELIMITER ;

-- ============================================
-- Sample Data for Testing (Optional)
-- ============================================
-- INSERT INTO users (email, password_hash, first_name, last_name)
-- VALUES ('test@example.com', 'hashed_password_here', 'Test', 'User');
