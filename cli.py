# cli.py
import argparse
from writer import write_custom_format
from reader import read_custom_format
import csv

def main():
    p = argparse.ArgumentParser(description="SCF CLI")
    sub = p.add_subparsers(dest='cmd', required=True)

    c1 = sub.add_parser('csv_to_custom', help='Convert CSV to SCF')
    c1.add_argument('input_csv')
    c1.add_argument('output_scf')
    c1.add_argument('--schema', required=True, help='e.g. id:int32,score:float64,name:string')

    c2 = sub.add_parser('custom_to_csv', help='Convert SCF to CSV (full or selective)')
    c2.add_argument('input_scf')
    c2.add_argument('output_csv')
    c2.add_argument('--columns', help='comma-separated list of columns to read (optional)')

    args = p.parse_args()

    if args.cmd == 'csv_to_custom':
        write_custom_format(args.input_csv, args.output_scf, args.schema)
        print("✔ Conversion Successful!")

    elif args.cmd == 'custom_to_csv':
        cols = None
        if args.columns:
            cols = [c.strip() for c in args.columns.split(",") if c.strip()]
        total_rows, data = read_custom_format(args.input_scf, cols)

        # Determine column order: if cols given use that, else use keys from data
        if cols:
            col_order = cols
        else:
            col_order = list(data.keys())

        with open(args.output_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(col_order)
            for i in range(total_rows):
                row = []
                for c in col_order:
                    val = data.get(c)
                    if val is None:
                        row.append("")
                    else:
                        row.append(str(val[i]))
                writer.writerow(row)

        print("✔ File converted back to CSV!")

if __name__ == "__main__":
    main()
