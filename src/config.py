"""Configurable thresholds and constants for the Student Performance & Attendance pipeline."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Tuple


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"


@dataclass(frozen=True)
class AnalyticsConfig:
    """Configuration for grading scale, pass criteria, and attendance thresholds."""

    expected_subjects: Tuple[str, ...] = (
        "Mathematics",
        "Science",
        "English",
        "Computer Science",
        "Social Studies",
    )
    min_valid_mark: float = 0.0
    max_valid_mark: float = 100.0
    pass_marks_threshold: float = 40.0
    attendance_threshold: float = 75.0
    attention_marks_threshold: float = 50.0
    grade_scale: Tuple[Tuple[float, str], ...] = field(
        default_factory=lambda: (
            (90.0, "A+"),
            (80.0, "A"),
            (70.0, "B+"),
            (60.0, "B"),
            (50.0, "C"),
            (40.0, "D"),
            (0.0, "F"),
        )
    )


DEFAULT_CONFIG = AnalyticsConfig()
