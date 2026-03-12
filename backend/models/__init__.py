"""
Cloud File Zipper - Models Package
==================================
Database models initialization and SQLAlchemy instance.
"""

from flask_sqlalchemy import SQLAlchemy

# Initialize SQLAlchemy instance
db = SQLAlchemy()

# Import models after db initialization to avoid circular imports
from .user_model import User, UserAnalytics
from .file_model import File, CompressionLog

__all__ = ['db', 'User', 'UserAnalytics', 'File', 'CompressionLog']
