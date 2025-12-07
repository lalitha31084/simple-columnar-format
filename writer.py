# writer.py
import csv
import struct
import zlib
from utils import (
    FIXED_HEADER_FORMAT,
    NUM_COLUMNS_FORMAT,
    COLUMN_METADATA_FORMAT,
    TYPE_NAME_TO_ID,
    TYPE_ID_TO_STRUCT_FORMAT,
    TYPE_UTF8_STRING,
    STRING_OFFSET_FORMAT,
    MAGIC_NUMBER,
    pack_fixed_header,
    compress_data
)

def clean_csv_lines(file_path):
    cleaned_lines = []
    with open(file_path, "rb") as f:
        for line in f:
            line = line.replace(b"\x00", b"").replace(b"\xef\xbb\xbf", b"")
            cleaned_lines.append(line.decode("utf-8", errors="replace"))
    return cleaned_lines

def parse_schema(schema_str):
    parts = []
    for item in schema_str.split(","):
        name, t = item.split(":")
        parts.append((name.strip(), TYPE_NAME_TO_ID[t.strip()]))
    return parts

def parse_number(val, type_id):
    if val is None or val == "":
        return 0
    if type_id == TYPE_NAME_TO_ID.get('int32', 1) or type_id == 1:
        return int(val)
    if type_id == TYPE_NAME_TO_ID.get('float64', 2) or type_id == 2:
        return float(val)
    return val

def write_custom_format(csv_path: str, output_path: str, schema_str: str):
    """
    csv_path: input CSV
    output_path: output binary SCF file
    schema_str: "id:int32,score:float64,name:string"
    """
    print(f"Reading CSV...")
    lines = clean_csv_lines(csv_path)
    reader = csv.DictReader(lines)
    rows = list(reader)
    total_rows = len(rows)
    print(f"Total rows = {total_rows}")

    schema = parse_schema(schema_str)

    # First pass: build compressed data blocks and metadata placeholders
    # For strings we'll create two compressed blocks: data_block, offsets_block
    # We'll append metadata entries in the same order as the blocks will be written.
    compressed_blocks = []  # list of bytes objects in write order
    metadata_entries = []   # list of dicts describing each metadata entry (one per block)
    # Each metadata entry: {'name': str, 'type_id': int, 'uncompressed_size': int, 'compressed_size': int}

    for col_name, type_id in schema:
        if type_id == TYPE_UTF8_STRING:
            # Build string data concatenated and offsets (cumulative end offsets)
            string_chunks = []
            offsets = []
            offset_acc = 0
            for r in rows:
                s = (r.get(col_name, "") or "")
                s_bytes = s.encode("utf-8")
                string_chunks.append(s_bytes)
                offset_acc += len(s_bytes)
                offsets.append(offset_acc)
            raw_data = b"".join(string_chunks)
            raw_offsets = b"".join(struct.pack(STRING_OFFSET_FORMAT, o) for o in offsets)

            comp_data = compress_data(raw_data)
            comp_offsets = compress_data(raw_offsets)

            # Data block metadata (string data)
            metadata_entries.append({
                'name': col_name,
                'type_id': type_id,
                'uncompressed_size': len(raw_data),
                'compressed_size': len(comp_data)
            })
            compressed_blocks.append(comp_data)

            # Offsets block metadata
            metadata_entries.append({
                'name': col_name + "_offsets",
                'type_id': 0,  # metadata-block type
                'uncompressed_size': len(raw_offsets),
                'compressed_size': len(comp_offsets)
            })
            compressed_blocks.append(comp_offsets)

        else:
            # Numeric types: pack all values in native format (struct)
            fmt = TYPE_ID_TO_STRUCT_FORMAT[type_id]
            packed = b''.join(struct.pack(fmt, parse_number(r.get(col_name, ""), type_id)) for r in rows)
            comp = compress_data(packed)
            metadata_entries.append({
                'name': col_name,
                'type_id': type_id,
                'uncompressed_size': len(packed),
                'compressed_size': len(comp)
            })
            compressed_blocks.append(comp)

    # Now compute header size and offsets
    fixed_header_size = struct.calcsize(FIXED_HEADER_FORMAT)
    num_cols_size = struct.calcsize(NUM_COLUMNS_FORMAT)
    meta_fixed_size = struct.calcsize(COLUMN_METADATA_FORMAT)

    # number of metadata entries is length of metadata_entries
    num_metadata_entries = len(metadata_entries)

    # header_size = fixed_header_size + num_cols_size + sum(each metadata fixed size + name length)
    header_size = fixed_header_size + num_cols_size
    for m in metadata_entries:
        name_bytes = m['name'].encode('utf-8')
        header_size += meta_fixed_size + len(name_bytes)

    # Assign offsets for each metadata entry in the same order as compressed_blocks
    current_data_offset = header_size
    for idx, m in enumerate(metadata_entries):
        m['data_offset'] = current_data_offset
        m['string_offset_offset'] = 0  # default
        current_data_offset += m['compressed_size']

    # For string data entries, we want data metadata's string_offset_offset to point to the offset block's data_offset.
    # Since metadata_entries are arranged [col_data, col_offsets] for strings, we can link them:
    i = 0
    while i < len(metadata_entries):
        m = metadata_entries[i]
        if m['type_id'] == TYPE_UTF8_STRING:
            # next metadata entry is the offsets block; set link
            if i + 1 < len(metadata_entries) and metadata_entries[i+1]['name'] == m['name'] + "_offsets":
                m['string_offset_offset'] = metadata_entries[i+1]['data_offset']
            i += 2
        else:
            i += 1

    # WRITE FILE
    print("Writing SCF file...")
    with open(output_path, "wb") as f:
        # Fixed header: magic + total_rows
        f.write(pack_fixed_header(total_rows))

        # Number of metadata entries
        f.write(struct.pack(NUM_COLUMNS_FORMAT, num_metadata_entries))

        # Write metadata entries (fixed part + name bytes), in same order
        for m in metadata_entries:
            name_bytes = m['name'].encode('utf-8')
            f.write(struct.pack(
                COLUMN_METADATA_FORMAT,
                len(name_bytes),
                m['type_id'],
                m['uncompressed_size'],
                m['compressed_size'],
                m['data_offset'],
                m['string_offset_offset']
            ))
            f.write(name_bytes)

        # Write all compressed blocks in the same order
        for block in compressed_blocks:
            f.write(block)

    print("✔ SCF file written successfully:", output_path)
