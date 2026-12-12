-- ============================================================================
-- Oracle PL/SQL: Grade Calculation Function and Summary Refresh Procedure
-- ============================================================================

-- Helper Function: Map Percentage to Letter Grade (A+ to F)
CREATE OR REPLACE FUNCTION get_letter_grade (
    p_average_marks IN NUMBER
) RETURN VARCHAR2
IS
BEGIN
    IF p_average_marks IS NULL THEN
        RETURN 'N/A';
    ELSIF p_average_marks >= 90 THEN
        RETURN 'A+';
    ELSIF p_average_marks >= 80 THEN
        RETURN 'A';
    ELSIF p_average_marks >= 70 THEN
        RETURN 'B+';
    ELSIF p_average_marks >= 60 THEN
        RETURN 'B';
    ELSIF p_average_marks >= 50 THEN
        RETURN 'C';
    ELSIF p_average_marks >= 40 THEN
        RETURN 'D';
    ELSE
        RETURN 'F';
    END IF;
END get_letter_grade;
/

-- Stored Procedure: Calculate Student Grades, Pass/Fail Status, Ranks, and Attention Flags
CREATE OR REPLACE PROCEDURE calculate_student_grades (
    p_pass_threshold        IN NUMBER DEFAULT 40,
    p_attendance_threshold  IN NUMBER DEFAULT 75,
    p_attention_marks_limit IN NUMBER DEFAULT 50
)
IS
    v_total_marks       NUMBER(7, 2);
    v_avg_marks         NUMBER(5, 2);
    v_valid_subjects    NUMBER;
    v_absent_subjects   NUMBER;
    v_missing_invalid   NUMBER;
    v_failed_subjects   NUMBER;
    v_att_pct           NUMBER(5, 2);
    v_grade             VARCHAR2(5);
    v_pass_status       VARCHAR2(15);
    v_needs_attention   CHAR(1);

    CURSOR c_students IS
        SELECT student_id FROM students;
BEGIN
    FOR rec IN c_students LOOP
        SELECT
            NVL(SUM(CASE WHEN mark_status = 'Valid' THEN marks_obtained ELSE 0 END), 0),
            ROUND(AVG(CASE WHEN mark_status = 'Valid' THEN marks_obtained END), 2),
            COUNT(CASE WHEN mark_status = 'Valid' THEN 1 END),
            COUNT(CASE WHEN mark_status = 'Absent' THEN 1 END),
            COUNT(CASE WHEN mark_status IN ('Missing', 'Invalid') THEN 1 END),
            COUNT(CASE WHEN mark_status = 'Valid' AND marks_obtained < p_pass_threshold THEN 1 END)
        INTO
            v_total_marks,
            v_avg_marks,
            v_valid_subjects,
            v_absent_subjects,
            v_missing_invalid,
            v_failed_subjects
        FROM marks
        WHERE student_id = rec.student_id;

        BEGIN
            SELECT attendance_pct
            INTO v_att_pct
            FROM attendance
            WHERE student_id = rec.student_id
              AND ROWNUM = 1;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                v_att_pct := NULL;
        END;

        v_grade := get_letter_grade(v_avg_marks);

        IF v_valid_subjects = 0 THEN
            v_pass_status := 'Incomplete';
        ELSIF v_failed_subjects > 0 OR v_absent_subjects > 0 OR v_avg_marks < p_pass_threshold THEN
            v_pass_status := 'Fail';
        ELSIF v_missing_invalid > 0 OR v_valid_subjects < 5 THEN
            v_pass_status := 'Incomplete';
        ELSE
            v_pass_status := 'Pass';
        END IF;

        IF v_pass_status IN ('Fail', 'Incomplete')
           OR (v_avg_marks IS NOT NULL AND v_avg_marks < p_attention_marks_limit)
           OR (v_att_pct IS NULL OR v_att_pct < p_attendance_threshold)
           OR v_absent_subjects > 0 THEN
            v_needs_attention := 'Y';
        ELSE
            v_needs_attention := 'N';
        END IF;

        MERGE INTO student_performance_summary tgt
        USING (SELECT rec.student_id AS student_id FROM dual) src
        ON (tgt.student_id = src.student_id)
        WHEN MATCHED THEN
            UPDATE SET
                tgt.total_marks     = v_total_marks,
                tgt.average_marks   = v_avg_marks,
                tgt.grade           = v_grade,
                tgt.pass_status     = v_pass_status,
                tgt.attendance_pct  = v_att_pct,
                tgt.needs_attention = v_needs_attention,
                tgt.updated_at      = CURRENT_TIMESTAMP
        WHEN NOT MATCHED THEN
            INSERT (student_id, total_marks, average_marks, grade, pass_status, attendance_pct, needs_attention)
            VALUES (rec.student_id, v_total_marks, v_avg_marks, v_grade, v_pass_status, v_att_pct, v_needs_attention);
    END LOOP;

    -- Update overall competition ranks (1, 2, 2, 4) after all averages are computed
    MERGE INTO student_performance_summary tgt
    USING (
        SELECT
            student_id,
            CASE
                WHEN average_marks IS NULL THEN NULL
                ELSE RANK() OVER (ORDER BY average_marks DESC NULLS LAST)
            END AS computed_rank
        FROM student_performance_summary
    ) src
    ON (tgt.student_id = src.student_id)
    WHEN MATCHED THEN
        UPDATE SET tgt.overall_rank = src.computed_rank;

    COMMIT;
    DBMS_OUTPUT.PUT_LINE('Student grades, ranks, and attention flags updated successfully.');
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK;
        RAISE;
END calculate_student_grades;
/

-- Example Execution Block:
-- SET SERVEROUTPUT ON;
-- EXEC calculate_student_grades(40, 75, 50);
-- SELECT * FROM student_performance_summary ORDER BY overall_rank NULLS LAST;
