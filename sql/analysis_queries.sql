-- ============================================================================
-- Analytical SQL Queries: Student Performance and Attendance Dashboard
-- ============================================================================

-- 1. Subject-wise Average, Minimum, Maximum Marks, and Pass Percentage
SELECT
    m.subject,
    COUNT(m.student_id) AS total_records,
    COUNT(CASE WHEN m.mark_status = 'Valid' THEN 1 END) AS valid_records,
    COUNT(CASE WHEN m.mark_status = 'Absent' THEN 1 END) AS absent_count,
    COUNT(CASE WHEN m.mark_status = 'Missing' THEN 1 END) AS missing_count,
    COUNT(CASE WHEN m.mark_status = 'Invalid' THEN 1 END) AS invalid_count,
    ROUND(AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END), 2) AS average_marks,
    MIN(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) AS min_marks,
    MAX(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) AS max_marks,
    ROUND(
        100.0 * COUNT(CASE WHEN m.mark_status = 'Valid' AND m.marks_obtained >= 40 THEN 1 END)
        / NULLIF(COUNT(CASE WHEN m.mark_status = 'Valid' THEN 1 END), 0),
        2
    ) AS pass_percentage
FROM marks m
GROUP BY m.subject
ORDER BY average_marks DESC NULLS LAST;


-- 2. Student-wise Performance Summary (Marks, Grade, Pass/Fail, Attendance)
SELECT
    s.student_id,
    s.student_name,
    s.class_name,
    s.roll_no,
    NVL(SUM(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained ELSE 0 END), 0) AS total_marks,
    ROUND(AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END), 2) AS average_marks,
    CASE
        WHEN AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) IS NULL THEN 'N/A'
        WHEN AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) >= 90 THEN 'A+'
        WHEN AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) >= 80 THEN 'A'
        WHEN AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) >= 70 THEN 'B+'
        WHEN AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) >= 60 THEN 'B'
        WHEN AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) >= 50 THEN 'C'
        WHEN AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) >= 40 THEN 'D'
        ELSE 'F'
    END AS grade,
    CASE
        WHEN COUNT(CASE WHEN m.mark_status = 'Valid' THEN 1 END) = 0 THEN 'Incomplete'
        WHEN COUNT(CASE WHEN m.mark_status = 'Valid' AND m.marks_obtained < 40 THEN 1 END) > 0
          OR COUNT(CASE WHEN m.mark_status = 'Absent' THEN 1 END) > 0
          OR AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) < 40 THEN 'Fail'
        WHEN COUNT(CASE WHEN m.mark_status IN ('Missing', 'Invalid') THEN 1 END) > 0
          OR COUNT(CASE WHEN m.mark_status = 'Valid' THEN 1 END) < 5 THEN 'Incomplete'
        ELSE 'Pass'
    END AS pass_status,
    a.attendance_pct,
    a.attendance_status
FROM students s
LEFT JOIN marks m ON s.student_id = m.student_id
LEFT JOIN attendance a ON s.student_id = a.student_id
GROUP BY s.student_id, s.student_name, s.class_name, s.roll_no, a.attendance_pct, a.attendance_status
ORDER BY average_marks DESC NULLS LAST, s.student_id;


-- 3. Ranking Query with Competition Tie Handling (Overall and Within Class)
WITH student_scores AS (
    SELECT
        s.student_id,
        s.student_name,
        s.class_name,
        ROUND(AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END), 2) AS average_marks,
        NVL(SUM(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained ELSE 0 END), 0) AS total_marks
    FROM students s
    LEFT JOIN marks m ON s.student_id = m.student_id
    GROUP BY s.student_id, s.student_name, s.class_name
)
SELECT
    student_id,
    student_name,
    class_name,
    total_marks,
    average_marks,
    RANK() OVER (ORDER BY average_marks DESC NULLS LAST) AS overall_rank,
    DENSE_RANK() OVER (ORDER BY average_marks DESC NULLS LAST) AS dense_overall_rank,
    RANK() OVER (PARTITION BY class_name ORDER BY average_marks DESC NULLS LAST) AS class_rank
FROM student_scores
ORDER BY overall_rank, student_id;


-- 4. Attendance Analysis (Students Below 75% or Missing Attendance)
SELECT
    s.student_id,
    s.student_name,
    s.class_name,
    a.total_classes,
    a.classes_attended,
    a.attendance_pct,
    NVL(a.attendance_status, 'Missing') AS attendance_status,
    CASE
        WHEN a.attendance_pct IS NULL THEN 'Missing/Invalid Attendance'
        WHEN a.attendance_pct = 0 THEN 'Critical: Zero Attendance'
        WHEN a.attendance_pct < 75 THEN 'Below 75% Threshold'
        ELSE 'Meets Attendance Requirement'
    END AS attendance_alert
FROM students s
LEFT JOIN attendance a ON s.student_id = a.student_id
WHERE a.attendance_pct IS NULL OR a.attendance_pct < 75
ORDER BY a.attendance_pct ASC NULLS FIRST, s.student_id;


-- 5. Class-wise KPIs (10-A vs 10-B)
WITH student_metrics AS (
    SELECT
        s.student_id,
        s.class_name,
        AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) AS avg_marks,
        a.attendance_pct,
        CASE
            WHEN COUNT(CASE WHEN m.mark_status = 'Valid' THEN 1 END) = 0 THEN 'Incomplete'
            WHEN COUNT(CASE WHEN m.mark_status = 'Valid' AND m.marks_obtained < 40 THEN 1 END) > 0
              OR COUNT(CASE WHEN m.mark_status = 'Absent' THEN 1 END) > 0
              OR AVG(CASE WHEN m.mark_status = 'Valid' THEN m.marks_obtained END) < 40 THEN 'Fail'
            WHEN COUNT(CASE WHEN m.mark_status IN ('Missing', 'Invalid') THEN 1 END) > 0
              OR COUNT(CASE WHEN m.mark_status = 'Valid' THEN 1 END) < 5 THEN 'Incomplete'
            ELSE 'Pass'
        END AS pass_status
    FROM students s
    LEFT JOIN marks m ON s.student_id = m.student_id
    LEFT JOIN attendance a ON s.student_id = a.student_id
    GROUP BY s.student_id, s.class_name, a.attendance_pct
)
SELECT
    class_name,
    COUNT(*) AS total_students,
    ROUND(AVG(avg_marks), 2) AS class_avg_marks,
    ROUND(MAX(avg_marks), 2) AS highest_student_avg,
    ROUND(MIN(avg_marks), 2) AS lowest_student_avg,
    ROUND(AVG(attendance_pct), 2) AS class_avg_attendance,
    COUNT(CASE WHEN pass_status = 'Pass' THEN 1 END) AS pass_count,
    COUNT(CASE WHEN pass_status = 'Fail' THEN 1 END) AS fail_count,
    COUNT(CASE WHEN pass_status = 'Incomplete' THEN 1 END) AS incomplete_count,
    ROUND(100.0 * COUNT(CASE WHEN pass_status = 'Pass' THEN 1 END) / COUNT(*), 2) AS pass_percentage,
    COUNT(CASE WHEN attendance_pct < 75 THEN 1 END) AS low_attendance_students
FROM student_metrics
GROUP BY class_name
ORDER BY class_name;
