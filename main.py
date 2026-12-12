"""Main entry point for the Student Performance and Attendance ETL & Analytics pipeline."""

from pathlib import Path
from typing import Dict
import pandas as pd

from src.config import AnalyticsConfig, DEFAULT_CONFIG, PROCESSED_DATA_DIR, RAW_DATA_DIR
from src.data_cleaning import clean_attendance, clean_marks, clean_students
from src.data_merging import build_subject_marks_report
from src.performance_analysis import (
    analyze_student_performance,
    generate_class_kpis,
    generate_subject_summary,
)


def run_pipeline(
    raw_dir: Path = RAW_DATA_DIR,
    processed_dir: Path = PROCESSED_DATA_DIR,
    config: AnalyticsConfig = DEFAULT_CONFIG,
) -> Dict[str, pd.DataFrame]:
    """Execute end-to-end ETL: load raw CSVs, clean, merge, analyze, and export processed CSVs."""
    processed_dir.mkdir(parents=True, exist_ok=True)

    raw_students = pd.read_csv(raw_dir / "students.csv")
    raw_marks = pd.read_csv(raw_dir / "marks.csv")
    raw_attendance = pd.read_csv(raw_dir / "attendance.csv")

    students_clean = clean_students(raw_students)
    marks_clean = clean_marks(raw_marks, config=config)
    attendance_clean = clean_attendance(raw_attendance, config=config)

    subject_marks_report = build_subject_marks_report(
        students_clean, marks_clean, config=config
    )
    final_student_report = analyze_student_performance(
        students_clean, subject_marks_report, attendance_clean, config=config
    )
    subject_summary = generate_subject_summary(subject_marks_report, config=config)
    class_kpis = generate_class_kpis(final_student_report)

    outputs = {
        "final_student_report": final_student_report,
        "subject_marks_report": subject_marks_report,
        "subject_summary": subject_summary,
        "class_kpis": class_kpis,
    }

    for name, df in outputs.items():
        df.to_csv(processed_dir / f"{name}.csv", index=False)

    return outputs


def main() -> None:
    """Run the default pipeline and print a concise execution summary."""
    outputs = run_pipeline()
    student_df = outputs["final_student_report"]
    subject_df = outputs["subject_summary"]
    class_df = outputs["class_kpis"]

    print("=== Student Performance & Attendance Pipeline Completed ===")
    print(f"Total Unique Students : {len(student_df)}")
    print(f"Overall Average Marks : {student_df['average_marks'].mean():.2f}")
    print(f"Overall Avg Attendance: {student_df['attendance_pct'].mean():.2f}%")
    print(f"Pass Count            : {(student_df['pass_status'] == 'Pass').sum()} / {len(student_df)}")
    print(f"Needs Attention       : {student_df['needs_attention'].sum()}")
    print("\n--- Class KPIs ---")
    print(class_df.to_string(index=False))
    print("\n--- Subject Summary ---")
    print(subject_df[["subject", "average_marks", "max_marks", "min_marks", "pass_percentage"]].to_string(index=False))
    print(f"\nGenerated CSV files in: {PROCESSED_DATA_DIR}")


if __name__ == "__main__":
    main()
