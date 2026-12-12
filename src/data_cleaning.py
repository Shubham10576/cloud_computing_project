"""Data cleaning and normalization functions for students, marks, and attendance."""

from typing import Tuple
import numpy as np
import pandas as pd

from src.config import AnalyticsConfig, DEFAULT_CONFIG


def _normalize_str_series(series: pd.Series, case: str = "strip") -> pd.Series:
    """Strip whitespace and apply consistent casing to a string series while preserving nulls."""
    cleaned = series.where(series.notna(), other=pd.NA)
    mask = cleaned.notna()
    result = pd.Series(pd.NA, index=series.index, dtype="object")
    if not mask.any():
        return result

    vals = cleaned[mask].astype(str).str.strip()
    vals = vals.replace({"": pd.NA, "nan": pd.NA, "NaN": pd.NA, "None": pd.NA, "NULL": pd.NA, "null": pd.NA})

    valid = vals.notna()
    if case == "upper":
        vals.loc[valid] = vals.loc[valid].str.upper()
    elif case == "title":
        vals.loc[valid] = vals.loc[valid].str.title()

    result.loc[mask] = vals
    return result


def clean_students(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize student metadata and remove duplicate student_id records."""
    cleaned = df.copy()
    cleaned["student_id"] = _normalize_str_series(cleaned["student_id"], case="upper")
    cleaned["student_name"] = _normalize_str_series(cleaned["student_name"], case="title")
    cleaned["class_name"] = _normalize_str_series(cleaned["class_name"], case="upper")
    cleaned["gender"] = _normalize_str_series(cleaned["gender"], case="title")
    cleaned["roll_no"] = pd.to_numeric(cleaned["roll_no"], errors="coerce").astype("Int64")

    # Drop rows with missing primary key and deduplicate on normalized student_id
    cleaned = cleaned.dropna(subset=["student_id"])
    cleaned = cleaned.drop_duplicates(subset=["student_id"], keep="first").reset_index(drop=True)
    return cleaned


def _classify_single_mark(raw_val: object, config: AnalyticsConfig) -> Tuple[float, str]:
    """Classify and clean a single raw mark entry into (numeric_mark, status)."""
    if pd.isna(raw_val):
        return np.nan, "Missing"

    text = str(raw_val).strip()
    if text == "" or text.upper() in {"NA", "N/A", "NULL", "NONE", "NAN"}:
        return np.nan, "Missing"

    if text.upper() in {"AB", "ABSENT"}:
        return np.nan, "Absent"

    try:
        numeric_val = float(text)
    except ValueError:
        return np.nan, "Invalid"

    if numeric_val < config.min_valid_mark or numeric_val > config.max_valid_mark:
        return np.nan, "Invalid"

    return round(numeric_val, 2), "Valid"


def clean_marks(df: pd.DataFrame, config: AnalyticsConfig = DEFAULT_CONFIG) -> pd.DataFrame:
    """Clean marks data, remove duplicates, and classify valid, zero, absent, missing, and invalid marks."""
    cleaned = df.copy()
    cleaned["student_id"] = _normalize_str_series(cleaned["student_id"], case="upper")
    cleaned["subject"] = _normalize_str_series(cleaned["subject"], case="title")
    if "exam_term" in cleaned.columns:
        cleaned["exam_term"] = _normalize_str_series(cleaned["exam_term"], case="strip").fillna("Term-1")
    else:
        cleaned["exam_term"] = "Term-1"

    if "max_marks" in cleaned.columns:
        cleaned["max_marks"] = pd.to_numeric(cleaned["max_marks"], errors="coerce").fillna(config.max_valid_mark)
    else:
        cleaned["max_marks"] = config.max_valid_mark

    cleaned = cleaned.dropna(subset=["student_id", "subject"])

    # Preserve raw mark string for auditability before deduplication/classification
    cleaned["raw_marks"] = cleaned["marks_obtained"].apply(
        lambda v: "" if pd.isna(v) else str(v).strip()
    )

    classified = cleaned["marks_obtained"].apply(lambda v: _classify_single_mark(v, config))
    cleaned["marks_cleaned"] = [item[0] for item in classified]
    cleaned["mark_status"] = [item[1] for item in classified]

    # Prefer valid marks over invalid/missing if duplicates exist for the same student-subject-term
    status_priority = {"Valid": 0, "Absent": 1, "Invalid": 2, "Missing": 3}
    cleaned["_priority"] = cleaned["mark_status"].map(status_priority).fillna(4)
    cleaned = (
        cleaned.sort_values(by=["student_id", "subject", "exam_term", "_priority"])
        .drop_duplicates(subset=["student_id", "subject", "exam_term"], keep="first")
        .drop(columns=["_priority"])
        .reset_index(drop=True)
    )

    cleaned["is_absent"] = cleaned["mark_status"] == "Absent"
    cleaned["is_missing"] = cleaned["mark_status"] == "Missing"
    cleaned["is_invalid"] = cleaned["mark_status"] == "Invalid"
    cleaned["is_zero_score"] = (cleaned["mark_status"] == "Valid") & (cleaned["marks_cleaned"] == 0.0)
    return cleaned


def clean_attendance(df: pd.DataFrame, config: AnalyticsConfig = DEFAULT_CONFIG) -> pd.DataFrame:
    """Clean attendance data, deduplicate records, and calculate attendance percentages safely."""
    cleaned = df.copy()
    cleaned["student_id"] = _normalize_str_series(cleaned["student_id"], case="upper")
    if "term" in cleaned.columns:
        cleaned["term"] = _normalize_str_series(cleaned["term"], case="strip").fillna("Term-1")
    else:
        cleaned["term"] = "Term-1"

    cleaned["total_classes"] = pd.to_numeric(cleaned["total_classes"], errors="coerce")
    cleaned["classes_attended"] = pd.to_numeric(cleaned["classes_attended"], errors="coerce")

    cleaned = cleaned.dropna(subset=["student_id"])
    # Prefer complete attendance rows if duplicate student_id-term exists
    cleaned["_has_both"] = cleaned["total_classes"].notna() & cleaned["classes_attended"].notna()
    cleaned = (
        cleaned.sort_values(by=["student_id", "term", "_has_both"], ascending=[True, True, False])
        .drop_duplicates(subset=["student_id", "term"], keep="first")
        .drop(columns=["_has_both"])
        .reset_index(drop=True)
    )

    attendance_pcts = []
    statuses = []
    is_missing_flags = []
    below_threshold_flags = []

    for _, row in cleaned.iterrows():
        total = row["total_classes"]
        attended = row["classes_attended"]

        if pd.isna(total) or pd.isna(attended) or total < 0 or attended < 0 or attended > total:
            attendance_pcts.append(np.nan)
            statuses.append("Missing" if (pd.isna(total) or pd.isna(attended)) else "Invalid")
            is_missing_flags.append(True)
            below_threshold_flags.append(False)
        elif total == 0:
            attendance_pcts.append(0.0)
            statuses.append("Zero Classes")
            is_missing_flags.append(False)
            below_threshold_flags.append(True)
        else:
            pct = round((attended / total) * 100.0, 2)
            attendance_pcts.append(pct)
            if attended == 0:
                statuses.append("Zero Attendance")
            elif pct < config.attendance_threshold:
                statuses.append("Low Attendance")
            else:
                statuses.append("Normal")
            is_missing_flags.append(False)
            below_threshold_flags.append(pct < config.attendance_threshold)

    cleaned["attendance_pct"] = attendance_pcts
    cleaned["attendance_status"] = statuses
    cleaned["is_attendance_missing"] = is_missing_flags
    cleaned["below_75_attendance"] = below_threshold_flags
    return cleaned
