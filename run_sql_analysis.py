
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "student_perfomance_recovered.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

queries = {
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
        ORDER BY average_marks DESC;
    """,

    "3. TOP 10 STUDENTS": """
        SELECT student_id, student_name, class_name,
               total_marks, average_marks, grade, overall_rank
        FROM final_student_report
        ORDER BY CAST(overall_rank AS INTEGER)
        LIMIT 10;
    """,

    "4. LOW ATTENDANCE ALERTS": """
        SELECT student_id, student_name, class_name, attendance_pct
        FROM final_student_report
        WHERE CAST(attendance_pct AS REAL) < 75
        ORDER BY CAST(attendance_pct AS REAL);
    """,

    "5. DATA QUALITY ANALYSIS": """
        SELECT mark_status, COUNT(*) AS total_records
        FROM subject_marks_report
        GROUP BY mark_status
        ORDER BY total_records DESC;
    """
}

for title, query in queries.items():
    print("\n" + "=" * 55)
    print(title)
    print("=" * 55)

    cursor.execute(query)
    columns = [description[0] for description in cursor.description]

    print(" | ".join(columns))
    for row in cursor.fetchall():
        print(" | ".join(str(value) for value in row))

conn.close()
print("\nSQL ANALYSIS COMPLETED!")
