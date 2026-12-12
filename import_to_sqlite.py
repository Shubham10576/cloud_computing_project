import csv
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CSV_DIR = BASE_DIR / "Data" / "processed"
DB_PATH = BASE_DIR / "student_perfomance_recovered.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

for csv_file in CSV_DIR.glob("*.csv"):
    table_name = csv_file.stem

    with open(csv_file, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames
        rows = list(reader)

    if not columns:
        print(f"Skipped: {csv_file.name} (no columns)")
        continue

    column_definitions = ", ".join(
        f'"{column}" TEXT' for column in columns
    )

    cursor.execute(f'DROP TABLE IF EXISTS "{table_name}"')
    cursor.execute(
        f'CREATE TABLE "{table_name}" ({column_definitions})'
    )

    placeholders = ", ".join(["?"] * len(columns))
    column_names = ", ".join(f'"{column}"' for column in columns)

    cursor.executemany(
        f'INSERT INTO "{table_name}" ({column_names}) '
        f'VALUES ({placeholders})',
        [[row[column] for column in columns] for row in rows]
    )

    print(f"Imported {table_name}: {len(rows)} rows")

conn.commit()

print("\nDatabase verification:")
cursor.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
)

for (table_name,) in cursor.fetchall():
    cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
    print(f"{table_name}: {cursor.fetchone()[0]} rows")

conn.close()
print("\nImport completed successfully!")