
from pathlib import Path

import pandas as pd
import streamlit as st

from main import run_pipeline
from src.config import PROCESSED_DATA_DIR, RAW_DATA_DIR

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Student Performance Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = PROCESSED_DATA_DIR
REQUIRED_FILES = {
    "students": "final_student_report.csv",
    "classes": "class_kpis.csv",
    "subjects": "subject_summary.csv",
    "subject_marks": "subject_marks_report.csv",
}


# ==================================================
# LOAD DATA
# ==================================================

def ensure_processed_data() -> None:
    """Generate processed CSVs automatically if missing and raw CSVs exist."""
    missing = [name for name in REQUIRED_FILES.values() if not (DATA_DIR / name).exists()]
    if missing and RAW_DATA_DIR.exists():
        run_pipeline(raw_dir=RAW_DATA_DIR, processed_dir=DATA_DIR)


@st.cache_data
def load_data():
    ensure_processed_data()

    data = {}

    for key, filename in REQUIRED_FILES.items():

        path = DATA_DIR / filename

        if not path.exists():
            raise FileNotFoundError(f"Missing file: {path}")

        data[key] = pd.read_csv(path)

    return data


try:
    data = load_data()

    students = data["students"].copy()
    classes = data["classes"].copy()
    subjects = data["subjects"].copy()
    subject_marks = data["subject_marks"].copy()

except Exception as e:

    st.error(f"Unable to load data: {e}")
    st.stop()


# ==================================================
# DATA CLEANING
# ==================================================

def convert_numeric(df, columns):

    for column in columns:

        if column in df.columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )


convert_numeric(
    students,
    ["average_marks", "total_marks", "attendance_pct"]
)

convert_numeric(
    classes,
    ["average_marks", "attendance_pct", "pass_count"]
)

convert_numeric(
    subjects,
    ["average_marks", "marks_cleaned"]
)

convert_numeric(
    subject_marks,
    ["average_marks", "marks_cleaned"]
)


# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #f4f7fb;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

h1 {
    color: #172554;
    font-weight: 700;
}

h2, h3 {
    color: #1e3a5f;
}

[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #dbe4f0;
    padding: 20px;
    border-radius: 12px;
}

[data-testid="stMetricValue"] {
    color: #075985;
    font-weight: 700;
}

section[data-testid="stSidebar"] {
    background-color: #eaf0f8;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# DASHBOARD HEADER
# ==================================================

st.title("📊 Student Performance & Attendance Dashboard")

st.markdown(
    "Academic Performance | Attendance Monitoring | Student Analytics"
)

st.divider()


# ==================================================
# SIDEBAR FILTERS
# ==================================================

st.sidebar.title("🎯 Dashboard Filters")

if "class_name" in students.columns:

    class_options = sorted(
        students["class_name"].dropna().unique().tolist()
    )

    selected_classes = st.sidebar.multiselect(
        "Select Class",
        class_options,
        default=class_options
    )

    filtered = students[
        students["class_name"].isin(selected_classes)
    ].copy()

else:

    selected_classes = []
    filtered = students.copy()


if "student_name" in filtered.columns:

    student_options = sorted(
        filtered["student_name"].dropna().unique().tolist()
    )

    selected_students = st.sidebar.multiselect(
        "Select Students",
        student_options,
        default=student_options
    )

    filtered = filtered[
        filtered["student_name"].isin(selected_students)
    ].copy()


st.sidebar.divider()

if st.sidebar.button("🔄 Refresh / Re-run ETL Pipeline", width="stretch"):
    run_pipeline(raw_dir=RAW_DATA_DIR, processed_dir=DATA_DIR)
    load_data.clear()
    st.rerun()

st.sidebar.caption(
    "Use filters to explore student and class performance."
)


# ==================================================
# KEY PERFORMANCE INDICATORS
# ==================================================

st.subheader("📌 Key Performance Indicators")

total_students = (
    filtered["student_id"].nunique()
    if "student_id" in filtered.columns
    else len(filtered)
)

avg_marks = (
    filtered["average_marks"].mean()
    if "average_marks" in filtered.columns
    else None
)

avg_attendance = (
    filtered["attendance_pct"].mean()
    if "attendance_pct" in filtered.columns
    else None
)

if "pass_status" in filtered.columns:

    pass_students = filtered["pass_status"].astype(
        str
    ).str.lower().isin(
        ["pass", "passed"]
    ).sum()

elif "is_pass" in filtered.columns:

    pass_students = filtered["is_pass"].astype(
        str
    ).str.lower().isin(
        ["true", "1", "yes"]
    ).sum()

else:

    pass_students = "N/A"


c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Students",
    total_students
)

