# 📊 Student Performance and Attendance Dashboard

An end-to-end **Education Analytics Project** built using Python, Pandas, Streamlit, SQLite, SQL, Pytest, and Power BI.

This project analyzes student academic performance, attendance records, subject-wise marks, and academic risk factors across classes **10-A and 10-B**.

It automates data cleaning, validation, KPI generation, SQL analysis, and interactive dashboard visualization.

---

## 1. Problem Statement

Educational institutions often maintain student profiles, examination marks, and attendance in separate spreadsheets. These datasets may contain duplicate records, inconsistent casing, absent markers (`AB`), missing values, and invalid marks.

Manual analysis makes it difficult to identify low-performing students and attendance-related concerns.

This project provides an automated solution for data cleaning, analysis, reporting, and early identification of students requiring attention.

## 2. Project Objectives

- Clean, normalize, and deduplicate raw datasets.
- Identify actual zero marks, absent marks, missing values, and invalid scores.
- Calculate student totals, averages, grades, and rankings.
- Analyze class-wise and subject-wise academic performance.
- Identify students with attendance below 75% or missing attendance.
- Generate analytical reports using Python and SQL.
- Build an interactive dashboard using Streamlit.
- Prepare Power BI dashboard assets and visualizations.
- Validate the data pipeline using automated tests.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python 3 | Data processing and analytics |
| Pandas & NumPy | Data cleaning and transformation |
| Streamlit | Interactive dashboard |
| SQLite | Local database storage |
| SQL | Analytical queries |
| Oracle SQL & PL/SQL | Database scripts and grade procedure |
| Pytest | Automated testing |
| Power BI | Dashboard preparation and visualization |
| Git & GitHub | Version control |

## 4. Project Structure

```text
Student perfomance and attendace dashboard project/
│
├── data/
│   ├── raw/
│   │   ├── students.csv
│   │   ├── marks.csv
│   │   └── attendance.csv
│   │
│   └── processed/
│       ├── final_student_report.csv
│       ├── subject_marks_report.csv
│       ├── subject_summary.csv
│       └── class_kpis.csv
│
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── data_cleaning.py
│   ├── data_merging.py
│   └── performance_analysis.py
│
├── sql/
│   ├── create_tables.sql
│   ├── analysis_queries.sql
│   └── grade_procedure.sql
│
├── powerbi/
│
├── .streamlit/
│   └── config.toml
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── tests/
│   └── test_pipeline.py
│
├── app.py
├── main.py
├── manage.py
├── import_to_sqlite.py
├── run_sql_analysis.py
├── Dockerfile
├── Makefile
├── Procfile
├── requirements.txt
└── README.md
```

## 5. Dataset Details

### Raw Datasets

- **students.csv:** Student details for 24 students across classes 10-A and 10-B.
- **marks.csv:** Subject-wise examination marks across five subjects.
- **attendance.csv:** Student attendance information, including total classes and attended classes.

The raw data includes duplicate records, inconsistent IDs, missing values, absent marks (`AB`), invalid marks, and actual zero scores.

### Processed Datasets

| File | Description |
|---|---|
| final_student_report.csv | Student-level academic and attendance report |
| subject_marks_report.csv | Student-subject marks and data quality status |
| subject_summary.csv | Subject-wise performance statistics |
| class_kpis.csv | Class-level performance indicators |

## 6. Installation

Make sure Python is installed.

Install the required packages:

```bash
python -m pip install pandas numpy streamlit pytest
```

Alternatively, install dependencies from the requirements file:

```bash
python -m pip install -r requirements.txt
```

## 7. Running the Project

### Quick Task Runner (`manage.py`)

Run all core tasks (ETL pipeline, SQLite import, SQL analysis, and automated tests) with a single command:

```bash
python manage.py all
```

Or run individual tasks easily:

```bash
python manage.py etl         # Run ETL pipeline (main.py)
python manage.py db          # Import processed CSVs into SQLite
python manage.py sql         # Run analytical SQL queries
python manage.py test        # Run pytest suite
python manage.py check       # Verify deployment readiness
python manage.py dashboard   # Launch Streamlit dashboard
```

