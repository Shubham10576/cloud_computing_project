"""Import processed CSV datasets into the local SQLite database."""

import csv
import sqlite3
from pathlib import Path
from typing import Dict

from main import run_pipeline
from src.config import PROCESSED_DATA_DIR, PROJECT_ROOT, RAW_DATA_DIR

DEFAULT_DB_PATH = PROJECT_ROOT / "student_perfomance_recovered.db"


def import_csvs_to_sqlite(
    csv_dir: Path = PROCESSED_DATA_DIR,
    db_path: Path = DEFAULT_DB_PATH,
    raw_dir: Path = RAW_DATA_DIR,
    verbose: bool = True,
) -> Dict[str, int]:
    """Load processed CSV files into SQLite tables, running ETL first if CSVs are missing."""
    csv_files = sorted(csv_dir.glob("*.csv")) if csv_dir.exists() else []
    if not csv_files and raw_dir.exists():
        run_pipeline(raw_dir=raw_dir, processed_dir=csv_dir)
        csv_files = sorted(csv_dir.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError(f"No processed CSV files found in {csv_dir}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    imported_counts: Dict[str, int] = {}

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()

        for csv_file in csv_files:
            table_name = csv_file.stem

            with open(csv_file, "r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                columns = reader.fieldnames
                rows = list(reader)

            if not columns:
                if verbose:
                    print(f"Skipped: {csv_file.name} (no columns)")
                continue

            column_definitions = ", ".join(f'"{column}" TEXT' for column in columns)

            cursor.execute(f'DROP TABLE IF EXISTS "{table_name}"')
            cursor.execute(f'CREATE TABLE "{table_name}" ({column_definitions})')

            placeholders = ", ".join(["?"] * len(columns))
            column_names = ", ".join(f'"{column}"' for column in columns)

            cursor.executemany(
                f'INSERT INTO "{table_name}" ({column_names}) VALUES ({placeholders})',
                [[row[column] for column in columns] for row in rows],
            )
            imported_counts[table_name] = len(rows)

            if verbose:
                print(f"Imported {table_name}: {len(rows)} rows")

        conn.commit()

        if verbose:
            print("\nDatabase verification:")
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            for (table_name,) in cursor.fetchall():
                cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
                print(f"{table_name}: {cursor.fetchone()[0]} rows")

    if verbose:
        print("\nImport completed successfully!")

    return imported_counts


def main() -> None:
    """CLI entrypoint for importing processed CSVs into SQLite."""
    import_csvs_to_sqlite()


if __name__ == "__main__":
    main()
