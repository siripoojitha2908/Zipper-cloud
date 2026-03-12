"""
Cloud File Zipper - Flask Application
=====================================
Main Flask application with all routes and configurations.

API Endpoints:
    Authentication:
        POST /api/register - Register new user
        POST /api/login - Login and get JWT token
        GET /api/profile - Get user profile
        PUT /api/profile - Update user profile
        GET /api/verify - Verify JWT token

    Files:
        POST /api/upload - Upload and compress file
        GET /api/files - List user's files
        GET /api/files/<id> - Get file details
        GET /api/download/<id> - Get download URL
        DELETE /api/files/<id> - Delete file

    Analytics:
        GET /api/analytics - Get storage analytics
"""

import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, jsonify
from flask_cors import CORS

from config import get_config
from models import db
from routes import auth_bp, file_bp

# Configure logging
def setup_logging(app):
    """Configure application logging."""
    log_level = getattr(logging, app.config.get('LOG_LEVEL', 'INFO'))
    log_format = app.config.get('LOG_FORMAT', 
                                '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(app.config.get('LOG_FILE', 'logs/app.log'))
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Configure root logger
    logging.basicConfig(level=log_level, format=log_format)
    
    # Add file handler
    log_file = app.config.get('LOG_FILE', 'logs/app.log')
    file_handler = RotatingFileHandler(
        log_file, maxBytes=10*1024*1024, backupCount=5
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(logging.Formatter(log_format))
    
    app.logger.addHandler(file_handler)
    app.logger.setLevel(log_level)
    
    app.logger.info("Logging configured successfully")


def create_app(config_class=None):
    """
    Application factory function.
    
    Args:
        config_class: Configuration class to use (defaults to environment-based)
    
    Returns:
        Flask application instance
    """
    app = Flask(__name__)
    
    # Load configuration
    if config_class is None:
        config_class = get_config()
    app.config.from_object(config_class)
    
    # Setup logging
    setup_logging(app)
    
    # Initialize extensions
    db.init_app(app)
    
    # Enable CORS for frontend
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://127.0.0.1:3000", 
                       "http://localhost:5500", "http://127.0.0.1:5500",
                       "http://localhost:8080", "http://127.0.0.1:8080"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(file_bp)
    
    # Create database tables
    with app.app_context():
        db.create_all()
        app.logger.info("Database tables created/verified")
    
    # Register error handlers
    register_error_handlers(app)
    
    # Health check endpoint
    @app.route('/health')
    def health_check():
        """Health check endpoint for monitoring."""
        return jsonify({
            'status': 'healthy',
            'service': 'cloud-file-zipper'
        }), 200
    
    # Root endpoint
    @app.route('/')
    def index():
        """Root endpoint with API information."""
        return jsonify({
            'name': 'Cloud File Zipper API',
            'version': '1.0.0',
            'description': 'Efficient cloud storage optimization through intelligent compression',
            'endpoints': {
                'auth': {
                    'register': 'POST /api/register',
                    'login': 'POST /api/login',
                    'profile': 'GET/PUT /api/profile',
                    'verify': 'GET /api/verify'
                },
                'files': {
                    'upload': 'POST /api/upload',
                    'list': 'GET /api/files',
                    'download': 'GET /api/download/<file_id>',
                    'delete': 'DELETE /api/files/<file_id>'
                },
                'analytics': {
                    'stats': 'GET /api/analytics'
                }
            }
        }), 200
    
    app.logger.info("Cloud File Zipper application initialized successfully")
    return app


def register_error_handlers(app):
    """Register global error handlers."""
    
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            'success': False,
            'message': 'Bad request',
            'error': str(error)
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            'success': False,
            'message': 'Unauthorized',
            'error': 'Authentication required'
        }), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            'success': False,
            'message': 'Forbidden',
            'error': 'Access denied'
        }), 403
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'success': False,
            'message': 'Not found',
            'error': 'Resource not found'
        }), 404
    
    @app.errorhandler(413)
    def request_entity_too_large(error):
        return jsonify({
            'success': False,
            'message': 'File too large',
            'error': 'The uploaded file exceeds the maximum allowed size'
        }), 413
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f"Internal server error: {error}")
        return jsonify({
            'success': False,
            'message': 'Internal server error',
            'error': 'An unexpected error occurred'
        }), 500


# Create app instance for running directly
app = create_app()

if __name__ == '__main__':
    # Run the application
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug
    )
