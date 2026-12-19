"""Automated tests covering data cleaning, edge cases, ranking, thresholds, and pipeline execution."""

from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from main import run_pipeline
from src.config import AnalyticsConfig
from src.data_cleaning import clean_attendance, clean_marks, clean_students
from src.data_merging import build_subject_marks_report
from src.performance_analysis import (
    analyze_student_performance,
    assign_grade,
    generate_class_kpis,
    generate_subject_summary,
)


def _sample_students(ids=("S001", "S002")) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "student_id": sid,
                "student_name": f"Student {idx}",
                "class_name": "10-A" if idx % 2 == 1 else "10-B",
                "gender": "Female",
                "roll_no": idx,
            }
            for idx, sid in enumerate(ids, start=1)
        ]
    )


def test_duplicate_records_removed_across_datasets():
    students_raw = pd.DataFrame(
        [
            {"student_id": "S001", "student_name": "Aarav", "class_name": "10-A", "gender": "Male", "roll_no": 1},
            {"student_id": " s001 ", "student_name": "aarav", "class_name": "10-a", "gender": "male", "roll_no": 1},
        ]
    )
    marks_raw = pd.DataFrame(
        [
            {"student_id": "S001", "subject": "Mathematics", "marks_obtained": 85, "max_marks": 100, "exam_term": "Term-1"},
            {"student_id": "s001", "subject": " mathematics ", "marks_obtained": "", "max_marks": 100, "exam_term": "Term-1"},
        ]
    )
    attendance_raw = pd.DataFrame(
        [
            {"student_id": "S001", "total_classes": 100, "classes_attended": "", "term": "Term-1"},
            {"student_id": "s001", "total_classes": 100, "classes_attended": 90, "term": "Term-1"},
        ]
    )

    students = clean_students(students_raw)
    marks = clean_marks(marks_raw)
    attendance = clean_attendance(attendance_raw)

    assert len(students) == 1
    assert students.loc[0, "student_id"] == "S001"
    assert students.loc[0, "class_name"] == "10-A"

    assert len(marks) == 1
    assert marks.loc[0, "mark_status"] == "Valid"
    assert marks.loc[0, "marks_cleaned"] == 85.0

    assert len(attendance) == 1
    assert attendance.loc[0, "attendance_pct"] == 90.0


def test_missing_absent_invalid_and_actual_zero_marks():
    marks_raw = pd.DataFrame(
        [
            {"student_id": "S001", "subject": "Mathematics", "marks_obtained": "", "max_marks": 100},
            {"student_id": "S001", "subject": "Science", "marks_obtained": "AB", "max_marks": 100},
            {"student_id": "S001", "subject": "English", "marks_obtained": "ab", "max_marks": 100},
            {"student_id": "S001", "subject": "Computer Science", "marks_obtained": 108, "max_marks": 100},
            {"student_id": "S001", "subject": "Social Studies", "marks_obtained": 0, "max_marks": 100},
            {"student_id": "S002", "subject": "Mathematics", "marks_obtained": -5, "max_marks": 100},
            {"student_id": "S002", "subject": "Science", "marks_obtained": "NA", "max_marks": 100},
        ]
    )

    cleaned = clean_marks(marks_raw)
    by_key = {(r["student_id"], r["subject"]): r for _, r in cleaned.iterrows()}

    assert by_key[("S001", "Mathematics")]["mark_status"] == "Missing"
    assert bool(by_key[("S001", "Mathematics")]["is_missing"]) is True
    assert pd.isna(by_key[("S001", "Mathematics")]["marks_cleaned"])

    assert by_key[("S001", "Science")]["mark_status"] == "Absent"
    assert bool(by_key[("S001", "Science")]["is_absent"]) is True

    assert by_key[("S001", "English")]["mark_status"] == "Absent"
    assert bool(by_key[("S001", "English")]["is_absent"]) is True

    assert by_key[("S001", "Computer Science")]["mark_status"] == "Invalid"
    assert bool(by_key[("S001", "Computer Science")]["is_invalid"]) is True

    # Actual scored 0 must remain Valid and NOT be treated as missing
    zero_row = by_key[("S001", "Social Studies")]
    assert zero_row["mark_status"] == "Valid"
    assert zero_row["marks_cleaned"] == 0.0
    assert bool(zero_row["is_zero_score"]) is True
    assert bool(zero_row["is_missing"]) is False

    assert by_key[("S002", "Mathematics")]["mark_status"] == "Invalid"
    assert by_key[("S002", "Science")]["mark_status"] == "Missing"