c2.metric(
    "Average Marks",
    f"{avg_marks:.2f}%" if pd.notna(avg_marks) else "N/A"
)

c3.metric(
    "Average Attendance",
    f"{avg_attendance:.2f}%" if pd.notna(avg_attendance) else "N/A"
)

c4.metric(
    "Pass Students",
    pass_students
)


st.divider()


# ==================================================
# CLASS AND SUBJECT PERFORMANCE
# ==================================================

left, right = st.columns(2)

with left:

    st.subheader("📚 Class-wise Performance")

    if (
        "class_name" in classes.columns
        and "average_marks" in classes.columns
    ):

        class_chart = classes[
            classes["class_name"].isin(selected_classes)
        ].set_index("class_name")[["average_marks"]]

        st.bar_chart(
            class_chart,
            height=320
        )

    else:

        st.info("Class performance data unavailable.")


with right:

    st.subheader("📖 Subject-wise Performance")

    if "subject" in subjects.columns:

        avg_column = (
            "average_marks"
            if "average_marks" in subjects.columns
            else "marks_cleaned"
        )

        if avg_column in subjects.columns:

            subject_chart = (
                subjects.groupby("subject")[avg_column]
                .mean()
                .dropna()
            )

            st.bar_chart(
                subject_chart,
                height=320
            )

        else:

            st.info("Subject average data unavailable.")

    else:

        st.info("Subject data unavailable.")


st.divider()


# ==================================================
# ATTENDANCE ANALYSIS
# ==================================================

st.subheader("📅 Attendance Analysis")

if (
    "class_name" in filtered.columns
    and "attendance_pct" in filtered.columns
):

    attendance_chart = (
        filtered.groupby("class_name")["attendance_pct"]
        .mean()
        .dropna()
    )

    if not attendance_chart.empty:

        st.bar_chart(
            attendance_chart,
            height=320
        )

    else:

        st.info("Attendance data unavailable for this selection.")

else:

    st.info("Attendance information unavailable.")


st.divider()


# ==================================================
# TOP PERFORMING STUDENTS
# ==================================================

st.subheader("🏆 Top Performing Students")

if "average_marks" in filtered.columns:

    top_students = filtered.sort_values(
        "average_marks",
        ascending=False
    ).head(10)

    display_cols = [
        col for col in [
            "overall_rank",
            "student_id",
            "student_name",
            "class_name",
            "total_marks",
            "average_marks",
            "grade"
        ]
        if col in top_students.columns
    ]

    st.dataframe(
        top_students[display_cols],
        width="stretch",
        hide_index=True
    )

else:

    st.info("Student marks data unavailable.")


st.divider()


# ==================================================
# ATTENDANCE ALERTS
# ==================================================

st.subheader("⚠️ Attendance Alerts")

if "attendance_pct" in filtered.columns:

    alerts = filtered[
        filtered["attendance_pct"].isna()
        | (filtered["attendance_pct"] < 75)
    ].copy()

    if not alerts.empty:

        alert_cols = [
            col for col in [
                "student_id",
                "student_name",
                "class_name",
                "attendance_pct"
            ]
            if col in alerts.columns
        ]

        st.warning(
            f"{len(alerts)} students have attendance below 75% or missing."
        )

        st.dataframe(
            alerts[alert_cols],
            width="stretch",
            hide_index=True
        )

    else:

        st.success("No attendance alerts for this selection.")

else:

    st.info("Attendance data unavailable.")


st.divider()


# ==================================================
# COMPLETE STUDENT REPORT
# ==================================================

st.subheader("📋 Complete Student Report")

st.dataframe(
    filtered,
    width="stretch",
    hide_index=True
)

st.download_button(
    label="⬇️ Download Filtered Report (CSV)",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="filtered_student_report.csv",
    mime="text/csv",
)


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "Student Performance & Attendance Analytics | "
    "Developed using Python, Pandas and Streamlit"
)
