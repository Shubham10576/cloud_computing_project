"""Performance analytics, grading, ranking, pass/fail, and KPI generation."""

from typing import List
import numpy as np
import pandas as pd

from src.config import AnalyticsConfig, DEFAULT_CONFIG
from src.data_merging import merge_student_level_data


def assign_grade(percentage: float, config: AnalyticsConfig = DEFAULT_CONFIG) -> str:
    """Map numeric percentage to a letter grade using configurable thresholds."""
    if pd.isna(percentage):
        return "N/A"

    ordered_scale = sorted(config.grade_scale, key=lambda item: item[0], reverse=True)
    for min_score, grade in ordered_scale:
        if percentage >= min_score:
            return grade
    return ordered_scale[-1][1]


def aggregate_student_marks(
    subject_marks_df: pd.DataFrame,
    config: AnalyticsConfig = DEFAULT_CONFIG,
) -> pd.DataFrame:
    """Aggregate subject-level marks into student-level totals, averages, and completeness metrics."""
    rows: List[dict] = []
    for student_id, group in subject_marks_df.groupby("student_id", sort=False):
        valid_marks = group.loc[group["mark_status"] == "Valid", "marks_cleaned"].dropna()
        valid_max = group.loc[group["mark_status"] == "Valid", "max_marks"].dropna()

        subjects_expected = len(group)
        subjects_valid = int(len(valid_marks))
        absent_count = int(group["is_absent"].sum())
        missing_count = int(group["is_missing"].sum())
        invalid_count = int(group["is_invalid"].sum())
        zero_score_count = int(group["is_zero_score"].sum())

        total_marks = round(float(valid_marks.sum()), 2) if subjects_valid > 0 else 0.0
        max_possible_marks = round(float(valid_max.sum()), 2) if subjects_valid > 0 else 0.0
        average_marks = round(float(valid_marks.mean()), 2) if subjects_valid > 0 else np.nan
        min_subject_mark = round(float(valid_marks.min()), 2) if subjects_valid > 0 else np.nan
        failed_subjects_count = int((valid_marks < config.pass_marks_threshold).sum()) if subjects_valid > 0 else 0

        is_complete = (subjects_valid == subjects_expected) and (subjects_expected >= len(config.expected_subjects))
        record_completeness = "Complete" if is_complete else "Incomplete"

        if subjects_valid == 0:
            pass_status = "Incomplete"
        elif failed_subjects_count > 0 or absent_count > 0 or average_marks < config.pass_marks_threshold:
            pass_status = "Fail"
        elif not is_complete or missing_count > 0 or invalid_count > 0:
            pass_status = "Incomplete"
        else:
            pass_status = "Pass"

        rows.append(
            {
                "student_id": student_id,
                "total_marks": total_marks,
                "max_possible_marks": max_possible_marks,
                "average_marks": average_marks,
                "min_subject_mark": min_subject_mark,
                "subjects_expected": subjects_expected,
                "subjects_valid": subjects_valid,
                "absent_count": absent_count,
                "missing_count": missing_count,
                "invalid_count": invalid_count,
                "zero_score_count": zero_score_count,
                "failed_subjects_count": failed_subjects_count,
                "record_completeness": record_completeness,
                "pass_status": pass_status,
            }
        )

    return pd.DataFrame(rows)


def _identify_attention_reason(row: pd.Series, config: AnalyticsConfig) -> str:
    """Return human-readable academic attention reasons for a student row."""
    reasons: List[str] = []

    if row["pass_status"] == "Fail":
        reasons.append("Failed Exam Criteria")
    elif row["pass_status"] == "Incomplete":
        reasons.append("Incomplete Marks Record")

    if pd.notna(row["average_marks"]) and row["average_marks"] < config.attention_marks_threshold:
        reasons.append(f"Low Average (<{config.attention_marks_threshold:g}%)")

    if bool(row["below_75_attendance"]):
        reasons.append(f"Low Attendance (<{config.attendance_threshold:g}%)")
    elif bool(row["is_attendance_missing"]):
        reasons.append("Missing/Invalid Attendance")

    if row["absent_count"] > 0:
        reasons.append("Absent in Exam")
    if row["invalid_count"] > 0:
        reasons.append("Invalid Marks Detected")

    return "; ".join(reasons) if reasons else "None"


