# utils.py

import struct
import zlib

# --- Constants based on SPEC.md ---

# Little-Endian (LE) for all packing/unpacking
ENDIANNESS = '<' 

# Magic number is 0x53434601 (ASCII 'SCF\x01')
MAGIC_NUMBER = 0x53434601
# Format string for Fixed Header (Magic Number (4 bytes) + Total Rows (8 bytes))
FIXED_HEADER_FORMAT = ENDIANNESS + 'L Q'

# Format string for the number of columns (4 bytes)
NUM_COLUMNS_FORMAT = ENDIANNESS + 'L'

# Format string for Column Metadata Structure (excluding variable-length name)
# Name Length (4 bytes) + Type ID (1 byte) + Uncompressed Size (8 bytes) + 
# Compressed Size (8 bytes) + Data Offset (8 bytes) + String Offset Offset (8 bytes)
COLUMN_METADATA_FORMAT = ENDIANNESS + 'L B Q Q Q Q' 
COLUMN_METADATA_SIZE = struct.calcsize(COLUMN_METADATA_FORMAT)

# --- Data Type Mappings based on SPEC.md ---

# Type IDs
TYPE_INT32 = 1
TYPE_FLOAT64 = 2
TYPE_UTF8_STRING = 3

# Mapping of type IDs to Python 'struct' formats
TYPE_ID_TO_STRUCT_FORMAT = {
    TYPE_INT32: ENDIANNESS + 'i', # 4-byte signed integer
    TYPE_FLOAT64: ENDIANNESS + 'd', # 8-byte double-precision float
}

TYPE_NAME_TO_ID = {
    'int32': TYPE_INT32,
    'float64': TYPE_FLOAT64,
    'string': TYPE_UTF8_STRING,
}

# String Offset Block uses 64-bit unsigned integers
STRING_OFFSET_FORMAT = ENDIANNESS + 'Q'

# --- Helper Functions ---

def pack_fixed_header(total_rows):
    """Packs the Magic Number and Total Rows."""
    return struct.pack(FIXED_HEADER_FORMAT, MAGIC_NUMBER, total_rows)

def unpack_fixed_header(data):
    """Unpacks the Magic Number and Total Rows."""
    magic, total_rows = struct.unpack(FIXED_HEADER_FORMAT, data)
    if magic != MAGIC_NUMBER:
        raise ValueError(f"Invalid Magic Number. Expected {hex(MAGIC_NUMBER)}, Got {hex(magic)}")
    return total_rows

def compress_data(data: bytes) -> bytes:
    """Compresses data using zlib."""
    # Using zlib.compress() with default settings
    return zlib.compress(data)

def decompress_data(data: bytes) -> bytes:
    """Decompresses data using zlib."""
    return zlib.decompress(data)