def test_attendance_below_75_missing_and_zero_attendance():
    attendance_raw = pd.DataFrame(
        [
            {"student_id": "S001", "total_classes": 120, "classes_attended": 84},   # 70.0% -> below 75%
            {"student_id": "S002", "total_classes": 120, "classes_attended": ""},   # Missing
            {"student_id": "S003", "total_classes": 120, "classes_attended": 0},    # Zero attendance
            {"student_id": "S004", "total_classes": 0, "classes_attended": 0},      # Zero total classes
            {"student_id": "S005", "total_classes": 120, "classes_attended": 90},   # Exactly 75.0% -> Normal
        ]
    )

    cleaned = clean_attendance(attendance_raw).set_index("student_id")

    assert cleaned.loc["S001", "attendance_pct"] == 70.0
    assert cleaned.loc["S001", "attendance_status"] == "Low Attendance"
    assert bool(cleaned.loc["S001", "below_75_attendance"]) is True

    assert pd.isna(cleaned.loc["S002", "attendance_pct"])
    assert cleaned.loc["S002", "attendance_status"] == "Missing"
    assert bool(cleaned.loc["S002", "is_attendance_missing"]) is True

    assert cleaned.loc["S003", "attendance_pct"] == 0.0
    assert cleaned.loc["S003", "attendance_status"] == "Zero Attendance"
    assert bool(cleaned.loc["S003", "below_75_attendance"]) is True

    assert cleaned.loc["S004", "attendance_pct"] == 0.0
    assert cleaned.loc["S004", "attendance_status"] == "Zero Classes"
    assert bool(cleaned.loc["S004", "below_75_attendance"]) is True

    assert cleaned.loc["S005", "attendance_pct"] == 75.0
    assert cleaned.loc["S005", "attendance_status"] == "Normal"
    assert bool(cleaned.loc["S005", "below_75_attendance"]) is False


def test_ranking_ties_and_actual_zero_affecting_student_average():
    students = _sample_students(["S001", "S002", "S003", "S004"])
    subjects = ["Mathematics", "Science", "English", "Computer Science", "Social Studies"]

    # S001: avg 90, S002 & S003: tied at 80, S004: avg 32 (includes actual scored 0)
    scores_map = {
        "S001": [90, 90, 90, 90, 90],
        "S002": [80, 80, 80, 80, 80],
        "S003": [75, 85, 80, 80, 80],
        "S004": [0, 40, 40, 40, 40],
    }
    marks_rows = [
        {"student_id": sid, "subject": subj, "marks_obtained": val, "max_marks": 100}
        for sid, vals in scores_map.items()
        for subj, val in zip(subjects, vals)
    ]
    attendance_raw = pd.DataFrame(
        [{"student_id": sid, "total_classes": 100, "classes_attended": 90} for sid in scores_map]
    )

    marks_clean = clean_marks(pd.DataFrame(marks_rows))
    att_clean = clean_attendance(attendance_raw)
    subj_report = build_subject_marks_report(students, marks_clean)
    final_df = analyze_student_performance(students, subj_report, att_clean).set_index("student_id")

    assert final_df.loc["S001", "overall_rank"] == 1
    assert final_df.loc["S002", "overall_rank"] == 2
    assert final_df.loc["S003", "overall_rank"] == 2
    assert final_df.loc["S004", "overall_rank"] == 4

    # S004 actual scored 0 must count toward average (160 / 5 = 32.0) and Fail status
    assert final_df.loc["S004", "total_marks"] == 160.0
    assert final_df.loc["S004", "average_marks"] == 32.0
    assert final_df.loc["S004", "zero_score_count"] == 1
    assert final_df.loc["S004", "pass_status"] == "Fail"
    assert final_df.loc["S004", "grade"] == "F"
    assert bool(final_df.loc["S004", "needs_attention"]) is True