def analyze_student_performance(
    students_df: pd.DataFrame,
    subject_marks_df: pd.DataFrame,
    attendance_df: pd.DataFrame,
    config: AnalyticsConfig = DEFAULT_CONFIG,
) -> pd.DataFrame:
    """Produce final student-level report with grades, rankings with tie handling, and attention flags."""
    marks_summary = aggregate_student_marks(subject_marks_df, config=config)
    merged = merge_student_level_data(students_df, marks_summary, attendance_df)

    # Handle students with zero marks rows at all
    int_defaults = {
        "subjects_expected": len(config.expected_subjects),
        "subjects_valid": 0,
        "absent_count": 0,
        "missing_count": len(config.expected_subjects),
        "invalid_count": 0,
        "zero_score_count": 0,
        "failed_subjects_count": 0,
    }
    for col, default_val in int_defaults.items():
        merged[col] = merged[col].fillna(default_val).astype(int)

    merged["total_marks"] = merged["total_marks"].fillna(0.0)
    merged["max_possible_marks"] = merged["max_possible_marks"].fillna(0.0)
    merged["record_completeness"] = merged["record_completeness"].fillna("Incomplete")
    merged["pass_status"] = merged["pass_status"].fillna("Incomplete")
    merged["is_pass"] = merged["pass_status"] == "Pass"

    merged["grade"] = merged["average_marks"].apply(lambda pct: assign_grade(pct, config=config))

    # Competition ranking (1, 2, 2, 4) with tie handling on average_marks
    merged["overall_rank"] = (
        merged["average_marks"].rank(method="min", ascending=False).astype("Int64")
    )
    merged["class_rank"] = (
        merged.groupby("class_name")["average_marks"]
        .rank(method="min", ascending=False)
        .astype("Int64")
    )

    merged["attention_reason"] = merged.apply(
        lambda row: _identify_attention_reason(row, config=config), axis=1
    )
    merged["needs_attention"] = merged["attention_reason"] != "None"

    ordered_cols = [
        "student_id",
        "student_name",
        "class_name",
        "roll_no",
        "gender",
        "total_marks",
        "max_possible_marks",
        "average_marks",
        "grade",
        "overall_rank",
        "class_rank",
        "pass_status",
        "is_pass",
        "total_classes",
        "classes_attended",
        "attendance_pct",
        "attendance_status",
        "below_75_attendance",
        "is_attendance_missing",
        "subjects_expected",
        "subjects_valid",
        "absent_count",
        "missing_count",
        "invalid_count",
        "zero_score_count",
        "failed_subjects_count",
        "record_completeness",
        "needs_attention",
        "attention_reason",
    ]
    return (
        merged[ordered_cols]
        .sort_values(by=["overall_rank", "class_name", "roll_no"], na_position="last")
        .reset_index(drop=True)
    )


def generate_subject_summary(
    subject_marks_df: pd.DataFrame,
    config: AnalyticsConfig = DEFAULT_CONFIG,
) -> pd.DataFrame:
    """Compute subject-wise summary metrics including average, max, min, and pass rates."""
    rows: List[dict] = []
    for subject, group in subject_marks_df.groupby("subject", sort=False):
        valid_scores = group.loc[group["mark_status"] == "Valid", "marks_cleaned"].dropna()
        valid_count = int(len(valid_scores))
        pass_count = int((valid_scores >= config.pass_marks_threshold).sum()) if valid_count > 0 else 0
        fail_count = valid_count - pass_count

        rows.append(
            {
                "subject": subject,
                "total_students": int(group["student_id"].nunique()),
                "valid_records": valid_count,
                "absent_count": int(group["is_absent"].sum()),
                "missing_count": int(group["is_missing"].sum()),
                "invalid_count": int(group["is_invalid"].sum()),
                "average_marks": round(float(valid_scores.mean()), 2) if valid_count > 0 else np.nan,
                "median_marks": round(float(valid_scores.median()), 2) if valid_count > 0 else np.nan,
                "min_marks": round(float(valid_scores.min()), 2) if valid_count > 0 else np.nan,
                "max_marks": round(float(valid_scores.max()), 2) if valid_count > 0 else np.nan,
                "std_dev": round(float(valid_scores.std(ddof=1)), 2) if valid_count > 1 else 0.0,
                "pass_count": pass_count,
                "fail_count": fail_count,
                "pass_percentage": round((pass_count / valid_count) * 100.0, 2) if valid_count > 0 else 0.0,
            }
        )

    return pd.DataFrame(rows).sort_values(by="average_marks", ascending=False, na_position="last").reset_index(drop=True)


def generate_class_kpis(final_student_df: pd.DataFrame) -> pd.DataFrame:
    """Compute class-level KPI aggregations for 10-A and 10-B."""
    rows: List[dict] = []
    for class_name, group in final_student_df.groupby("class_name", sort=True):
        total_students = int(len(group))
        valid_avgs = group["average_marks"].dropna()
        valid_att = group["attendance_pct"].dropna()

        pass_count = int((group["pass_status"] == "Pass").sum())
        fail_count = int((group["pass_status"] == "Fail").sum())
        incomplete_count = int((group["pass_status"] == "Incomplete").sum())

        rows.append(
            {
                "class_name": class_name,
                "total_students": total_students,
                "average_marks": round(float(valid_avgs.mean()), 2) if len(valid_avgs) > 0 else np.nan,
                "highest_average": round(float(valid_avgs.max()), 2) if len(valid_avgs) > 0 else np.nan,
                "lowest_average": round(float(valid_avgs.min()), 2) if len(valid_avgs) > 0 else np.nan,
                "average_attendance_pct": round(float(valid_att.mean()), 2) if len(valid_att) > 0 else np.nan,
                "pass_count": pass_count,
                "fail_count": fail_count,
                "incomplete_count": incomplete_count,
                "pass_percentage": round((pass_count / total_students) * 100.0, 2) if total_students > 0 else 0.0,
                "low_attendance_count": int(group["below_75_attendance"].sum()),
                "attention_required_count": int(group["needs_attention"].sum()),
            }
        )

    return pd.DataFrame(rows).reset_index(drop=True)
