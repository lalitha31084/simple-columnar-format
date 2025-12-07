# reader.py
import struct
from utils import (
    FIXED_HEADER_FORMAT,
    NUM_COLUMNS_FORMAT,
    COLUMN_METADATA_FORMAT,
    TYPE_INT32,
    TYPE_FLOAT64,
    TYPE_UTF8_STRING,
    TYPE_ID_TO_STRUCT_FORMAT,
    STRING_OFFSET_FORMAT,
    decompress_data
)

def read_custom_format(path: str, columns_to_read=None):
    """
    Returns: (total_rows, dict_of_columns)
    columns_to_read: None or list of column names (e.g. ["id","name"])
    """
    with open(path, "rb") as f:
        data = f.read()

    pos = 0
    # fixed header
    magic, total_rows = struct.unpack_from(FIXED_HEADER_FORMAT, data, pos)
    pos += struct.calcsize(FIXED_HEADER_FORMAT)

    # number of metadata entries
    (num_meta,) = struct.unpack_from(NUM_COLUMNS_FORMAT, data, pos)
    pos += struct.calcsize(NUM_COLUMNS_FORMAT)

    # read metadata list
    metadata = []
    meta_size = struct.calcsize(COLUMN_METADATA_FORMAT)
    for _ in range(num_meta):
        name_len, type_id, u_size, c_size, d_offset, s_offset = struct.unpack_from(COLUMN_METADATA_FORMAT, data, pos)
        pos += meta_size
        name = data[pos:pos + name_len].decode('utf-8')
        pos += name_len
        metadata.append({
            'name': name,
            'type_id': type_id,
            'uncompressed_size': u_size,
            'compressed_size': c_size,
            'data_offset': d_offset,
            'string_offset_offset': s_offset
        })

    # Build a map from name -> metadata
    meta_by_name = {m['name']: m for m in metadata}

    # Determine which column names to return (exclude the _offsets entries)
    all_col_names = [m['name'] for m in metadata if not m['name'].endswith('_offsets')]
    if columns_to_read is not None:
        wanted = set(columns_to_read)
    else:
        wanted = set(all_col_names)

    result = {}

    # For each actual column (not offsets), if wanted, read it
    for col_name in all_col_names:
        if col_name not in wanted:
            continue

        m = meta_by_name[col_name]
        type_id = m['type_id']
        comp = data[m['data_offset']: m['data_offset'] + m['compressed_size']]
        raw = decompress_data(comp)

        if type_id in (TYPE_INT32, TYPE_FLOAT64):
            fmt = TYPE_ID_TO_STRUCT_FORMAT[type_id]
            size = struct.calcsize(fmt)
            values = []
            for i in range(0, len(raw), size):
                (v,) = struct.unpack_from(fmt, raw, i)
                values.append(v)
            result[col_name] = values

        elif type_id == TYPE_UTF8_STRING:
            # find the offsets metadata by name col_name + "_offsets"
            off_meta = meta_by_name.get(col_name + "_offsets")
            if off_meta is None:
                raise ValueError(f"Missing offsets block for string column {col_name}")

            comp_off = data[off_meta['data_offset']: off_meta['data_offset'] + off_meta['compressed_size']]
            raw_off = decompress_data(comp_off)

            # parse offsets
            off_size = struct.calcsize(STRING_OFFSET_FORMAT)
            offsets = []
            for i in range(0, len(raw_off), off_size):
                (o,) = struct.unpack_from(STRING_OFFSET_FORMAT, raw_off, i)
                offsets.append(o)

            # slice raw string data using offsets (cumulative ends)
            strings = []
            start = 0
            for end in offsets:
                s = raw[start:end].decode('utf-8', errors='replace')
                strings.append(s)
                start = end
            result[col_name] = strings

        else:
            # unknown type_id
            raise ValueError(f"Unknown type_id {type_id} for column {col_name}")

    return total_rows, result
