"""
Cloud File Zipper - Services Package
====================================
Service layer for compression, classification, and cloud storage.
"""

from .huffman import HuffmanCompressor, compress_with_huffman, decompress_huffman
from .classifier import FileClassifier, FileClassification, CompressionMethod, classify_file
from .compressor import CompressionService, compress_file, decompress_file
from .s3_service import S3Service, upload_to_s3, download_from_s3, get_download_url

__all__ = [
    # Huffman
    'HuffmanCompressor',
    'compress_with_huffman',
    'decompress_huffman',
    
    # Classifier
    'FileClassifier',
    'FileClassification',
    'CompressionMethod',
    'classify_file',
    
    # Compressor
    'CompressionService',
    'compress_file',
    'decompress_file',
    
    # S3
    'S3Service',
    'upload_to_s3',
    'download_from_s3',
    'get_download_url'
]