def test_incomplete_student_records_handled_gracefully():
    students = _sample_students(["S001", "S002"])
    # S001 has only 3 subjects; S002 has zero marks entries at all and no attendance entry
    marks_raw = pd.DataFrame(
        [
            {"student_id": "S001", "subject": "Mathematics", "marks_obtained": 80, "max_marks": 100},
            {"student_id": "S001", "subject": "Science", "marks_obtained": 85, "max_marks": 100},
            {"student_id": "S001", "subject": "English", "marks_obtained": 75, "max_marks": 100},
        ]
    )
    attendance_raw = pd.DataFrame(
        [{"student_id": "S001", "total_classes": 100, "classes_attended": 85}]
    )

    marks_clean = clean_marks(marks_raw)
    att_clean = clean_attendance(attendance_raw)
    subj_report = build_subject_marks_report(students, marks_clean)
    final_df = analyze_student_performance(students, subj_report, att_clean).set_index("student_id")

    assert final_df.loc["S001", "record_completeness"] == "Incomplete"
    assert final_df.loc["S001", "missing_count"] == 2
    assert final_df.loc["S001", "pass_status"] == "Incomplete"
    assert bool(final_df.loc["S001", "needs_attention"]) is True

    assert final_df.loc["S002", "record_completeness"] == "Incomplete"
    assert final_df.loc["S002", "subjects_valid"] == 0
    assert pd.isna(final_df.loc["S002", "average_marks"])
    assert final_df.loc["S002", "grade"] == "N/A"
    assert bool(final_df.loc["S002", "is_attendance_missing"]) is True
    assert bool(final_df.loc["S002", "needs_attention"]) is True


def test_configurable_thresholds():
    custom_cfg = AnalyticsConfig(
        pass_marks_threshold=50.0,
        attendance_threshold=80.0,
        attention_marks_threshold=60.0,
        grade_scale=((85.0, "Distinction"), (50.0, "Merit"), (0.0, "Fail")),
    )
    assert assign_grade(86.0, config=custom_cfg) == "Distinction"
    assert assign_grade(65.0, config=custom_cfg) == "Merit"
    assert assign_grade(49.0, config=custom_cfg) == "Fail"

    att = clean_attendance(
        pd.DataFrame([{"student_id": "S001", "total_classes": 100, "classes_attended": 78}]),
        config=custom_cfg,
    )
    assert bool(att.loc[0, "below_75_attendance"]) is True
    assert att.loc[0, "attendance_status"] == "Low Attendance"


def test_end_to_end_pipeline_creates_all_outputs(tmp_path: Path):
    project_raw = Path(__file__).resolve().parent.parent / "data" / "raw"
    outputs = run_pipeline(raw_dir=project_raw, processed_dir=tmp_path)

    expected_files = [
        "final_student_report.csv",
        "subject_marks_report.csv",
        "subject_summary.csv",
        "class_kpis.csv",
    ]
    for filename in expected_files:
        assert (tmp_path / filename).exists(), f"Missing output CSV: {filename}"

    assert len(outputs["final_student_report"]) == 24
    assert len(outputs["subject_marks_report"]) == 120
    assert len(outputs["subject_summary"]) == 5
    assert set(outputs["class_kpis"]["class_name"]) == {"10-A", "10-B"}

    # Verify subject summary & class KPIs integrity
    subj_summary = generate_subject_summary(outputs["subject_marks_report"])
    assert subj_summary["max_marks"].max() <= 100.0
    class_kpis = generate_class_kpis(outputs["final_student_report"])
    assert class_kpis["total_students"].sum() == 24


def test_sqlite_import_and_sql_analysis_auto_bootstrap(tmp_path: Path):
    from import_to_sqlite import import_csvs_to_sqlite
    from run_sql_analysis import run_sql_analysis

    raw_dir = Path(__file__).resolve().parent.parent / "data" / "raw"
    processed_dir = tmp_path / "processed"
    db_path = tmp_path / "test_student_performance.db"

    counts = import_csvs_to_sqlite(
        csv_dir=processed_dir,
        db_path=db_path,
        raw_dir=raw_dir,
        verbose=False,
    )
    assert counts == {
        "class_kpis": 2,
        "final_student_report": 24,
        "subject_marks_report": 120,
        "subject_summary": 5,
    }

    results = run_sql_analysis(db_path=db_path, verbose=False)
    assert len(results) == 5
    assert len(results["1. CLASS-WISE PERFORMANCE"][1]) == 2
    assert len(results["2. SUBJECT-WISE PERFORMANCE"][1]) == 5
    assert len(results["3. TOP 10 STUDENTS"][1]) == 10
    # Includes S123 (missing attendance) plus students below 75%
    low_att_ids = {row[0] for row in results["4. LOW ATTENDANCE ALERTS"][1]}
    assert "S123" in low_att_ids
    assert len(low_att_ids) == 8


def test_app_uses_case_sensitive_lowercase_data_dir():
    app_source = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    assert '"Data"' not in app_source
    req_source = (Path(__file__).resolve().parent.parent / "requirements.txt").read_text(encoding="utf-8")
    assert "streamlit" in req_source.lower()
