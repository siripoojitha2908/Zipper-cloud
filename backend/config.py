"""
Cloud File Zipper - Configuration Module
=========================================
Contains all application configuration settings including
database, AWS S3, JWT, and Flask configurations.
"""

import os
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Base configuration class with common settings."""
    
    # ==========================================
    # Flask Configuration
    # ==========================================
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-super-secret-key-change-in-production')
    DEBUG = False
    TESTING = False
    
    # ==========================================
    # Database Configuration
    # ==========================================
    # Use SQLite for development, MySQL for production
    USE_SQLITE = os.getenv('USE_SQLITE', 'true').lower() == 'true'
    
    MYSQL_HOST = os.getenv('DB_HOST', 'localhost')
    MYSQL_PORT = int(os.getenv('DB_PORT', 3306))
    MYSQL_USER = os.getenv('DB_USER', 'root')
    MYSQL_PASSWORD = os.getenv('DB_PASSWORD', '')
    MYSQL_DATABASE = os.getenv('DB_NAME', 'zipper_cloud')
    
    # SQLAlchemy Database URI
    if USE_SQLITE:
        SQLALCHEMY_DATABASE_URI = 'sqlite:///zipper_cloud.db'
    else:
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@"
            f"{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
        )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  # Set to True for SQL query logging
    
    # ==========================================
    # JWT Configuration
    # ==========================================
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.getenv('JWT_EXPIRY_HOURS', 24)))
    JWT_ALGORITHM = 'HS256'
    
    # ==========================================
    # AWS S3 Configuration
    # ==========================================
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID', '')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', '')
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
    S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME', 'cloud-file-zipper')
    S3_URL_EXPIRATION = int(os.getenv('S3_URL_EXPIRATION', 3600))  # seconds
    
    # ==========================================
    # File Upload Configuration
    # ==========================================
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_FILE_SIZE_MB', 100)) * 1024 * 1024  # MB to bytes
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'temp_uploads')
    ALLOWED_EXTENSIONS = {
        'txt', 'csv', 'json', 'log', 'xml', 'html', 'css', 'js',
        'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
        'jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg',
        'mp3', 'wav', 'mp4', 'avi', 'mov',
        'zip', 'tar', 'gz', '7z', 'rar'
    }
    
    # ==========================================
    # Compression Configuration
    # ==========================================
    TEMP_COMPRESSION_FOLDER = os.getenv('TEMP_COMPRESSION_FOLDER', 'temp_compressed')
    
    # File types for Huffman compression (text-based files)
    HUFFMAN_COMPRESSIBLE = {'txt', 'csv', 'json', 'log', 'xml', 'html', 'css', 'js'}
    
    # File types to skip compression (already compressed or binary)
    SKIP_COMPRESSION = {'jpg', 'jpeg', 'png', 'gif', 'mp3', 'mp4', 'avi', 'mov', 'zip', 'tar', 'gz', '7z', 'rar'}
    
    # File types for gzip compression
    GZIP_COMPRESSIBLE = {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'bmp', 'svg'}
    
    # ==========================================
    # Logging Configuration
    # ==========================================
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    LOG_FILE = os.getenv('LOG_FILE', 'logs/app.log')


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    TESTING = False
    
    # Override with stricter settings for production
    SQLALCHEMY_ECHO = False


class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


# Configuration mapping
config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config():
    """Get configuration based on environment variable."""
    env = os.getenv('FLASK_ENV', 'development')
    return config_by_name.get(env, DevelopmentConfig)
