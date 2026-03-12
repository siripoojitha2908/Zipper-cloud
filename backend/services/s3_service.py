"""
Cloud File Zipper - AWS S3 Service
==================================
Handles all AWS S3 operations including file upload, download,
and URL generation.
"""

import os
import logging
from typing import Optional, Dict, Any, BinaryIO
from datetime import datetime
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

# Configure logging
logger = logging.getLogger(__name__)


class S3Service:
    """
    AWS S3 service for file storage operations.
    
    Handles:
    - File uploads to S3
    - File downloads from S3
    - Pre-signed URL generation
    - File deletion
    - Bucket management
    
    Directory structure in S3:
    bucket/
        users/
            {user_id}/
                compressed_files/
                    {timestamp}_{filename}
    """
    
    def __init__(self, aws_access_key: str = None, aws_secret_key: str = None,
                 region: str = None, bucket_name: str = None):
        """
        Initialize S3 service with AWS credentials.
        
        Args:
            aws_access_key: AWS access key ID (or use env var)
            aws_secret_key: AWS secret access key (or use env var)
            region: AWS region (default: us-east-1)
            bucket_name: S3 bucket name
        """
        # Get credentials from parameters or environment
        self.aws_access_key = aws_access_key or os.getenv('AWS_ACCESS_KEY_ID')
        self.aws_secret_key = aws_secret_key or os.getenv('AWS_SECRET_ACCESS_KEY')
        self.region = region or os.getenv('AWS_REGION', 'us-east-1')
        self.bucket_name = bucket_name or os.getenv('S3_BUCKET_NAME', 'cloud-file-zipper')
        self.url_expiration = int(os.getenv('S3_URL_EXPIRATION', 3600))
        
        # Initialize S3 client
        self._init_client()
        
        logger.info(f"S3Service initialized for bucket: {self.bucket_name}")
    
    def _init_client(self):
        """Initialize the boto3 S3 client."""
        try:
            if self.aws_access_key and self.aws_secret_key:
                self.s3_client = boto3.client(
                    's3',
                    aws_access_key_id=self.aws_access_key,
                    aws_secret_access_key=self.aws_secret_key,
                    region_name=self.region
                )
            else:
                # Use default credential chain (IAM role, ~/.aws/credentials, etc.)
                self.s3_client = boto3.client('s3', region_name=self.region)
            
            logger.debug("S3 client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize S3 client: {e}")
            self.s3_client = None
    
    def _generate_s3_key(self, user_id: int, filename: str) -> str:
        """
        Generate a unique S3 object key for the file.
        
        Format: users/{user_id}/compressed_files/{timestamp}_{filename}
        
        Args:
            user_id: User ID for directory structure
            filename: Original filename
            
        Returns:
            S3 object key string
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        safe_filename = self._sanitize_filename(filename)
        return f"users/{user_id}/compressed_files/{timestamp}_{safe_filename}"
    
    def _sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename for safe S3 storage.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove path components and keep only filename
        filename = os.path.basename(filename)
        # Replace spaces and special characters
        safe_chars = []
        for char in filename:
            if char.isalnum() or char in '._-':
                safe_chars.append(char)
            else:
                safe_chars.append('_')
        return ''.join(safe_chars)
    
    def upload_file(self, user_id: int, filename: str, file_data: bytes,
                    content_type: str = 'application/octet-stream',
                    metadata: Dict[str, str] = None) -> Dict[str, Any]:
        """
        Upload a file to S3.
        
        Args:
            user_id: User ID for directory organization
            filename: Original filename
            file_data: File content as bytes
            content_type: MIME type of the file
            metadata: Optional metadata to attach to the object
            
        Returns:
            Dictionary with upload results including S3 URL and key
            
        Raises:
            Exception: If upload fails
        """
        if not self.s3_client:
            raise Exception("S3 client not initialized")
        
        s3_key = self._generate_s3_key(user_id, filename)
        
        try:
            # Prepare upload parameters
            upload_params = {
                'Bucket': self.bucket_name,
                'Key': s3_key,
                'Body': file_data,
                'ContentType': content_type
            }
            
            if metadata:
                upload_params['Metadata'] = metadata
            
            # Upload to S3
            logger.info(f"Uploading file to S3: {s3_key}")
            self.s3_client.put_object(**upload_params)
            
            # Generate URL
            s3_url = self._get_object_url(s3_key)
            
            logger.info(f"File uploaded successfully: {s3_key}")
            
            return {
                'success': True,
                's3_key': s3_key,
                's3_url': s3_url,
                'bucket': self.bucket_name,
                'size': len(file_data)
            }
            
        except ClientError as e:
            logger.error(f"S3 upload failed: {e}")
            raise Exception(f"Failed to upload file to S3: {e}")
        except NoCredentialsError:
            logger.error("AWS credentials not found")
            raise Exception("AWS credentials not configured")
    
    def download_file(self, s3_key: str) -> bytes:
        """
        Download a file from S3.
        
        Args:
            s3_key: S3 object key
            
        Returns:
            File content as bytes
            
        Raises:
            Exception: If download fails
        """
        if not self.s3_client:
            raise Exception("S3 client not initialized")
        
        try:
            logger.info(f"Downloading file from S3: {s3_key}")
            
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            file_data = response['Body'].read()
            logger.info(f"File downloaded successfully: {len(file_data)} bytes")
            
            return file_data
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code == 'NoSuchKey':
                logger.error(f"File not found in S3: {s3_key}")
                raise Exception("File not found")
            logger.error(f"S3 download failed: {e}")
            raise Exception(f"Failed to download file from S3: {e}")
    
    def generate_presigned_url(self, s3_key: str, expiration: int = None,
                                download_filename: str = None) -> str:
        """
        Generate a pre-signed URL for temporary file access.
        
        Args:
            s3_key: S3 object key
            expiration: URL expiration time in seconds
            download_filename: Optional filename for Content-Disposition header
            
        Returns:
            Pre-signed URL string
        """
        if not self.s3_client:
            raise Exception("S3 client not initialized")
        
        expiration = expiration or self.url_expiration
        
        try:
            params = {
                'Bucket': self.bucket_name,
                'Key': s3_key
            }
            
            # Add Content-Disposition for download filename
            if download_filename:
                params['ResponseContentDisposition'] = f'attachment; filename="{download_filename}"'
            
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params=params,
                ExpiresIn=expiration
            )
            
            logger.debug(f"Generated pre-signed URL for: {s3_key}")
            return url
            
        except ClientError as e:
            logger.error(f"Failed to generate pre-signed URL: {e}")
            raise Exception(f"Failed to generate download URL: {e}")
    
    def delete_file(self, s3_key: str) -> bool:
        """
        Delete a file from S3.
        
        Args:
            s3_key: S3 object key to delete
            
        Returns:
            True if deletion successful
        """
        if not self.s3_client:
            raise Exception("S3 client not initialized")
        
        try:
            logger.info(f"Deleting file from S3: {s3_key}")
            
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            logger.info(f"File deleted successfully: {s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"S3 deletion failed: {e}")
            raise Exception(f"Failed to delete file from S3: {e}")
    
    def _get_object_url(self, s3_key: str) -> str:
        """
        Get the public URL for an S3 object.
        
        Args:
            s3_key: S3 object key
            
        Returns:
            S3 object URL
        """
        return f"https://{self.bucket_name}.s3.{self.region}.amazonaws.com/{s3_key}"
    
    def file_exists(self, s3_key: str) -> bool:
        """
        Check if a file exists in S3.
        
        Args:
            s3_key: S3 object key to check
            
        Returns:
            True if file exists
        """
        if not self.s3_client:
            return False
        
        try:
            self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return True
        except ClientError:
            return False
    
    def get_file_metadata(self, s3_key: str) -> Dict[str, Any]:
        """
        Get metadata for a file in S3.
        
        Args:
            s3_key: S3 object key
            
        Returns:
            Dictionary with file metadata
        """
        if not self.s3_client:
            raise Exception("S3 client not initialized")
        
        try:
            response = self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            return {
                'size': response['ContentLength'],
                'content_type': response['ContentType'],
                'last_modified': response['LastModified'].isoformat(),
                'metadata': response.get('Metadata', {})
            }
            
        except ClientError as e:
            logger.error(f"Failed to get file metadata: {e}")
            raise Exception(f"Failed to get file metadata: {e}")
    
    def list_user_files(self, user_id: int) -> list:
        """
        List all files for a user in S3.
        
        Args:
            user_id: User ID
            
        Returns:
            List of file keys
        """
        if not self.s3_client:
            raise Exception("S3 client not initialized")
        
        prefix = f"users/{user_id}/compressed_files/"
        
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )
            
            files = []
            for obj in response.get('Contents', []):
                files.append({
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified'].isoformat()
                })
            
            return files
            
        except ClientError as e:
            logger.error(f"Failed to list user files: {e}")
            raise Exception(f"Failed to list files: {e}")
    
    def create_bucket_if_not_exists(self) -> bool:
        """
        Create the S3 bucket if it doesn't exist.
        
        Returns:
            True if bucket exists or was created
        """
        if not self.s3_client:
            raise Exception("S3 client not initialized")
        
        try:
            # Check if bucket exists
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Bucket already exists: {self.bucket_name}")
            return True
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            
            if error_code == '404':
                # Bucket doesn't exist, create it
                try:
                    if self.region == 'us-east-1':
                        self.s3_client.create_bucket(Bucket=self.bucket_name)
                    else:
                        self.s3_client.create_bucket(
                            Bucket=self.bucket_name,
                            CreateBucketConfiguration={'LocationConstraint': self.region}
                        )
                    
                    logger.info(f"Created bucket: {self.bucket_name}")
                    return True
                    
                except ClientError as create_error:
                    logger.error(f"Failed to create bucket: {create_error}")
                    raise
            else:
                logger.error(f"Error checking bucket: {e}")
                raise


# Create singleton instance
s3_service = S3Service()


def upload_to_s3(user_id: int, filename: str, file_data: bytes,
                 content_type: str = 'application/octet-stream') -> Dict[str, Any]:
    """
    Convenience function to upload a file to S3.
    
    Args:
        user_id: User ID
        filename: Original filename
        file_data: File content as bytes
        content_type: MIME type
        
    Returns:
        Upload result dictionary
    """
    return s3_service.upload_file(user_id, filename, file_data, content_type)


def download_from_s3(s3_key: str) -> bytes:
    """
    Convenience function to download a file from S3.
    
    Args:
        s3_key: S3 object key
        
    Returns:
        File content as bytes
    """
    return s3_service.download_file(s3_key)


def get_download_url(s3_key: str, filename: str = None) -> str:
    """
    Convenience function to get a pre-signed download URL.
    
    Args:
        s3_key: S3 object key
        filename: Optional download filename
        
    Returns:
        Pre-signed URL
    """
    return s3_service.generate_presigned_url(s3_key, download_filename=filename)
