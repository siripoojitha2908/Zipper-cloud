"""
Cloud File Zipper - Authentication Routes
=========================================
REST API endpoints for user registration and login.

Endpoints:
    POST /api/register - Register a new user
    POST /api/login - Authenticate and get JWT token
    GET /api/profile - Get current user profile (protected)
    PUT /api/profile - Update user profile (protected)
"""

import re
import logging
from flask import Blueprint, request, jsonify, g

from models import db, User, UserAnalytics
from utils.jwt_handler import generate_token, token_required, get_current_user_id

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/api')

# Email validation regex
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register a new user account.
    
    Request Body:
        {
            "email": "user@example.com",
            "password": "securepassword",
            "first_name": "John" (optional),
            "last_name": "Doe" (optional)
        }
    
    Response:
        201: User created successfully with JWT token
        400: Invalid input data
        409: Email already registered
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        # Extract and validate email
        email = data.get('email', '').strip().lower()
        if not email:
            return jsonify({
                'success': False,
                'message': 'Email is required'
            }), 400
        
        if not EMAIL_REGEX.match(email):
            return jsonify({
                'success': False,
                'message': 'Invalid email format'
            }), 400
        
        # Extract and validate password
        password = data.get('password', '')
        if not password:
            return jsonify({
                'success': False,
                'message': 'Password is required'
            }), 400
        
        if len(password) < 6:
            return jsonify({
                'success': False,
                'message': 'Password must be at least 6 characters'
            }), 400
        
        # Check if user already exists
        existing_user = User.find_by_email(email)
        if existing_user:
            return jsonify({
                'success': False,
                'message': 'Email is already registered'
            }), 409
        
        # Extract optional fields
        first_name = data.get('first_name', '').strip() or None
        last_name = data.get('last_name', '').strip() or None
        
        # Create new user
        user = User(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        
        db.session.add(user)
        db.session.commit()
        
        # Create analytics record for user
        analytics = UserAnalytics(user_id=user.id)
        db.session.add(analytics)
        db.session.commit()
        
        # Generate JWT token
        token = generate_token(user.id, user.email)
        
        logger.info(f"New user registered: {email}")
        
        return jsonify({
            'success': True,
            'message': 'Registration successful',
            'data': {
                'user': user.to_dict(),
                'token': token
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Registration error: {e}")
        return jsonify({
            'success': False,
            'message': 'Registration failed. Please try again.'
        }), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user and return JWT token.
    
    Request Body:
        {
            "email": "user@example.com",
            "password": "securepassword"
        }
    
    Response:
        200: Login successful with JWT token
        400: Invalid input data
        401: Invalid credentials
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        # Extract credentials
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        
        if not email or not password:
            return jsonify({
                'success': False,
                'message': 'Email and password are required'
            }), 400
        
        # Find user by email
        user = User.find_by_email(email)
        
        if not user:
            logger.warning(f"Login attempt for non-existent email: {email}")
            return jsonify({
                'success': False,
                'message': 'Invalid email or password'
            }), 401
        
        # Check if account is active
        if not user.is_active:
            logger.warning(f"Login attempt for inactive account: {email}")
            return jsonify({
                'success': False,
                'message': 'Account is disabled'
            }), 401
        
        # Verify password
        if not user.check_password(password):
            logger.warning(f"Failed login attempt for: {email}")
            return jsonify({
                'success': False,
                'message': 'Invalid email or password'
            }), 401
        
        # Generate JWT token
        token = generate_token(user.id, user.email)
        
        logger.info(f"User logged in: {email}")
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'data': {
                'user': user.to_dict(),
                'token': token
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({
            'success': False,
            'message': 'Login failed. Please try again.'
        }), 500


@auth_bp.route('/profile', methods=['GET'])
@token_required
def get_profile():
    """
    Get current user's profile information.
    
    Requires: JWT token in Authorization header
    
    Response:
        200: User profile data
        401: Unauthorized
    """
    try:
        user_id = get_current_user_id()
        user = User.find_by_id(user_id)
        
        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': {
                'user': user.to_dict()
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Get profile error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to retrieve profile'
        }), 500


@auth_bp.route('/profile', methods=['PUT'])
@token_required
def update_profile():
    """
    Update current user's profile.
    
    Requires: JWT token in Authorization header
    
    Request Body:
        {
            "first_name": "John" (optional),
            "last_name": "Doe" (optional),
            "current_password": "...", (required for password change)
            "new_password": "..." (optional)
        }
    
    Response:
        200: Profile updated successfully
        400: Invalid input
        401: Unauthorized or incorrect password
    """
    try:
        user_id = get_current_user_id()
        user = User.find_by_id(user_id)
        
        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404
        
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        # Update optional fields
        if 'first_name' in data:
            user.first_name = data['first_name'].strip() or None
        
        if 'last_name' in data:
            user.last_name = data['last_name'].strip() or None
        
        # Handle password change
        if 'new_password' in data and data['new_password']:
            current_password = data.get('current_password', '')
            
            if not current_password:
                return jsonify({
                    'success': False,
                    'message': 'Current password is required to set new password'
                }), 400
            
            if not user.check_password(current_password):
                return jsonify({
                    'success': False,
                    'message': 'Current password is incorrect'
                }), 401
            
            new_password = data['new_password']
            if len(new_password) < 6:
                return jsonify({
                    'success': False,
                    'message': 'New password must be at least 6 characters'
                }), 400
            
            user.set_password(new_password)
        
        db.session.commit()
        
        logger.info(f"Profile updated for user: {user.email}")
        
        return jsonify({
            'success': True,
            'message': 'Profile updated successfully',
            'data': {
                'user': user.to_dict()
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Update profile error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to update profile'
        }), 500


@auth_bp.route('/verify', methods=['GET'])
@token_required
def verify_token():
    """
    Verify if the current JWT token is valid.
    
    Requires: JWT token in Authorization header
    
    Response:
        200: Token is valid
        401: Token is invalid or expired
    """
    return jsonify({
        'success': True,
        'message': 'Token is valid',
        'data': {
            'user_id': g.current_user.get('user_id'),
            'email': g.current_user.get('email')
        }
    }), 200
