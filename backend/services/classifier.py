"""
Cloud File Zipper - File Classifier Service
============================================
Classifies files based on extension and MIME type to determine
the appropriate compression strategy.

Compression Strategies:
- Huffman: Text-based files (txt, csv, json, log, xml, html, css, js)
- GZIP: Binary documents (pdf, doc, docx, xls, xlsx, ppt, pptx)
- None: Already compressed files (jpg, png, mp4, zip, etc.)
"""

import os
import mimetypes
import logging
from typing import Tuple, Optional
from dataclasses import dataclass
from enum import Enum

# Configure logging
logger = logging.getLogger(__name__)


class CompressionMethod(Enum):
    """Enumeration of available compression methods."""
    HUFFMAN = 'huffman'
    GZIP = 'gzip'
    NONE = 'none'


@dataclass
class FileClassification:
    """
    Data class containing file classification results.
    
    Attributes:
        extension: File extension (lowercase, without dot)
        mime_type: MIME type of the file
        compression_method: Recommended compression method
        is_text_based: Whether the file is text-based
        is_already_compressed: Whether the file is already compressed
        category: General file category (text, document, image, video, audio, archive)
    """
    extension: str
    mime_type: str
    compression_method: CompressionMethod
    is_text_based: bool
    is_already_compressed: bool
    category: str


