# Simple Columnar File Format Specification (SCF)

## 1. Goals
To provide a simple, portfolio-worthy columnar file format that supports efficient column pruning and data compression.

## 2. Endianness
All multi-byte numeric values (Magic Number, sizes, offsets, data) will use **Little-Endian (LE)** byte order.

## 3. Top-Level File Structure
The file is structured as follows:

| Section | Size (bytes) | Description |
| :--- | :--- | :--- |
| **Header** | Variable | Contains essential metadata: Magic Number, Schema, Row Count, Column Metadata Block. |
| **Column Data 1** | Variable | Compressed binary data for the first column. |
| **Column Data 2** | Variable | Compressed binary data for the second column. |
| ... | ... | ... |

## 4. Header Layout

The Header is a structured block of metadata written at the start of the file.

### 4.1. Fixed Header (First 12 Bytes)

| Field | Data Type | Bytes | Description |
| :--- | :--- | :--- | :--- |
| **Magic Number** | 32-bit Integer (unsigned) | 4 | Fixed value: `0x53434601` (ASCII "SCF\x01"). |
| **Total Rows** | 64-bit Integer (unsigned) | 8 | The total number of rows in the table. |

### 4.2. Schema & Column Metadata Block

Following the Fixed Header is the metadata for all columns. This block is defined as:

1.  **Number of Columns**: 32-bit Integer (unsigned, 4 bytes).
2.  **Column Metadata Array**: An array of metadata structures, one for each column.

**Column Metadata Structure (for each column):**

| Field | Data Type | Bytes | Description |
| :--- | :--- | :--- | :--- |
| **Name Length** | 32-bit Integer (unsigned) | 4 | Length of the column name string. |
| **Column Name** | UTF-8 String | Variable | The name of the column. |
| **Type ID** | 8-bit Integer (unsigned) | 1 | Data type identifier (see 5.1). |
| **Uncompressed Size** | 64-bit Integer (unsigned) | 8 | Size of the data block *before* compression, in bytes. |
| **Compressed Size** | 64-bit Integer (unsigned) | 8 | Size of the data block *after* compression, in bytes. |
| **Data Offset** | 64-bit Integer (unsigned) | 8 | **Crucial for Pruning**: Absolute byte offset from the start of the file to the column's compressed data block. |
| **String Offset Offset (Strings Only)** | 64-bit Integer (unsigned) | 8 | **Crucial for Strings**: Absolute byte offset to the *String Offset Block* for this column. (0 for non-string types). |

## 5. Data Types and Encoding

The format must support at least three types.

### 5.1. Type IDs

| ID | Name | Python `struct` Format (LE) | Description |
| :--- | :--- | :--- | :--- |
| **1** | INT32 | `<i` | 32-bit signed integer. |
| **2** | FLOAT64 | `<d` | 64-bit double-precision floating-point number. |
| **3** | UTF8_STRING | N/A | Variable-length string. |

### 5.2. Data Block Encoding (Per Column)

* **INT32 & FLOAT64**: Data is packed contiguously using the specified Python `struct` format. The entire block is then compressed using **zlib**.
* **UTF8_STRING**: This type requires two contiguous blocks for efficient reading. Both blocks are separately compressed using **zlib**.

    1.  **String Data Block**: All UTF-8 strings concatenated together.
    2.  **String Offset Block**: A contiguous array of 64-bit unsigned integers (`<Q`) where the $i$-th entry is the cumulative byte offset of the $i$-th string *within the String Data Block*. This is essential for quickly finding the $i$-th string.

## 6. Compression
All column data blocks (including the two blocks for `UTF8_STRING`) must be compressed using the **zlib** algorithm. The compressed size is stored in the header.