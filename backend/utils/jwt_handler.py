"""
Cloud File Zipper - JWT Handler
===============================
JWT token generation and validation utilities for authentication.
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from functools import wraps

import jwt
from flask import request, jsonify, g

# Configure logging
logger = logging.getLogger(__name__)

# JWT Configuration
JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRY_HOURS = int(os.getenv('JWT_EXPIRY_HOURS', 24))


class JWTHandler:
    """
    JWT token handler for user authentication.
    
    Provides:
    - Token generation with expiration
    - Token validation and decoding
    - Flask request authentication decorator
    """
    
    def __init__(self, secret_key: str = None, algorithm: str = None,
                 expiry_hours: int = None):
        """
        Initialize JWT handler.
        
        Args:
            secret_key: Secret key for signing tokens
            algorithm: JWT algorithm (default: HS256)
            expiry_hours: Token expiration in hours
        """
        self.secret_key = secret_key or JWT_SECRET_KEY
        self.algorithm = algorithm or JWT_ALGORITHM
        self.expiry_hours = expiry_hours or JWT_EXPIRY_HOURS
        
        logger.info("JWTHandler initialized")
    
    def generate_token(self, user_id: int, email: str, 
                       additional_claims: Dict[str, Any] = None) -> str:
        """
        Generate a JWT token for a user.
        
        Args:
            user_id: User's database ID
            email: User's email address
            additional_claims: Optional additional claims to include
            
        Returns:
            Encoded JWT token string
        """
        now = datetime.utcnow()
        expiry = now + timedelta(hours=self.expiry_hours)
        
        payload = {
            'user_id': user_id,
            'email': email,
            'iat': now,  # Issued at
            'exp': expiry,  # Expiration time
            'type': 'access'
        }
        
        # Add any additional claims
        if additional_claims:
            payload.update(additional_claims)
        
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        
        logger.debug(f"Generated token for user {user_id}")
        return token
    
    def decode_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Decode and validate a JWT token.
        
        Args:
            token: JWT token string
            
        Returns:
            Decoded payload dictionary or None if invalid
        """
        try:
            payload = jwt.decode(
                token, 
                self.secret_key, 
                algorithms=[self.algorithm]
            )
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.warning("Token has expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None
    
    def validate_token(self, token: str) -> tuple:
        """
        Validate a token and return status.
        
        Args:
            token: JWT token string
            
        Returns:
            Tuple of (is_valid: bool, payload_or_error: dict/str)
        """
        try:
            payload = jwt.decode(
                token, 
                self.secret_key, 
                algorithms=[self.algorithm]
            )
            return True, payload
            
        except jwt.ExpiredSignatureError:
            return False, "Token has expired"
        except jwt.InvalidTokenError as e:
            return False, f"Invalid token: {str(e)}"
    
    def get_user_id_from_token(self, token: str) -> Optional[int]:
        """
        Extract user ID from a valid token.
        
        Args:
            token: JWT token string
            
        Returns:
            User ID or None if token is invalid
        """
        payload = self.decode_token(token)
        if payload:
            return payload.get('user_id')
        return None
    
    def refresh_token(self, token: str) -> Optional[str]:
        """
        Generate a new token from a valid (possibly expiring) token.
        
        Args:
            token: Current JWT token
            
        Returns:
            New JWT token or None if original is invalid
        """
        try:
            # Decode without verification to get payload
            # (but still check signature)
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={'verify_exp': False}  # Allow expired tokens for refresh
            )
            
            user_id = payload.get('user_id')
            email = payload.get('email')
            
            if user_id and email:
                return self.generate_token(user_id, email)
            return None
            
        except jwt.InvalidTokenError:
            return None


# Create singleton instance
jwt_handler = JWTHandler()


def token_required(f):
    """
    Decorator to protect routes with JWT authentication.
    
    Extracts token from Authorization header (Bearer token)
    and validates it. If valid, sets g.current_user with user info.
    
    Usage:
        @app.route('/protected')
        @token_required
        def protected_route():
            user_id = g.current_user['user_id']
            ...
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        
        if auth_header:
            try:
                # Expected format: "Bearer <token>"
                parts = auth_header.split()
                if len(parts) == 2 and parts[0].lower() == 'bearer':
                    token = parts[1]
            except Exception:
                pass
        
        if not token:
            return jsonify({
                'success': False,
                'message': 'Authentication token is missing',
                'error': 'unauthorized'
            }), 401
        
        # Validate token
        is_valid, result = jwt_handler.validate_token(token)
        
        if not is_valid:
            return jsonify({
                'success': False,
                'message': result,
                'error': 'unauthorized'
            }), 401
        
        # Set current user in Flask g object
        g.current_user = result
        
        return f(*args, **kwargs)
    
    return decorated


def get_current_user_id() -> Optional[int]:
    """
    Get the current user ID from the request context.
    
    Returns:
        User ID or None if not authenticated
    """
    if hasattr(g, 'current_user') and g.current_user:
        return g.current_user.get('user_id')
    return None


def generate_token(user_id: int, email: str) -> str:
    """
    Convenience function to generate a JWT token.
    
    Args:
        user_id: User's database ID
        email: User's email address
        
    Returns:
        JWT token string
    """
    return jwt_handler.generate_token(user_id, email)


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Convenience function to decode a JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded payload or None
    """
    return jwt_handler.decode_token(token)
