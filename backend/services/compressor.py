"""
Cloud File Zipper - Compression Service
=======================================
Main compression service that coordinates file classification
and applies appropriate compression algorithms.
"""

import os
import gzip
import tempfile
import logging
from typing import Tuple, Optional, Dict, Any
from datetime import datetime

from .classifier import FileClassifier, CompressionMethod, classify_file
from .huffman import HuffmanCompressor, compress_with_huffman

# Configure logging
logger = logging.getLogger(__name__)


class CompressionService:
    """
    Main compression service coordinating all compression operations.
    
    This service:
    1. Classifies incoming files
    2. Applies appropriate compression algorithm
    3. Returns compressed data with statistics
    
    Supported compression methods:
    - Huffman: For text-based files
    - GZIP: For binary documents
    - None: For already-compressed files (pass-through)
    """
    
    def __init__(self, temp_dir: Optional[str] = None):
        """
        Initialize the compression service.
        
        Args:
            temp_dir: Optional temporary directory for compression operations
        """
        self.classifier = FileClassifier()
        self.temp_dir = temp_dir or tempfile.gettempdir()
        
        # Ensure temp directory exists
        os.makedirs(self.temp_dir, exist_ok=True)
        
        logger.info(f"CompressionService initialized with temp_dir: {self.temp_dir}")
    
    def compress(self, filename: str, data: bytes) -> Tuple[bytes, Dict[str, Any]]:
        """
        Compress file data using the appropriate algorithm.
        
        Args:
            filename: Original filename (used for classification)
            data: File content as bytes
            
        Returns:
            Tuple of (compressed_bytes, statistics_dict)
            
        Statistics dict contains:
            - original_size: Original file size in bytes
            - compressed_size: Compressed file size in bytes
            - compression_ratio: Compressed/Original * 100
            - savings_percentage: (Original - Compressed) / Original * 100
            - method: Compression method used
            - processing_time_ms: Time taken to compress
        """
        start_time = datetime.now()
        
        # Classify file to determine compression method
        classification = self.classifier.classify(filename, data)
        
        logger.info(f"Processing file '{filename}' with method: {classification.compression_method.value}")
        
        # Apply appropriate compression
        if classification.compression_method == CompressionMethod.HUFFMAN:
            compressed_data, stats = self._compress_huffman(data)
        elif classification.compression_method == CompressionMethod.GZIP:
            compressed_data, stats = self._compress_gzip(data)
        else:
            # No compression needed
            compressed_data, stats = self._no_compression(data)
        
        # Calculate processing time
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds() * 1000
        
        # Add additional metadata to stats
        stats.update({
            'file_type': classification.extension,
            'mime_type': classification.mime_type,
            'category': classification.category,
            'processing_time_ms': round(processing_time, 2)
        })
        
        logger.info(f"Compression complete: {stats['original_size']} -> {stats['compressed_size']} bytes "
                   f"({stats['savings_percentage']:.2f}% saved) in {processing_time:.2f}ms")
        
        return compressed_data, stats
    
    def _compress_huffman(self, data: bytes) -> Tuple[bytes, Dict[str, Any]]:
        """
        Apply Huffman compression to data.
        
        Args:
            data: Input bytes to compress
            
        Returns:
            Tuple of (compressed_bytes, stats_dict)
        """
        try:
            compressor = HuffmanCompressor()
            compressed_data, original_size, compressed_size = compressor.compress_bytes(data)
            
            # If compression didn't help, return original
            if compressed_size >= original_size:
                logger.warning("Huffman compression increased size, returning original")
                return data, self._create_stats(original_size, original_size, 'huffman_skipped')
            
            return compressed_data, self._create_stats(original_size, compressed_size, 'huffman')
            
        except Exception as e:
            logger.error(f"Huffman compression failed: {e}")
            # Fall back to GZIP
            return self._compress_gzip(data)
    
    def _compress_gzip(self, data: bytes) -> Tuple[bytes, Dict[str, Any]]:
        """
        Apply GZIP compression to data.
        
        Args:
            data: Input bytes to compress
            
        Returns:
            Tuple of (compressed_bytes, stats_dict)
        """
        original_size = len(data)
        
        try:
            compressed_data = gzip.compress(data, compresslevel=9)
            compressed_size = len(compressed_data)
            
            # If compression didn't help, return original
            if compressed_size >= original_size:
                logger.warning("GZIP compression increased size, returning original")
                return data, self._create_stats(original_size, original_size, 'gzip_skipped')
            
            return compressed_data, self._create_stats(original_size, compressed_size, 'gzip')
            
        except Exception as e:
            logger.error(f"GZIP compression failed: {e}")
            return data, self._create_stats(original_size, original_size, 'none')
    
    def _no_compression(self, data: bytes) -> Tuple[bytes, Dict[str, Any]]:
        """
        Pass through data without compression.
        
        Args:
            data: Input bytes
            
        Returns:
            Tuple of (original_bytes, stats_dict)
        """
        size = len(data)
        return data, self._create_stats(size, size, 'none')
    
    def _create_stats(self, original_size: int, compressed_size: int, 
                      method: str) -> Dict[str, Any]:
        """
        Create statistics dictionary for compression operation.
        
        Args:
            original_size: Original size in bytes
            compressed_size: Compressed size in bytes
            method: Compression method used
            
        Returns:
            Statistics dictionary
        """
        if original_size > 0:
            compression_ratio = (compressed_size / original_size) * 100
            savings_percentage = ((original_size - compressed_size) / original_size) * 100
        else:
            compression_ratio = 100.0
            savings_percentage = 0.0
        
        return {
            'original_size': original_size,
            'compressed_size': compressed_size,
            'compression_ratio': round(compression_ratio, 2),
            'savings_percentage': round(savings_percentage, 2),
            'storage_saved': original_size - compressed_size,
            'method': method
        }
    
    def decompress(self, data: bytes, method: str) -> bytes:
        """
        Decompress data using the specified method.
        
        Args:
            data: Compressed bytes
            method: Compression method used ('huffman', 'gzip', 'none')
            
        Returns:
            Decompressed bytes
        """
        if method == 'none' or method == 'huffman_skipped' or method == 'gzip_skipped':
            return data
        
        if method == 'huffman':
            return self._decompress_huffman(data)
        elif method == 'gzip':
            return self._decompress_gzip(data)
        else:
            logger.warning(f"Unknown compression method: {method}")
            return data
    
    def _decompress_huffman(self, data: bytes) -> bytes:
        """
        Decompress Huffman-compressed data.
        
        Args:
            data: Huffman-compressed bytes
            
        Returns:
            Decompressed bytes
        """
        try:
            compressor = HuffmanCompressor()
            return compressor.decompress_bytes(data)
        except Exception as e:
            logger.error(f"Huffman decompression failed: {e}")
            raise
    
    def _decompress_gzip(self, data: bytes) -> bytes:
        """
        Decompress GZIP-compressed data.
        
        Args:
            data: GZIP-compressed bytes
            
        Returns:
            Decompressed bytes
        """
        try:
            return gzip.decompress(data)
        except Exception as e:
            logger.error(f"GZIP decompression failed: {e}")
            raise
    
    def get_compression_recommendation(self, filename: str) -> Dict[str, Any]:
        """
        Get compression recommendation for a file without compressing.
        
        Args:
            filename: Filename to analyze
            
        Returns:
            Dictionary with recommendation details
        """
        classification = self.classifier.classify(filename)
        
        return {
            'filename': filename,
            'file_type': classification.extension,
            'mime_type': classification.mime_type,
            'category': classification.category,
            'recommended_method': classification.compression_method.value,
            'is_text_based': classification.is_text_based,
            'is_already_compressed': classification.is_already_compressed,
            'recommendation': self.classifier.get_compression_recommendation(filename)
        }


# Create a singleton instance
compression_service = CompressionService()


def compress_file(filename: str, data: bytes) -> Tuple[bytes, Dict[str, Any]]:
    """
    Convenience function to compress a file.
    
    Args:
        filename: Original filename
        data: File content as bytes
        
    Returns:
        Tuple of (compressed_bytes, stats_dict)
    """
    return compression_service.compress(filename, data)


def decompress_file(data: bytes, method: str) -> bytes:
    """
    Convenience function to decompress a file.
    
    Args:
        data: Compressed bytes
        method: Compression method used
        
    Returns:
        Decompressed bytes
    """
    return compression_service.decompress(data, method)
