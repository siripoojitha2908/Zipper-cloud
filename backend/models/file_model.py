"""
Cloud File Zipper - File Model
==============================
SQLAlchemy model for file metadata and compression statistics.
"""

from datetime import datetime
from . import db


class File(db.Model):
    """
    File model for storing file metadata and compression statistics.
    
    Attributes:
        id: Primary key
        user_id: Foreign key to users table
        original_name: Original filename
        compressed_name: Filename after compression
        file_type: File extension
        mime_type: MIME type of the file
        original_size: Original file size in bytes
        compressed_size: Compressed file size in bytes
        compression_ratio: Compression ratio percentage
        storage_saved: Bytes saved through compression
        compression_method: Method used (huffman, gzip, none)
        s3_url: URL to file in S3
        s3_key: S3 object key
        is_deleted: Soft delete flag
        uploaded_at: Upload timestamp
    """
    
    __tablename__ = 'files'
    
    # Primary key
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    
    # Foreign key
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # File information
    original_name = db.Column(db.String(255), nullable=False)
    compressed_name = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(50), nullable=False, index=True)
    mime_type = db.Column(db.String(100), nullable=True)
    
    # Size and compression statistics
    original_size = db.Column(db.BigInteger, nullable=False)
    compressed_size = db.Column(db.BigInteger, nullable=False)
    compression_ratio = db.Column(db.Numeric(5, 2), nullable=False)
    storage_saved = db.Column(db.BigInteger, nullable=False)
    compression_method = db.Column(db.String(50), nullable=False)
    
    # S3 storage information
    s3_url = db.Column(db.String(512), nullable=False)
    s3_key = db.Column(db.String(255), nullable=False)
    
    # Status
    is_deleted = db.Column(db.Boolean, default=False)
    
    # Timestamps
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    compression_logs = db.relationship('CompressionLog', backref='file', lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, user_id, original_name, compressed_name, file_type, 
                 original_size, compressed_size, compression_method, s3_url, s3_key,
                 mime_type=None):
        """
        Initialize a new file record.
        
        Args:
            user_id: Owner user ID
            original_name: Original filename
            compressed_name: Compressed filename
            file_type: File extension
            original_size: Original size in bytes
            compressed_size: Compressed size in bytes
            compression_method: Compression method used
            s3_url: S3 URL
            s3_key: S3 object key
            mime_type: Optional MIME type
        """
        self.user_id = user_id
        self.original_name = original_name
        self.compressed_name = compressed_name
        self.file_type = file_type
        self.mime_type = mime_type
        self.original_size = original_size
        self.compressed_size = compressed_size
        self.compression_method = compression_method
        self.s3_url = s3_url
        self.s3_key = s3_key
        
        # Calculate compression statistics
        self.storage_saved = original_size - compressed_size
        if original_size > 0:
            self.compression_ratio = (compressed_size / original_size) * 100
        else:
            self.compression_ratio = 100.0
    
    @property
    def savings_percentage(self):
        """Calculate percentage of storage saved."""
        if self.original_size > 0:
            return ((self.original_size - self.compressed_size) / self.original_size) * 100
        return 0.0
    
    def to_dict(self):
        """
        Convert file object to dictionary for JSON serialization.
        
        Returns:
            dict: File data including compression statistics
        """
        return {
            'id': self.id,
            'original_name': self.original_name,
            'compressed_name': self.compressed_name,
            'file_type': self.file_type,
            'mime_type': self.mime_type,
            'original_size': self.original_size,
            'compressed_size': self.compressed_size,
            'compression_ratio': float(self.compression_ratio),
            'storage_saved': self.storage_saved,
            'savings_percentage': round(self.savings_percentage, 2),
            'compression_method': self.compression_method,
            's3_url': self.s3_url,
            'uploaded_at': self.uploaded_at.isoformat() if self.uploaded_at else None
        }
    
    @staticmethod
    def get_user_files(user_id, include_deleted=False):
        """
        Get all files for a user.
        
        Args:
            user_id: User ID to get files for
            include_deleted: Whether to include soft-deleted files
            
        Returns:
            list: List of File objects
        """
        query = File.query.filter_by(user_id=user_id)
        if not include_deleted:
            query = query.filter_by(is_deleted=False)
        return query.order_by(File.uploaded_at.desc()).all()
    
    @staticmethod
    def get_by_id(file_id, user_id=None):
        """
        Get a file by ID, optionally filtered by user.
        
        Args:
            file_id: File ID to retrieve
            user_id: Optional user ID to verify ownership
            
        Returns:
            File: File object if found, None otherwise
        """
        query = File.query.filter_by(id=file_id, is_deleted=False)
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.first()
    
    def soft_delete(self):
        """Mark file as deleted without removing from database."""
        self.is_deleted = True
    
    @staticmethod
    def format_size(size_bytes):
        """
        Format bytes to human-readable string.
        
        Args:
            size_bytes: Size in bytes
            
        Returns:
            str: Formatted size string (e.g., "1.5 MB")
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
    
    def __repr__(self):
        return f'<File {self.original_name} ({self.id})>'


class CompressionLog(db.Model):
    """
    Compression operation log for tracking processing history.
    
    Attributes:
        id: Primary key
        file_id: Foreign key to files table
        user_id: Foreign key to users table
        operation_type: 'compress' or 'decompress'
        status: 'pending', 'processing', 'completed', 'failed'
        start_time: Operation start timestamp
        end_time: Operation end timestamp
        processing_time_ms: Processing duration in milliseconds
        error_message: Error message if failed
    """
    
    __tablename__ = 'compression_logs'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    file_id = db.Column(db.Integer, db.ForeignKey('files.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Operation details
    operation_type = db.Column(db.Enum('compress', 'decompress'), nullable=False)
    status = db.Column(db.Enum('pending', 'processing', 'completed', 'failed'), nullable=False)
    
    # Timestamps
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime, nullable=True)
    
    # Performance tracking
    processing_time_ms = db.Column(db.Integer, nullable=True)
    
    # Error handling
    error_message = db.Column(db.Text, nullable=True)
    
    def to_dict(self):
        """Convert log to dictionary."""
        return {
            'id': self.id,
            'file_id': self.file_id,
            'operation_type': self.operation_type,
            'status': self.status,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'processing_time_ms': self.processing_time_ms,
            'error_message': self.error_message
        }
    
    def complete(self, success=True, error_message=None):
        """
        Mark operation as completed.
        
        Args:
            success: Whether operation succeeded
            error_message: Optional error message if failed
        """
        self.end_time = datetime.utcnow()
        self.status = 'completed' if success else 'failed'
        self.error_message = error_message
        
        if self.start_time:
            delta = self.end_time - self.start_time
            self.processing_time_ms = int(delta.total_seconds() * 1000)
    
    def __repr__(self):
        return f'<CompressionLog {self.id} - {self.operation_type} - {self.status}>'
