"""
Cloud File Zipper - Huffman Compression Engine
==============================================
Implementation of Huffman Coding algorithm for lossless data compression.
Uses a greedy algorithm with binary tree and priority queue (min-heap).

Algorithm Overview:
1. Build frequency table from input data
2. Create leaf nodes for each character
3. Build Huffman tree using priority queue (min-heap)
4. Generate binary codes by traversing the tree
5. Encode the data using generated codes
6. Store the tree structure for decompression

Time Complexity: O(n log n) where n is the number of unique characters
Space Complexity: O(n) for storing the tree and codes
"""

import heapq
import pickle
import struct
import logging
from collections import Counter
from typing import Dict, Tuple, Optional, BinaryIO
from bitarray import bitarray

# Configure logging
logger = logging.getLogger(__name__)


class HuffmanNode:
    """
    Node class for Huffman Binary Tree.
    
    Attributes:
        char: Character stored in node (None for internal nodes)
        freq: Frequency of the character or sum of children frequencies
        left: Left child node
        right: Right child node
    """
    
    def __init__(self, char: Optional[str], freq: int):
        """
        Initialize a Huffman tree node.
        
        Args:
            char: Character for leaf nodes, None for internal nodes
            freq: Frequency count for the character
        """
        self.char = char
        self.freq = freq
        self.left = None
        self.right = None
    
    def __lt__(self, other):
        """
        Less-than comparison for heap ordering.
        Nodes are compared by frequency for min-heap property.
        """
        return self.freq < other.freq
    
    def __eq__(self, other):
        """Equality comparison based on frequency."""
        if other is None:
            return False
        if not isinstance(other, HuffmanNode):
            return False
        return self.freq == other.freq
    
    def is_leaf(self) -> bool:
        """Check if node is a leaf (has a character)."""
        return self.left is None and self.right is None


