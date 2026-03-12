"""
Cloud File Zipper - File Routes
===============================
REST API endpoints for file upload, listing, and download.

Endpoints:
    POST /api/upload - Upload and compress a file
    GET /api/files - List user's files
    GET /api/download/<file_id> - Download a file
    DELETE /api/files/<file_id> - Delete a file
    GET /api/analytics - Get storage analytics
"""

import os
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file, g
from werkzeug.utils import secure_filename

from models import db, File, CompressionLog, UserAnalytics
from services.compressor import compress_file
from services.s3_service import s3_service, upload_to_s3, download_from_s3, get_download_url
from utils.jwt_handler import token_required, get_current_user_id

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint
file_bp = Blueprint('files', __name__, url_prefix='/api')

# Allowed file extensions
ALLOWED_EXTENSIONS = {
    'txt', 'csv', 'json', 'log', 'xml', 'html', 'css', 'js',
    'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
    'jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg',
    'mp3', 'wav', 'mp4', 'avi', 'mov',
    'zip', 'tar', 'gz', '7z'
}

# Maximum file size (100 MB)
MAX_FILE_SIZE = 100 * 1024 * 1024


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def format_size(size_bytes):
    """Format bytes to human-readable string."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


@file_bp.route('/upload', methods=['POST'])
@token_required
def upload_file():
    """
    Upload and compress a file.
    
    Requires: JWT token in Authorization header
    
    Request: multipart/form-data with 'file' field
    
    Processing Pipeline:
        1. Validate file
        2. Classify file type
        3. Apply compression (Huffman/GZIP/None)
        4. Upload to S3
        5. Save metadata to database
    
    Response:
        201: File uploaded successfully
        400: Invalid file or no file provided
        413: File too large
        500: Processing error
    """
    try:
        user_id = get_current_user_id()
        
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': 'No file provided'
            }), 400
        
        file = request.files['file']
        
        # Check if filename is empty
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': 'No file selected'
            }), 400
        
        # Validate file extension
        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'message': f'File type not allowed. Allowed types: {", ".join(sorted(ALLOWED_EXTENSIONS))}'
            }), 400
        
        # Secure the filename
        filename = secure_filename(file.filename)
        
        # Read file data
        file_data = file.read()
        original_size = len(file_data)
        
        # Check file size
        if original_size > MAX_FILE_SIZE:
            return jsonify({
                'success': False,
                'message': f'File too large. Maximum size is {format_size(MAX_FILE_SIZE)}'
            }), 413
        
        if original_size == 0:
            return jsonify({
                'success': False,
                'message': 'File is empty'
            }), 400
        
        logger.info(f"Processing upload: {filename} ({format_size(original_size)}) for user {user_id}")
        
        # Create compression log entry
        compression_log = CompressionLog(
            file_id=0,  # Will update after file is created
            user_id=user_id,
            operation_type='compress',
            status='processing'
        )
        
        try:
            # Compress the file
            compressed_data, stats = compress_file(filename, file_data)
            
            # Generate compressed filename
            file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
            compressed_name = f"{filename}.compressed"
            
            # Upload to S3
            s3_result = upload_to_s3(
                user_id=user_id,
                filename=compressed_name,
                file_data=compressed_data,
                content_type=file.content_type or 'application/octet-stream'
            )
            
            # Create file record in database
            file_record = File(
                user_id=user_id,
                original_name=filename,
                compressed_name=compressed_name,
                file_type=file_ext,
                mime_type=file.content_type,
                original_size=stats['original_size'],
                compressed_size=stats['compressed_size'],
                compression_method=stats['method'],
                s3_url=s3_result['s3_url'],
                s3_key=s3_result['s3_key']
            )
            
            db.session.add(file_record)
            db.session.commit()
            
            # Update user analytics
            analytics = UserAnalytics.get_or_create(user_id)
            analytics.update_stats(stats['original_size'], stats['compressed_size'])
            db.session.commit()
            
            # Update compression log
            compression_log.file_id = file_record.id
            compression_log.complete(success=True)
            db.session.add(compression_log)
            db.session.commit()
            
            logger.info(f"File uploaded successfully: {filename} -> {compressed_name} "
                       f"({stats['savings_percentage']:.2f}% saved)")
            
            return jsonify({
                'success': True,
                'message': 'File uploaded and compressed successfully',
                'data': {
                    'file': file_record.to_dict(),
                    'compression': {
                        'original_size': stats['original_size'],
                        'original_size_formatted': format_size(stats['original_size']),
                        'compressed_size': stats['compressed_size'],
                        'compressed_size_formatted': format_size(stats['compressed_size']),
                        'savings_percentage': stats['savings_percentage'],
                        'storage_saved': stats['storage_saved'],
                        'storage_saved_formatted': format_size(stats['storage_saved']),
                        'method': stats['method'],
                        'processing_time_ms': stats['processing_time_ms']
                    }
                }
            }), 201
            
        except Exception as e:
            compression_log.complete(success=False, error_message=str(e))
            db.session.add(compression_log)
            db.session.commit()
            raise
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Upload error: {e}")
        return jsonify({
            'success': False,
            'message': f'Upload failed: {str(e)}'
        }), 500


@file_bp.route('/files', methods=['GET'])
@token_required
def list_files():
    """
    List all files for the current user.
    
    Requires: JWT token in Authorization header
    
    Query Parameters:
        page: Page number (default: 1)
        per_page: Items per page (default: 20, max: 100)
        sort: Sort field (default: uploaded_at)
        order: Sort order (asc/desc, default: desc)
    
    Response:
        200: List of files with pagination info
        401: Unauthorized
    """
    try:
        user_id = get_current_user_id()
        
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        sort_field = request.args.get('sort', 'uploaded_at')
        sort_order = request.args.get('order', 'desc')
        
        # Build query
        query = File.query.filter_by(user_id=user_id, is_deleted=False)
        
        # Apply sorting
        if hasattr(File, sort_field):
            sort_column = getattr(File, sort_field)
            if sort_order.lower() == 'asc':
                query = query.order_by(sort_column.asc())
            else:
                query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(File.uploaded_at.desc())
        
        # Paginate results
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        files = [f.to_dict() for f in pagination.items]
        
        # Add formatted sizes
        for f in files:
            f['original_size_formatted'] = format_size(f['original_size'])
            f['compressed_size_formatted'] = format_size(f['compressed_size'])
            f['storage_saved_formatted'] = format_size(f['storage_saved'])
        
        return jsonify({
            'success': True,
            'data': {
                'files': files,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total_pages': pagination.pages,
                    'total_items': pagination.total,
                    'has_next': pagination.has_next,
                    'has_prev': pagination.has_prev
                }
            }
        }), 200
        
    except Exception as e:
        logger.error(f"List files error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to retrieve files'
        }), 500


@file_bp.route('/download/<int:file_id>', methods=['GET'])
@token_required
def download_file(file_id):
    """
    Download a file by ID.
    
    Requires: JWT token in Authorization header
    
    Returns a pre-signed URL for downloading the file from S3.
    
    Response:
        200: Download URL
        404: File not found
        401: Unauthorized
    """
    try:
        user_id = get_current_user_id()
        
        # Get file record
        file_record = File.get_by_id(file_id, user_id)
        
        if not file_record:
            return jsonify({
                'success': False,
                'message': 'File not found'
            }), 404
        
        # Generate pre-signed download URL
        download_url = get_download_url(
            file_record.s3_key,
            filename=file_record.original_name
        )
        
        logger.info(f"Download requested for file {file_id} by user {user_id}")
        
        return jsonify({
            'success': True,
            'data': {
                'download_url': download_url,
                'filename': file_record.original_name,
                'size': file_record.compressed_size,
                'size_formatted': format_size(file_record.compressed_size)
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Download error: {e}")
        return jsonify({
            'success': False,
            'message': f'Download failed: {str(e)}'
        }), 500


@file_bp.route('/files/<int:file_id>', methods=['DELETE'])
@token_required
def delete_file(file_id):
    """
    Delete a file by ID.
    
    Requires: JWT token in Authorization header
    
    Performs soft delete in database and removes file from S3.
    
    Response:
        200: File deleted successfully
        404: File not found
        401: Unauthorized
    """
    try:
        user_id = get_current_user_id()
        
        # Get file record
        file_record = File.get_by_id(file_id, user_id)
        
        if not file_record:
            return jsonify({
                'success': False,
                'message': 'File not found'
            }), 404
        
        # Delete from S3
        try:
            s3_service.delete_file(file_record.s3_key)
        except Exception as e:
            logger.warning(f"Failed to delete from S3: {e}")
        
        # Update analytics
        analytics = UserAnalytics.get_or_create(user_id)
        analytics.total_files = max(0, analytics.total_files - 1)
        analytics.total_original_size = max(0, analytics.total_original_size - file_record.original_size)
        analytics.total_compressed_size = max(0, analytics.total_compressed_size - file_record.compressed_size)
        analytics.total_storage_saved = max(0, analytics.total_storage_saved - file_record.storage_saved)
        
        # Soft delete file
        file_record.soft_delete()
        db.session.commit()
        
        logger.info(f"File {file_id} deleted by user {user_id}")
        
        return jsonify({
            'success': True,
            'message': 'File deleted successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Delete error: {e}")
        return jsonify({
            'success': False,
            'message': f'Delete failed: {str(e)}'
        }), 500


@file_bp.route('/analytics', methods=['GET'])
@token_required
def get_analytics():
    """
    Get storage analytics for the current user.
    
    Requires: JWT token in Authorization header
    
    Response:
        200: Analytics data including storage stats
        401: Unauthorized
    """
    try:
        user_id = get_current_user_id()
        
        # Get or create analytics
        analytics = UserAnalytics.get_or_create(user_id)
        
        # Calculate additional stats
        if analytics.total_original_size > 0:
            overall_savings = ((analytics.total_original_size - analytics.total_compressed_size) 
                             / analytics.total_original_size) * 100
        else:
            overall_savings = 0
        
        return jsonify({
            'success': True,
            'data': {
                'analytics': {
                    'total_files': analytics.total_files,
                    'total_original_size': analytics.total_original_size,
                    'total_original_size_formatted': format_size(analytics.total_original_size),
                    'total_compressed_size': analytics.total_compressed_size,
                    'total_compressed_size_formatted': format_size(analytics.total_compressed_size),
                    'total_storage_saved': analytics.total_storage_saved,
                    'total_storage_saved_formatted': format_size(analytics.total_storage_saved),
                    'overall_savings_percentage': round(overall_savings, 2),
                    'average_compression_ratio': float(analytics.average_compression_ratio),
                    'last_updated': analytics.last_updated.isoformat() if analytics.last_updated else None
                }
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Analytics error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to retrieve analytics'
        }), 500


@file_bp.route('/files/<int:file_id>', methods=['GET'])
@token_required
def get_file(file_id):
    """
    Get details for a specific file.
    
    Requires: JWT token in Authorization header
    
    Response:
        200: File details
        404: File not found
        401: Unauthorized
    """
    try:
        user_id = get_current_user_id()
        
        file_record = File.get_by_id(file_id, user_id)
        
        if not file_record:
            return jsonify({
                'success': False,
                'message': 'File not found'
            }), 404
        
        file_data = file_record.to_dict()
        file_data['original_size_formatted'] = format_size(file_data['original_size'])
        file_data['compressed_size_formatted'] = format_size(file_data['compressed_size'])
        file_data['storage_saved_formatted'] = format_size(file_data['storage_saved'])
        
        return jsonify({
            'success': True,
            'data': {
                'file': file_data
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Get file error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to retrieve file'
        }), 500