### A. Run Python ETL Pipeline

```bash
python main.py
```

This executes the data cleaning, transformation, and analytics pipeline.

### B. Run Automated Tests

```bash
python -m pytest tests/ -v
```

**Testing Result: 9 tests passed.**

The tests validate:

- Duplicate record handling.
- Missing, absent, invalid, and zero marks.
- Attendance thresholds and missing attendance.
- Student ranking and tie handling.
- Incomplete student records.
- Configurable thresholds.
- End-to-end pipeline execution.
- SQLite auto-bootstrap, SQL analysis queries, and Linux-safe deployment paths.

### C. Run SQL Analysis

```bash
python run_sql_analysis.py
```

This executes analytical queries using the local SQLite database (automatically creating and populating it if needed).

The analysis includes:

- Class-wise performance.
- Subject-wise performance.
- Top-performing students.
- Low-attendance students.
- Data quality statistics.

### D. Run Interactive Streamlit Dashboard

```bash
python -m streamlit run app.py
```

Open the dashboard in your browser:

```text
http://localhost:8501
```

The dashboard runs locally on your computer and automatically generates processed CSVs if they are missing.

## 8. Deployment

### Streamlit Community Cloud

1. Push this repository to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) and select **New app**.
3. Choose the repository, branch `main`, and main file path `app.py`.
4. Click **Deploy** (dependencies are installed from `requirements.txt`, and `.streamlit/config.toml` configures server settings).

### Docker

Build and run the containerized dashboard:

```bash
docker build -t student-performance-dashboard .
docker run --rm -p 8501:8501 student-performance-dashboard
```

Or using `Makefile`:

```bash
make docker-build
make docker-run
```

## 9. Dashboard Features

The interactive dashboard includes:

### Key Performance Indicators

- Total Students
- Average Marks
- Average Attendance
- Pass Students

### Visual Analytics

- Class-wise Performance
- Subject-wise Performance
- Attendance Analysis

### Student Analysis

- Top 10 Performing Students
- Attendance Alerts
- Complete Student Report
- Class and Student Filters

The dashboard helps users explore student performance and identify attendance-related concerns.

## 10. Key Insights

Based on the processed dataset:

### Overall Performance

- Total Students: **24**
- Average Marks: **70.76**
- Average Attendance: **80.98%**
- Pass Students: **16**
- Students flagged for academic or attendance attention: **10**

### Class-wise Comparison

| Metric | Class 10-A | Class 10-B |
|---|---:|---:|
| Students | 12 | 12 |
| Average Marks | 72.36 | 69.16 |
| Average Attendance | 81.53% | 80.38% |
| Pass Students | 8 | 8 |
| Pass Percentage | 66.67% | 66.67% |

### Subject-wise Performance

| Subject | Average Marks |
|---|---:|
| English | 72.70 |
| Computer Science | 72.09 |
| Science | 71.82 |
| Mathematics | 70.65 |
| Social Studies | 69.87 |

English has the highest average marks, while Social Studies has the lowest average marks.

## 11. Database Implementation

The project includes a local SQLite database:

`student_perfomance_recovered.db`

Four processed datasets have been imported as database tables:

- class_kpis
- final_student_report
- subject_marks_report
- subject_summary

Database integrity was verified successfully.

The project also includes Oracle SQL and PL/SQL scripts for schema creation, analytical queries, and grade calculation.

## 12. Future Improvements

- Add interactive student-level performance trends.
- Introduce downloadable PDF and Excel reports.
- Add more advanced visualizations.
- Integrate a live database connection.
- Implement predictive analytics for identifying at-risk students.

## 13. Conclusion

The Student Performance and Attendance Dashboard demonstrates an end-to-end data analytics workflow, from raw data processing and database analysis to automated testing and interactive visualization.

It provides meaningful insights into academic performance, attendance compliance, and students requiring attention.

---

**Project Category:** Data Analytics | Education Analytics | Dashboard Development

**Built using:** Python, Pandas, Streamlit, SQLite, SQL, Pytest, and Power BI.