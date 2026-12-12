"""Data merging module combining cleaned student, marks, and attendance datasets."""

import numpy as np
import pandas as pd

from src.config import AnalyticsConfig, DEFAULT_CONFIG


def build_subject_marks_report(
    students_df: pd.DataFrame,
    marks_df: pd.DataFrame,
    config: AnalyticsConfig = DEFAULT_CONFIG,
    include_missing_expected_subjects: bool = True,
) -> pd.DataFrame:
    """Create a complete student-by-subject report, flagging missing expected subject entries."""
    if include_missing_expected_subjects and not students_df.empty:
        subjects = list(dict.fromkeys(list(config.expected_subjects) + marks_df["subject"].dropna().tolist()))
        scaffold = pd.MultiIndex.from_product(
            [students_df["student_id"].tolist(), subjects],
            names=["student_id", "subject"],
        ).to_frame(index=False)

        merged = scaffold.merge(
            marks_df,
            on=["student_id", "subject"],
            how="left",
        )
    else:
        merged = marks_df.copy()

    merged = students_df[["student_id", "student_name", "class_name", "gender", "roll_no"]].merge(
        merged,
        on="student_id",
        how="right" if not include_missing_expected_subjects else "inner",
    )

    # Fill defaults for scaffolded missing subject rows
    merged["exam_term"] = merged["exam_term"].fillna("Term-1")
    merged["max_marks"] = merged["max_marks"].fillna(config.max_valid_mark)
    merged["raw_marks"] = merged["raw_marks"].fillna("")
    merged["mark_status"] = merged["mark_status"].fillna("Missing")
    merged["is_absent"] = merged["is_absent"].fillna(False).astype(bool)
    merged["is_missing"] = (merged["mark_status"] == "Missing").astype(bool)
    merged["is_invalid"] = merged["is_invalid"].fillna(False).astype(bool)
    merged["is_zero_score"] = merged["is_zero_score"].fillna(False).astype(bool)

    def _subject_pass_status(row: pd.Series) -> str:
        status = row["mark_status"]
        if status == "Absent":
            return "Absent"
        if status in {"Missing", "Invalid"} or pd.isna(row["marks_cleaned"]):
            return "Incomplete"
        return "Pass" if row["marks_cleaned"] >= config.pass_marks_threshold else "Fail"

    merged["subject_pass_status"] = merged.apply(_subject_pass_status, axis=1)

    ordered_cols = [
        "student_id",
        "student_name",
        "class_name",
        "roll_no",
        "gender",
        "exam_term",
        "subject",
        "raw_marks",
        "marks_cleaned",
        "max_marks",
        "mark_status",
        "subject_pass_status",
        "is_absent",
        "is_missing",
        "is_invalid",
        "is_zero_score",
    ]
    return merged[ordered_cols].sort_values(by=["class_name", "roll_no", "subject"]).reset_index(drop=True)


def merge_student_level_data(
    students_df: pd.DataFrame,
    marks_summary_df: pd.DataFrame,
    attendance_df: pd.DataFrame,
) -> pd.DataFrame:
    """Left-merge student master records with marks summary and cleaned attendance."""
    merged = students_df.merge(marks_summary_df, on="student_id", how="left")
    attendance_cols = [
        "student_id",
        "total_classes",
        "classes_attended",
        "attendance_pct",
        "attendance_status",
        "is_attendance_missing",
        "below_75_attendance",
    ]
    merged = merged.merge(attendance_df[attendance_cols], on="student_id", how="left")

    # Handle students completely missing from attendance.csv
    merged["attendance_status"] = merged["attendance_status"].fillna("Missing")
    merged["is_attendance_missing"] = merged["is_attendance_missing"].fillna(True).astype(bool)
    merged["below_75_attendance"] = merged["below_75_attendance"].fillna(False).astype(bool)
    return merged
