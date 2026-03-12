"""
Cloud File Zipper - User Model
==============================
SQLAlchemy model for user authentication and management.
"""

from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from . import db


class User(db.Model):
    """
    User model for authentication and file ownership.
    
    Attributes:
        id: Primary key
        email: Unique email address for login
        password_hash: Bcrypt hashed password
        first_name: User's first name
        last_name: User's last name
        is_active: Account active status
        created_at: Account creation timestamp
        updated_at: Last update timestamp
    """
    
    __tablename__ = 'users'
    
    # Primary key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # Authentication fields
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Profile fields
    first_name = db.Column(db.String(100), nullable=True)
    last_name = db.Column(db.String(100), nullable=True)
    
    # Status fields
    is_active = db.Column(db.Boolean, default=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    files = db.relationship('File', backref='owner', lazy='dynamic', cascade='all, delete-orphan')
    analytics = db.relationship('UserAnalytics', backref='user', uselist=False, cascade='all, delete-orphan')
    
    def __init__(self, email, password, first_name=None, last_name=None):
        """
        Initialize a new user.
        
        Args:
            email: User's email address
            password: Plain text password (will be hashed)
            first_name: Optional first name
            last_name: Optional last name
        """
        self.email = email.lower().strip()
        self.set_password(password)
        self.first_name = first_name
        self.last_name = last_name
    
    def set_password(self, password):
        """
        Hash and set the user's password.
        
        Args:
            password: Plain text password to hash
        """
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """
        Verify a password against the stored hash.
        
        Args:
            password: Plain text password to verify
            
        Returns:
            bool: True if password matches, False otherwise
        """
        return check_password_hash(self.password_hash, password)
    
    @property
    def full_name(self):
        """Get user's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name or self.last_name or self.email
    
    def to_dict(self):
        """
        Convert user object to dictionary for JSON serialization.
        
        Returns:
            dict: User data without sensitive information
        """
        return {
            'id': self.id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.full_name,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @staticmethod
    def find_by_email(email):
        """
        Find a user by email address.
        
        Args:
            email: Email address to search for
            
        Returns:
            User: User object if found, None otherwise
        """
        return User.query.filter_by(email=email.lower().strip()).first()
    
    @staticmethod
    def find_by_id(user_id):
        """
        Find a user by ID.
        
        Args:
            user_id: User ID to search for
            
        Returns:
            User: User object if found, None otherwise
        """
        return User.query.get(user_id)
    
    def __repr__(self):
        return f'<User {self.email}>'


class UserAnalytics(db.Model):
    """
    Aggregated analytics for user storage statistics.
    
    Attributes:
        id: Primary key
        user_id: Foreign key to users table
        total_files: Total number of files uploaded
        total_original_size: Sum of all original file sizes
        total_compressed_size: Sum of all compressed file sizes
        total_storage_saved: Total bytes saved through compression
        average_compression_ratio: Average compression ratio percentage
    """
    
    __tablename__ = 'user_analytics'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    
    # Statistics
    total_files = db.Column(db.Integer, default=0)
    total_original_size = db.Column(db.BigInteger, default=0)
    total_compressed_size = db.Column(db.BigInteger, default=0)
    total_storage_saved = db.Column(db.BigInteger, default=0)
    average_compression_ratio = db.Column(db.Numeric(5, 2), default=0.00)
    
    # Timestamps
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert analytics to dictionary."""
        return {
            'total_files': self.total_files,
            'total_original_size': self.total_original_size,
            'total_compressed_size': self.total_compressed_size,
            'total_storage_saved': self.total_storage_saved,
            'average_compression_ratio': float(self.average_compression_ratio) if self.average_compression_ratio else 0,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None
        }
    
    @staticmethod
    def get_or_create(user_id):
        """Get existing analytics or create new one for user."""
        analytics = UserAnalytics.query.filter_by(user_id=user_id).first()
        if not analytics:
            analytics = UserAnalytics(user_id=user_id)
            db.session.add(analytics)
            db.session.commit()
        return analytics
    
    def update_stats(self, original_size, compressed_size):
        """
        Update analytics after file upload.
        
        Args:
            original_size: Original file size in bytes
            compressed_size: Compressed file size in bytes
        """
        self.total_files += 1
        self.total_original_size += original_size
        self.total_compressed_size += compressed_size
        self.total_storage_saved += (original_size - compressed_size)
        
        if self.total_original_size > 0:
            self.average_compression_ratio = (self.total_compressed_size / self.total_original_size) * 100
    
    def __repr__(self):
        return f'<UserAnalytics user_id={self.user_id}>'