class FileClassifier:
    """
    File classification service for determining compression strategies.
    
    The classifier analyzes files based on:
    1. File extension
    2. MIME type detection
    3. File content analysis (optional)
    
    Each file type is mapped to an appropriate compression method
    to maximize storage savings while maintaining file integrity.
    """
    
    # Text-based file extensions suitable for Huffman compression
    # These files contain human-readable text with repetitive patterns
    TEXT_EXTENSIONS = {
        'txt', 'csv', 'json', 'log', 'xml', 'html', 'htm',
        'css', 'js', 'ts', 'jsx', 'tsx', 'md', 'markdown',
        'yaml', 'yml', 'ini', 'cfg', 'conf', 'py', 'java',
        'c', 'cpp', 'h', 'hpp', 'cs', 'rb', 'php', 'sql',
        'sh', 'bash', 'bat', 'ps1', 'go', 'rs', 'swift'
    }
    
    # Binary document extensions suitable for GZIP compression
    # These files are not optimally compressed and can benefit from compression
    DOCUMENT_EXTENSIONS = {
        'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
        'odt', 'ods', 'odp', 'rtf', 'bmp', 'tiff', 'svg',
        'eps', 'ai', 'psd', 'indd'
    }
    
    # Already compressed file extensions - skip compression
    # Compressing these would increase file size
    COMPRESSED_EXTENSIONS = {
        # Images (lossy compression)
        'jpg', 'jpeg', 'png', 'gif', 'webp', 'heic', 'heif',
        # Video (compressed)
        'mp4', 'avi', 'mov', 'wmv', 'flv', 'mkv', 'webm', 'm4v',
        # Audio (compressed)
        'mp3', 'aac', 'ogg', 'wma', 'flac', 'm4a', 'opus',
        # Archives (already compressed)
        'zip', 'rar', '7z', 'tar', 'gz', 'bz2', 'xz', 'lzma',
        # Other compressed formats
        'jar', 'war', 'apk', 'ipa', 'dmg', 'iso'
    }
    
    # MIME type mappings for additional classification
    TEXT_MIME_PREFIXES = ('text/', 'application/json', 'application/xml',
                         'application/javascript', 'application/x-yaml')
    
    COMPRESSED_MIME_PREFIXES = ('image/', 'video/', 'audio/',
                               'application/zip', 'application/x-rar',
                               'application/x-7z-compressed')
    
    def __init__(self):
        """Initialize the file classifier with MIME type database."""
        # Initialize MIME types database
        mimetypes.init()
        logger.info("FileClassifier initialized")
    
    def classify(self, filename: str, content: Optional[bytes] = None) -> FileClassification:
        """
        Classify a file and determine the appropriate compression method.
        
        Args:
            filename: Name of the file to classify
            content: Optional file content for deeper analysis
            
        Returns:
            FileClassification object with classification results
        """
        # Extract extension and get MIME type
        extension = self._get_extension(filename)
        mime_type = self._get_mime_type(filename)
        
        logger.debug(f"Classifying file: {filename} (ext: {extension}, mime: {mime_type})")
        
        # Determine compression method and file characteristics
        compression_method, is_text, is_compressed, category = self._analyze_file(
            extension, mime_type, content
        )
        
        classification = FileClassification(
            extension=extension,
            mime_type=mime_type,
            compression_method=compression_method,
            is_text_based=is_text,
            is_already_compressed=is_compressed,
            category=category
        )
        
        logger.info(f"File '{filename}' classified as {category} "
                   f"with compression method: {compression_method.value}")
        
        return classification
    
    def _get_extension(self, filename: str) -> str:
        """
        Extract file extension from filename.
        
        Args:
            filename: Name of the file
            
        Returns:
            Lowercase file extension without dot
        """
        _, ext = os.path.splitext(filename)
        return ext.lower().lstrip('.') if ext else ''
    
    def _get_mime_type(self, filename: str) -> str:
        """
        Detect MIME type from filename.
        
        Args:
            filename: Name of the file
            
        Returns:
            MIME type string or 'application/octet-stream' if unknown
        """
        mime_type, _ = mimetypes.guess_type(filename)
        return mime_type or 'application/octet-stream'
    
    def _analyze_file(self, extension: str, mime_type: str,
                      content: Optional[bytes]) -> Tuple[CompressionMethod, bool, bool, str]:
        """
        Analyze file characteristics and determine compression strategy.
        
        Args:
            extension: File extension
            mime_type: MIME type
            content: Optional file content
            
        Returns:
            Tuple of (compression_method, is_text_based, is_already_compressed, category)
        """
        # Check if file is text-based (Huffman compression)
        if extension in self.TEXT_EXTENSIONS or mime_type.startswith(self.TEXT_MIME_PREFIXES):
            return CompressionMethod.HUFFMAN, True, False, 'text'
        
        # Check if file is already compressed (skip compression)
        if extension in self.COMPRESSED_EXTENSIONS or mime_type.startswith(self.COMPRESSED_MIME_PREFIXES):
            category = self._get_compressed_category(extension, mime_type)
            return CompressionMethod.NONE, False, True, category
        
        # Check if file is a document (GZIP compression)
        if extension in self.DOCUMENT_EXTENSIONS:
            return CompressionMethod.GZIP, False, False, 'document'
        
        # If content is provided, check if it's text
        if content:
            is_text = self._is_text_content(content)
            if is_text:
                return CompressionMethod.HUFFMAN, True, False, 'text'
        
        # Default: use GZIP for unknown binary files
        return CompressionMethod.GZIP, False, False, 'binary'
    
    def _get_compressed_category(self, extension: str, mime_type: str) -> str:
        """
        Determine category of already-compressed files.
        
        Args:
            extension: File extension
            mime_type: MIME type
            
        Returns:
            Category string (image, video, audio, archive)
        """
        if mime_type.startswith('image/') or extension in {'jpg', 'jpeg', 'png', 'gif', 'webp'}:
            return 'image'
        if mime_type.startswith('video/') or extension in {'mp4', 'avi', 'mov', 'mkv'}:
            return 'video'
        if mime_type.startswith('audio/') or extension in {'mp3', 'aac', 'ogg', 'flac'}:
            return 'audio'
        return 'archive'
    
    def _is_text_content(self, content: bytes, sample_size: int = 8192) -> bool:
        """
        Check if content appears to be text by analyzing bytes.
        
        Uses heuristics:
        - High ratio of printable ASCII characters
        - Low ratio of null bytes
        - Presence of common text patterns
        
        Args:
            content: File content bytes
            sample_size: Number of bytes to analyze
            
        Returns:
            True if content appears to be text
        """
        sample = content[:sample_size]
        
        if not sample:
            return False
        
        # Check for null bytes (binary indicator)
        null_ratio = sample.count(b'\x00') / len(sample)
        if null_ratio > 0.1:  # More than 10% null bytes
            return False
        
        # Check for printable ASCII characters
        printable_count = sum(1 for b in sample if 32 <= b <= 126 or b in (9, 10, 13))
        printable_ratio = printable_count / len(sample)
        
        return printable_ratio > 0.7  # More than 70% printable
    
    def get_compression_recommendation(self, filename: str) -> str:
        """
        Get a human-readable compression recommendation.
        
        Args:
            filename: Name of the file
            
        Returns:
            String describing the recommended compression approach
        """
        classification = self.classify(filename)
        
        recommendations = {
            CompressionMethod.HUFFMAN: (
                f"Recommended: Huffman compression for '{filename}'. "
                f"This {classification.category} file contains text patterns "
                f"that compress well with Huffman coding."
            ),
            CompressionMethod.GZIP: (
                f"Recommended: GZIP compression for '{filename}'. "
                f"This {classification.category} file will benefit from "
                f"general-purpose compression."
            ),
            CompressionMethod.NONE: (
                f"No compression recommended for '{filename}'. "
                f"This {classification.category} file is already compressed."
            )
        }
        
        return recommendations.get(classification.compression_method, "Unknown file type")
    
    def get_supported_extensions(self) -> dict:
        """
        Get all supported file extensions grouped by compression method.
        
        Returns:
            Dictionary with compression methods as keys and extension sets as values
        """
        return {
            'huffman': sorted(self.TEXT_EXTENSIONS),
            'gzip': sorted(self.DOCUMENT_EXTENSIONS),
            'none': sorted(self.COMPRESSED_EXTENSIONS)
        }


# Create a singleton instance for convenience
classifier = FileClassifier()


def classify_file(filename: str, content: Optional[bytes] = None) -> FileClassification:
    """
    Convenience function to classify a file.
    
    Args:
        filename: Name of the file to classify
        content: Optional file content
        
    Returns:
        FileClassification object
    """
    return classifier.classify(filename, content)


def get_compression_method(filename: str) -> CompressionMethod:
    """
    Get the recommended compression method for a file.
    
    Args:
        filename: Name of the file
        
    Returns:
        CompressionMethod enum value
    """
    return classifier.classify(filename).compression_method
