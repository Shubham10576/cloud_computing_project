"""Run analytical SQL queries against the local SQLite database."""

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

from import_to_sqlite import DEFAULT_DB_PATH, import_csvs_to_sqlite

DB_PATH = DEFAULT_DB_PATH

QUERIES: Dict[str, str] = {
    "1. CLASS-WISE PERFORMANCE": """
        SELECT class_name, total_students, average_marks,
               average_attendance_pct, pass_count, pass_percentage
        FROM class_kpis
        ORDER BY class_name;
    """,
    "2. SUBJECT-WISE PERFORMANCE": """
        SELECT subject, average_marks, median_marks,
               min_marks, max_marks, pass_percentage
        FROM subject_summary
        ORDER BY CAST(average_marks AS REAL) DESC;
    """,
    "3. TOP 10 STUDENTS": """
        SELECT student_id, student_name, class_name,
               total_marks, average_marks, grade, overall_rank
        FROM final_student_report
        WHERE overall_rank IS NOT NULL AND overall_rank != ''
        ORDER BY CAST(overall_rank AS INTEGER), student_id
        LIMIT 10;
    """,
    "4. LOW ATTENDANCE ALERTS": """
        SELECT student_id, student_name, class_name, attendance_pct
        FROM final_student_report
        WHERE attendance_pct IS NULL
           OR attendance_pct = ''
           OR CAST(attendance_pct AS REAL) < 75
        ORDER BY CASE WHEN attendance_pct IS NULL OR attendance_pct = '' THEN -1
                      ELSE CAST(attendance_pct AS REAL) END,
                 student_id;
    """,
    "5. DATA QUALITY ANALYSIS": """
        SELECT mark_status, COUNT(*) AS total_records
        FROM subject_marks_report
        GROUP BY mark_status
        ORDER BY total_records DESC;
    """,
}

REQUIRED_TABLES = {
    "class_kpis",
    "final_student_report",
    "subject_marks_report",
    "subject_summary",
}


def ensure_sqlite_ready(db_path: Path = DB_PATH) -> None:
    """Create and populate the SQLite database if it does not exist or lacks tables."""
    if not db_path.exists():
        import_csvs_to_sqlite(db_path=db_path, verbose=False)
        return

    with sqlite3.connect(db_path) as conn:
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }

    if not REQUIRED_TABLES.issubset(existing):
        import_csvs_to_sqlite(db_path=db_path, verbose=False)


def run_sql_analysis(
    db_path: Path = DB_PATH,
    verbose: bool = True,
) -> Dict[str, Tuple[List[str], List[tuple]]]:
    """Execute analytical SQL queries and optionally print formatted results."""
    ensure_sqlite_ready(db_path=db_path)
    results: Dict[str, Tuple[List[str], List[tuple]]] = {}

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        for title, query in QUERIES.items():
            cursor.execute(query)
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            results[title] = (columns, rows)

            if verbose:
                print("\n" + "=" * 55)
                print(title)
                print("=" * 55)
                print(" | ".join(columns))
                for row in rows:
                    print(" | ".join(str(value) for value in row))

    if verbose:
        print("\nSQL ANALYSIS COMPLETED!")

    return results


def main() -> None:
    """CLI entrypoint for executing SQL analysis."""
    run_sql_analysis()


if __name__ == "__main__":
    main()