class HuffmanCompressor:
    """
    Huffman Compression Engine implementing the complete compression/decompression pipeline.
    
    The Huffman coding algorithm works as follows:
    1. Count frequency of each character in the input
    2. Create a leaf node for each character with its frequency
    3. Build a min-heap (priority queue) from all leaf nodes
    4. While there is more than one node in the heap:
       - Extract the two nodes with minimum frequency
       - Create a new internal node with these two nodes as children
       - The new node's frequency is the sum of the children's frequencies
       - Insert the new node back into the heap
    5. The remaining node is the root of the Huffman tree
    6. Generate codes by traversing the tree (left = 0, right = 1)
    7. Encode the data using the generated codes
    
    Attributes:
        root: Root node of the Huffman tree
        codes: Dictionary mapping characters to their binary codes
        reverse_codes: Dictionary mapping binary codes to characters
    """
    
    # Magic bytes to identify compressed files
    MAGIC_BYTES = b'HUFF'
    VERSION = 1
    
    def __init__(self):
        """Initialize the Huffman compressor."""
        self.root: Optional[HuffmanNode] = None
        self.codes: Dict[str, str] = {}
        self.reverse_codes: Dict[str, str] = {}
    
    def build_frequency_table(self, data: str) -> Dict[str, int]:
        """
        Build a frequency table from the input data.
        
        This is the first step in Huffman coding - counting how often
        each character appears in the input.
        
        Args:
            data: Input string to analyze
            
        Returns:
            Dictionary mapping each character to its frequency count
            
        Example:
            >>> compressor.build_frequency_table("hello")
            {'h': 1, 'e': 1, 'l': 2, 'o': 1}
        """
        frequency_table = Counter(data)
        logger.debug(f"Built frequency table with {len(frequency_table)} unique characters")
        return dict(frequency_table)
    
    def build_huffman_tree(self, frequency_table: Dict[str, int]) -> Optional[HuffmanNode]:
        """
        Build the Huffman tree using a priority queue (min-heap).
        
        The algorithm uses a greedy approach:
        - Always combine the two nodes with the lowest frequencies
        - This ensures that less frequent characters have longer codes
        - And more frequent characters have shorter codes
        
        Args:
            frequency_table: Dictionary mapping characters to frequencies
            
        Returns:
            Root node of the constructed Huffman tree
            
        Time Complexity: O(n log n) where n is the number of unique characters
        """
        if not frequency_table:
            logger.warning("Empty frequency table provided")
            return None
        
        # Step 1: Create a leaf node for each character and add to min-heap
        # Using Python's heapq which implements a min-heap
        priority_queue = []
        for char, freq in frequency_table.items():
            node = HuffmanNode(char, freq)
            heapq.heappush(priority_queue, node)
        
        logger.debug(f"Initialized priority queue with {len(priority_queue)} nodes")
        
        # Handle edge case: single character
        if len(priority_queue) == 1:
            node = heapq.heappop(priority_queue)
            root = HuffmanNode(None, node.freq)
            root.left = node
            return root
        
        # Step 2: Build the tree by combining nodes with minimum frequencies
        while len(priority_queue) > 1:
            # Extract two nodes with minimum frequency (greedy choice)
            left_node = heapq.heappop(priority_queue)
            right_node = heapq.heappop(priority_queue)
            
            # Create internal node with combined frequency
            internal_node = HuffmanNode(None, left_node.freq + right_node.freq)
            internal_node.left = left_node
            internal_node.right = right_node
            
            # Insert the new node back into the heap
            heapq.heappush(priority_queue, internal_node)
        
        # The last remaining node is the root
        self.root = priority_queue[0]
        logger.info("Successfully built Huffman tree")
        return self.root
    
    def generate_codes(self, node: Optional[HuffmanNode] = None, 
                       current_code: str = "") -> Dict[str, str]:
        """
        Generate binary codes for each character by traversing the Huffman tree.
        
        Traversal rules:
        - Going left adds '0' to the code
        - Going right adds '1' to the code
        - When a leaf is reached, the accumulated code is stored
        
        This recursive approach ensures that:
        - No code is a prefix of another code (prefix-free property)
        - More frequent characters get shorter codes
        
        Args:
            node: Current node in traversal (starts with root)
            current_code: Accumulated binary code string
            
        Returns:
            Dictionary mapping characters to their binary codes
            
        Example:
            >>> codes = compressor.generate_codes()
            >>> codes
            {'h': '00', 'e': '01', 'l': '1', 'o': '10'}
        """
        if node is None:
            node = self.root
        
        if node is None:
            return {}
        
        # If leaf node, store the code for this character
        if node.is_leaf():
            # Handle edge case of single character
            code = current_code if current_code else '0'
            self.codes[node.char] = code
            self.reverse_codes[code] = node.char
            return self.codes
        
        # Traverse left subtree (add '0')
        if node.left:
            self.generate_codes(node.left, current_code + '0')
        
        # Traverse right subtree (add '1')
        if node.right:
            self.generate_codes(node.right, current_code + '1')
        
        return self.codes
    
    def encode_text(self, data: str) -> Tuple[bitarray, int]:
        """
        Encode the input text using generated Huffman codes.
        
        Each character is replaced with its corresponding binary code.
        The result is packed into a bitarray for efficient storage.
        
        Args:
            data: Input string to encode
            
        Returns:
            Tuple of (encoded bitarray, padding bits count)
            
        Example:
            >>> encoded, padding = compressor.encode_text("hello")
        """
        if not self.codes:
            raise ValueError("Codes not generated. Call generate_codes() first.")
        
        # Build the encoded bit string
        encoded_bits = bitarray()
        for char in data:
            if char not in self.codes:
                raise ValueError(f"Character '{char}' not found in codes")
            code = self.codes[char]
            encoded_bits.extend(code)
        
        # Calculate padding needed to make length multiple of 8
        padding = (8 - len(encoded_bits) % 8) % 8
        encoded_bits.extend('0' * padding)
        
        logger.debug(f"Encoded {len(data)} characters into {len(encoded_bits)} bits (padding: {padding})")
        return encoded_bits, padding
    
    def compress_file(self, input_path: str, output_path: str) -> Tuple[int, int, float]:
        """
        Compress a file using Huffman coding.
        
        File format:
        - 4 bytes: Magic bytes ('HUFF')
        - 1 byte: Version
        - 1 byte: Padding bits count
        - 4 bytes: Original uncompressed length
        - 4 bytes: Frequency table size
        - Variable: Pickled frequency table
        - Variable: Compressed data
        
        Args:
            input_path: Path to input file
            output_path: Path for compressed output file
            
        Returns:
            Tuple of (original_size, compressed_size, compression_ratio)
        """
        logger.info(f"Starting compression of {input_path}")
        
        # Read input file
        with open(input_path, 'r', encoding='utf-8', errors='replace') as f:
            data = f.read()
        
        if not data:
            raise ValueError("Input file is empty")
        
        original_size = len(data.encode('utf-8'))
        logger.debug(f"Read {original_size} bytes from input file")
        
        # Build Huffman tree and generate codes
        frequency_table = self.build_frequency_table(data)
        self.build_huffman_tree(frequency_table)
        self.generate_codes()
        
        # Log the generated codes (for debugging)
        logger.debug(f"Generated {len(self.codes)} codes")
        
        # Encode the data
        encoded_bits, padding = self.encode_text(data)
        
        # Serialize frequency table for storage
        freq_table_bytes = pickle.dumps(frequency_table)
        
        # Write compressed file
        with open(output_path, 'wb') as f:
            # Write header
            f.write(self.MAGIC_BYTES)  # 4 bytes: Magic bytes
            f.write(struct.pack('B', self.VERSION))  # 1 byte: Version
            f.write(struct.pack('B', padding))  # 1 byte: Padding
            f.write(struct.pack('>I', len(data)))  # 4 bytes: Original length
            f.write(struct.pack('>I', len(freq_table_bytes)))  # 4 bytes: Table size
            f.write(freq_table_bytes)  # Variable: Frequency table
            encoded_bits.tofile(f)  # Variable: Compressed data
        
        # Calculate compressed size
        import os
        compressed_size = os.path.getsize(output_path)
        compression_ratio = (compressed_size / original_size) * 100 if original_size > 0 else 100
        
        logger.info(f"Compression complete: {original_size} -> {compressed_size} bytes "
                   f"({compression_ratio:.2f}% of original)")
        
        return original_size, compressed_size, compression_ratio
    
    def compress_bytes(self, data: bytes) -> Tuple[bytes, int, int]:
        """
        Compress bytes data in memory.
        
        Args:
            data: Input bytes to compress
            
        Returns:
            Tuple of (compressed_bytes, original_size, compressed_size)
        """
        # Decode bytes to string for Huffman encoding
        try:
            text_data = data.decode('utf-8')
        except UnicodeDecodeError:
            text_data = data.decode('latin-1')
        
        original_size = len(data)
        
        if not text_data:
            return data, original_size, original_size
        
        # Build Huffman tree and generate codes
        frequency_table = self.build_frequency_table(text_data)
        self.build_huffman_tree(frequency_table)
        self.generate_codes()
        
        # Encode the data
        encoded_bits, padding = self.encode_text(text_data)
        
        # Serialize frequency table
        freq_table_bytes = pickle.dumps(frequency_table)
        
        # Build compressed output
        import io
        output = io.BytesIO()
        output.write(self.MAGIC_BYTES)
        output.write(struct.pack('B', self.VERSION))
        output.write(struct.pack('B', padding))
        output.write(struct.pack('>I', len(text_data)))
        output.write(struct.pack('>I', len(freq_table_bytes)))
        output.write(freq_table_bytes)
        encoded_bits.tofile(output)
        
        compressed_data = output.getvalue()
        compressed_size = len(compressed_data)
        
        return compressed_data, original_size, compressed_size
    
    def decompress_file(self, input_path: str, output_path: str) -> int:
        """
        Decompress a Huffman-compressed file.
        
        Args:
            input_path: Path to compressed file
            output_path: Path for decompressed output
            
        Returns:
            Size of decompressed data in bytes
        """
        logger.info(f"Starting decompression of {input_path}")
        
        with open(input_path, 'rb') as f:
            # Read and verify header
            magic = f.read(4)
            if magic != self.MAGIC_BYTES:
                raise ValueError("Invalid compressed file format")
            
            version = struct.unpack('B', f.read(1))[0]
            if version != self.VERSION:
                raise ValueError(f"Unsupported version: {version}")
            
            padding = struct.unpack('B', f.read(1))[0]
            original_length = struct.unpack('>I', f.read(4))[0]
            freq_table_size = struct.unpack('>I', f.read(4))[0]
            
            # Read frequency table
            freq_table_bytes = f.read(freq_table_size)
            frequency_table = pickle.loads(freq_table_bytes)
            
            # Read compressed data
            encoded_bits = bitarray()
            encoded_bits.fromfile(f)
        
        # Rebuild Huffman tree
        self.build_huffman_tree(frequency_table)
        
        # Remove padding bits
        if padding > 0:
            encoded_bits = encoded_bits[:-padding]
        
        # Decode the data
        decoded_text = self._decode_bits(encoded_bits, original_length)
        
        # Write decompressed file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(decoded_text)
        
        logger.info(f"Decompression complete: {len(decoded_text)} characters")
        return len(decoded_text.encode('utf-8'))
    
    def decompress_bytes(self, compressed_data: bytes) -> bytes:
        """
        Decompress bytes data in memory.
        
        Args:
            compressed_data: Compressed bytes to decompress
            
        Returns:
            Original decompressed bytes
        """
        import io
        f = io.BytesIO(compressed_data)
        
        # Read and verify header
        magic = f.read(4)
        if magic != self.MAGIC_BYTES:
            raise ValueError("Invalid compressed data format")
        
        version = struct.unpack('B', f.read(1))[0]
        if version != self.VERSION:
            raise ValueError(f"Unsupported version: {version}")
        
        padding = struct.unpack('B', f.read(1))[0]
        original_length = struct.unpack('>I', f.read(4))[0]
        freq_table_size = struct.unpack('>I', f.read(4))[0]
        
        # Read frequency table
        freq_table_bytes = f.read(freq_table_size)
        frequency_table = pickle.loads(freq_table_bytes)
        
        # Read compressed data
        remaining_data = f.read()
        encoded_bits = bitarray()
        encoded_bits.frombytes(remaining_data)
        
        # Rebuild Huffman tree
        self.build_huffman_tree(frequency_table)
        
        # Remove padding bits
        if padding > 0:
            encoded_bits = encoded_bits[:-padding]
        
        # Decode the data
        decoded_text = self._decode_bits(encoded_bits, original_length)
        
        return decoded_text.encode('utf-8')
    
    def _decode_bits(self, encoded_bits: bitarray, original_length: int) -> str:
        """
        Decode a bitarray using the Huffman tree.
        
        Args:
            encoded_bits: Bitarray of encoded data
            original_length: Expected length of decoded text
            
        Returns:
            Decoded string
        """
        decoded_chars = []
        current_node = self.root
        
        for bit in encoded_bits:
            if current_node is None:
                break
            
            # Traverse tree based on bit value
            if bit == 0:
                current_node = current_node.left
            else:
                current_node = current_node.right
            
            # If leaf node reached, output character and restart
            if current_node and current_node.is_leaf():
                decoded_chars.append(current_node.char)
                current_node = self.root
                
                # Stop if we've decoded enough characters
                if len(decoded_chars) >= original_length:
                    break
        
        return ''.join(decoded_chars)
    
    def get_compression_stats(self) -> Dict:
        """
        Get statistics about the current compression.
        
        Returns:
            Dictionary containing compression statistics
        """
        if not self.codes:
            return {}
        
        avg_code_length = sum(len(code) for code in self.codes.values()) / len(self.codes)
        
        return {
            'unique_characters': len(self.codes),
            'average_code_length': round(avg_code_length, 2),
            'codes': self.codes.copy()
        }


def compress_with_huffman(input_data: bytes) -> Tuple[bytes, Dict]:
    """
    Convenience function to compress data using Huffman coding.
    
    Args:
        input_data: Bytes to compress
        
    Returns:
        Tuple of (compressed_bytes, stats_dict)
    """
    compressor = HuffmanCompressor()
    compressed_data, original_size, compressed_size = compressor.compress_bytes(input_data)
    
    stats = {
        'original_size': original_size,
        'compressed_size': compressed_size,
        'compression_ratio': (compressed_size / original_size * 100) if original_size > 0 else 100,
        'savings_percentage': ((original_size - compressed_size) / original_size * 100) if original_size > 0 else 0,
        'method': 'huffman'
    }
    
    return compressed_data, stats


def decompress_huffman(compressed_data: bytes) -> bytes:
    """
    Convenience function to decompress Huffman-encoded data.
    
    Args:
        compressed_data: Huffman-compressed bytes
        
    Returns:
        Original decompressed bytes
    """
    compressor = HuffmanCompressor()
    return compressor.decompress_bytes(compressed_data)
