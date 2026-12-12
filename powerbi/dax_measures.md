# DAX Measures for Student Performance and Attendance Dashboard

Create a dedicated measure table (e.g., `_Measures`) in Power BI Desktop and add the following DAX measures referencing the imported `final_student_report` and `subject_marks_report` tables.

## 1. Core KPI Measures

```dax
Total Students =
DISTINCTCOUNT ( final_student_report[student_id] )
```

```dax
Average Marks =
AVERAGE ( final_student_report[average_marks] )
```

```dax
Average Attendance % =
AVERAGE ( final_student_report[attendance_pct] )
```

```dax
Pass Count =
CALCULATE (
    COUNTROWS ( final_student_report ),
    final_student_report[pass_status] = "Pass"
)
```

```dax
Pass Percentage =
DIVIDE (
    [Pass Count],
    [Total Students],
    0
)
```
*(Format `Pass Percentage` as Percentage with 1 or 2 decimal places.)*

```dax
Students Requiring Attention =
CALCULATE (
    COUNTROWS ( final_student_report ),
    final_student_report[needs_attention] = TRUE ()
)
```

## 2. Subject & Attendance Supporting Measures

```dax
Subject Average Marks =
CALCULATE (
    AVERAGE ( subject_marks_report[marks_cleaned] ),
    subject_marks_report[mark_status] = "Valid"
)
```

```dax
Subject Pass Percentage =
VAR ValidCount =
    CALCULATE (
        COUNTROWS ( subject_marks_report ),
        subject_marks_report[mark_status] = "Valid"
    )
VAR PassCount =
    CALCULATE (
        COUNTROWS ( subject_marks_report ),
        subject_marks_report[subject_pass_status] = "Pass"
    )
RETURN
    DIVIDE ( PassCount, ValidCount, 0 )
```

```dax
Low Attendance Students =
CALCULATE (
    COUNTROWS ( final_student_report ),
    final_student_report[below_75_attendance] = TRUE ()
)
```

```dax
Attendance Status Color =
VAR AttPct = SELECTEDVALUE ( final_student_report[attendance_pct] )
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( AttPct ), "#D97706",
        AttPct < 75, "#DC2626",
        "#1E3A8A"
    )
```

```dax
Pass Status Badge Color =
SWITCH (
    SELECTEDVALUE ( final_student_report[pass_status] ),
    "Pass", "#16A34A",
    "Fail", "#DC2626",
    "Incomplete", "#D97706",
    "#64748B"
)
```
