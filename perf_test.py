import time
import csv
from reader import read_custom_format

# --- Test variables ---
csv_file = "test_data.csv"
scf_file = "output.scf"
column_to_test = ["score"]

# --- 1. Read single column from CSV ---
start_csv = time.time()
with open(csv_file, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    col_values = [float(row["score"]) for row in reader]
end_csv = time.time()

csv_time = end_csv - start_csv
print(f"CSV read time (single column): {csv_time:.6f} sec")

# --- 2. Read single column from SCF ---
start_scf = time.time()
total_rows, data = read_custom_format(scf_file, columns_to_read=column_to_test)
end_scf = time.time()

scf_time = end_scf - start_scf
print(f"SCF read time (single column): {scf_time:.6f} sec")

# --- 3. Verify correctness ---
print(f"Column data matches: {col_values == data['score']}")
