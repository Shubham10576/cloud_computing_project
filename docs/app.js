const DATA_FILES = {
  students: "./data/final_student_report.csv",
  classes: "./data/class_kpis.csv",
  subjects: "./data/subject_summary.csv",
  subjectMarks: "./data/subject_marks_report.csv",
};

const state = {
  students: [],
  classes: [],
  subjects: [],
  subjectMarks: [],
  selectedClasses: new Set(),
  selectedStudentIds: new Set(),
  statusFilter: "all",
  searchQuery: "",
  sortBy: "overall_rank:asc",
};

function parseCsvLine(line) {
  const values = [];
  let current = "";
  let inQuotes = false;

  for (let i = 0; i < line.length; i += 1) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        current += '"';
        i += 1;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      values.push(current);
      current = "";
    } else {
      current += ch;
    }
  }
  values.push(current);
  return values;
}

function parseCsv(text) {
  const lines = text
    .replace(/\r\n/g, "\n")
    .replace(/\r/g, "\n")
    .split("\n")
    .filter((line) => line.trim().length > 0);

  if (lines.length === 0) return [];
  const headers = parseCsvLine(lines[0]);

  return lines.slice(1).map((line) => {
    const cells = parseCsvLine(line);
    const row = {};
    headers.forEach((header, idx) => {
      row[header] = cells[idx] !== undefined ? cells[idx] : "";
    });
    return row;
  });
}

function toNumber(value) {
  if (value === null || value === undefined || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function toBool(value) {
  return String(value).trim().toLowerCase() === "true";
}

function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatNumber(value, decimals = 2, suffix = "") {
  if (value === null || value === undefined || !Number.isFinite(value)) return "N/A";
  return `${value.toFixed(decimals)}${suffix}`;
}

function normalizeStudent(row) {
  return {
    ...row,
    total_marks: toNumber(row.total_marks),
    max_possible_marks: toNumber(row.max_possible_marks),
    average_marks: toNumber(row.average_marks),
    overall_rank: toNumber(row.overall_rank),
    class_rank: toNumber(row.class_rank),
    is_pass: toBool(row.is_pass),
    total_classes: toNumber(row.total_classes),
    classes_attended: toNumber(row.classes_attended),
    attendance_pct: toNumber(row.attendance_pct),
    below_75_attendance: toBool(row.below_75_attendance),
    is_attendance_missing: toBool(row.is_attendance_missing),
    needs_attention: toBool(row.needs_attention),
  };
}

function normalizeSubjectMark(row) {
  return {
    ...row,
    marks_cleaned: toNumber(row.marks_cleaned),
  };
}

function normalizeClassKpi(row) {
  return {
    ...row,
    total_students: toNumber(row.total_students),
    average_marks: toNumber(row.average_marks),
    average_attendance_pct: toNumber(row.average_attendance_pct),
    pass_count: toNumber(row.pass_count),
    pass_percentage: toNumber(row.pass_percentage),
  };
}

function getFilteredStudents() {
  const query = state.searchQuery.trim().toLowerCase();

  return state.students.filter((student) => {
    if (!state.selectedClasses.has(student.class_name)) return false;
    if (!state.selectedStudentIds.has(student.student_id)) return false;

    if (state.statusFilter === "attention") {
      if (!student.needs_attention) return false;
    } else if (state.statusFilter !== "all") {
      if (student.pass_status !== state.statusFilter) return false;
    }

    if (query) {
      const matchName = student.student_name.toLowerCase().includes(query);
      const matchId = student.student_id.toLowerCase().includes(query);
      const matchClass = student.class_name.toLowerCase().includes(query);
      if (!matchName && !matchId && !matchClass) return false;
    }

    return true;
  });
}

function renderClassFilters() {
  const container = document.getElementById("classFilters");
  const classes = [...new Set(state.students.map((s) => s.class_name))].sort();

  container.innerHTML = classes
    .map((cls) => {
      const active = state.selectedClasses.has(cls) ? "active" : "";
      return `<button type="button" class="chip-btn ${active}" data-class="${escapeHtml(cls)}">${escapeHtml(cls)}</button>`;
    })
    .join("");

  container.querySelectorAll(".chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const cls = btn.dataset.class;
      if (state.selectedClasses.has(cls)) {
        state.selectedClasses.delete(cls);
      } else {
        state.selectedClasses.add(cls);
      }
      renderClassFilters();
      renderStudentChecklist();
      renderDashboard();
    });
  });
}

function renderStudentChecklist() {
  const container = document.getElementById("studentChecklist");
  const visibleStudents = state.students
    .filter((s) => state.selectedClasses.has(s.class_name))
    .sort((a, b) => a.student_name.localeCompare(b.student_name));

  if (visibleStudents.length === 0) {
    container.innerHTML = `<div class="empty-state">Select a class to list students.</div>`;
    return;
  }

  container.innerHTML = visibleStudents
    .map((s) => {
      const checked = state.selectedStudentIds.has(s.student_id) ? "checked" : "";
      return `
        <label class="student-check-item">
          <input type="checkbox" value="${escapeHtml(s.student_id)}" ${checked} />
          <span>${escapeHtml(s.student_name)}</span>
          <span class="meta">${escapeHtml(s.class_name)}</span>
        </label>
      `;
    })
    .join("");

  container.querySelectorAll("input[type='checkbox']").forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) {
        state.selectedStudentIds.add(checkbox.value);
      } else {
        state.selectedStudentIds.delete(checkbox.value);
      }
      renderDashboard();
    });
  });
}

function renderKpis(filtered) {
  const total = filtered.length;
  const markValues = filtered.map((s) => s.average_marks).filter((v) => v !== null);
  const attValues = filtered.map((s) => s.attendance_pct).filter((v) => v !== null);
  const passCount = filtered.filter((s) =>
    ["pass", "passed"].includes(String(s.pass_status).toLowerCase())
  ).length;

  const avgMarks = markValues.length
    ? markValues.reduce((sum, v) => sum + v, 0) / markValues.length
    : null;
  const avgAtt = attValues.length
    ? attValues.reduce((sum, v) => sum + v, 0) / attValues.length
    : null;

  document.getElementById("kpiTotalStudents").textContent = String(total);
  document.getElementById("kpiAvgMarks").textContent = formatNumber(avgMarks, 2, "%");
  document.getElementById("kpiAvgAttendance").textContent = formatNumber(avgAtt, 2, "%");
  document.getElementById("kpiPassStudents").textContent = String(passCount);

  const selectedClassList = [...state.selectedClasses].sort().join(", ") || "None";
  document.getElementById("kpiTotalHint").textContent = `Classes: ${selectedClassList}`;
  const passPct = total > 0 ? `${((passCount / total) * 100).toFixed(1)}% pass rate` : "No students selected";
  document.getElementById("kpiPassRateHint").textContent = passPct;

  document.getElementById("datasetBadge").textContent = `${total} of ${state.students.length} students shown`;
}

function renderBarChart(containerId, items, options = {}) {
  const container = document.getElementById(containerId);
  if (!items || items.length === 0) {
    container.innerHTML = `<div class="empty-state">${escapeHtml(options.emptyMessage || "No data available.")}</div>`;
    return;
  }

  const showThreshold = Boolean(options.showThreshold);

  container.innerHTML = `
    <div class="bar-list">
      ${items
        .map((item) => {
          const pct = Math.max(0, Math.min(100, item.value));
          let fillClass = "";
          if (showThreshold) {
            fillClass = item.value >= 75 ? "attendance-ok" : "attendance-low";
          }
          return `
            <div class="bar-row">
              <div class="bar-row-head">
                <span>
                  ${escapeHtml(item.label)}
                  ${item.sublabel ? `<span class="bar-sub">(${escapeHtml(item.sublabel)})</span>` : ""}
                </span>
                <span>${item.value.toFixed(2)}${options.suffix || ""}</span>
              </div>
              <div class="bar-track">
                <div class="bar-fill ${fillClass}" style="width: ${pct.toFixed(2)}%"></div>
                ${showThreshold ? `<div class="threshold-marker" title="75% Threshold"></div>` : ""}
              </div>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

function renderCharts(filtered) {
  // Class-wise performance
  const classNames = [...new Set(filtered.map((s) => s.class_name))].sort();
  const classItems = classNames
    .map((cls) => {
      const subset = filtered.filter((s) => s.class_name === cls);
      const validMarks = subset.map((s) => s.average_marks).filter((v) => v !== null);
      if (!validMarks.length) return null;
      const avg = validMarks.reduce((sum, v) => sum + v, 0) / validMarks.length;
      const passed = subset.filter((s) => s.is_pass).length;
      return {
        label: `Class ${cls}`,
        sublabel: `${subset.length} students · ${passed} passed`,
        value: avg,
      };
    })
    .filter(Boolean);

  renderBarChart("classChart", classItems, {
    suffix: "%",
    emptyMessage: "Class performance data unavailable for this selection.",
  });

  // Subject-wise performance computed dynamically from filtered student IDs
  const filteredIds = new Set(filtered.map((s) => s.student_id));
  const subjectMap = new Map();
  state.subjectMarks.forEach((row) => {
    if (!filteredIds.has(row.student_id)) return;
    if (row.marks_cleaned === null) return;
    if (!subjectMap.has(row.subject)) {
      subjectMap.set(row.subject, []);
    }
    subjectMap.get(row.subject).push(row.marks_cleaned);
  });

  const subjectItems = [...subjectMap.entries()]
    .map(([subject, values]) => ({
      label: subject,
      sublabel: `${values.length} valid scores`,
      value: values.reduce((sum, v) => sum + v, 0) / values.length,
    }))
    .sort((a, b) => b.value - a.value);

  renderBarChart("subjectChart", subjectItems, {
    suffix: "%",
    emptyMessage: "Subject data unavailable for this selection.",
  });

  // Attendance analysis by class
  const attendanceItems = classNames
    .map((cls) => {
      const subset = filtered.filter((s) => s.class_name === cls);
      const validAtt = subset.map((s) => s.attendance_pct).filter((v) => v !== null);
      if (!validAtt.length) return null;
      const avg = validAtt.reduce((sum, v) => sum + v, 0) / validAtt.length;
      const lowCount = subset.filter((s) => s.attendance_pct === null || s.attendance_pct < 75).length;
      return {
        label: `Class ${cls}`,
        sublabel: `${lowCount} below 75% or missing`,
        value: avg,
      };
    })
    .filter(Boolean);

  renderBarChart("attendanceChart", attendanceItems, {
    suffix: "%",
    showThreshold: true,
    emptyMessage: "Attendance data unavailable for this selection.",
  });
}

function getResultBadgeClass(status) {
  const s = String(status).toLowerCase();
  if (s === "pass") return "badge-pass";
  if (s === "fail") return "badge-fail";
  if (s === "incomplete") return "badge-warn";
  return "badge-neutral";
}

function renderTopStudents(filtered) {
  const tbody = document.getElementById("topStudentsBody");
  const top = [...filtered]
    .filter((s) => s.average_marks !== null)
    .sort((a, b) => b.average_marks - a.average_marks)
    .slice(0, 10);

  if (top.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No students match the current filters.</td></tr>`;
    return;
  }

  tbody.innerHTML = top
    .map(
      (s) => `
      <tr>
        <td>#${s.overall_rank ?? "-"}</td>
        <td>${escapeHtml(s.student_id)}</td>
        <td><strong>${escapeHtml(s.student_name)}</strong></td>
        <td>${escapeHtml(s.class_name)}</td>
        <td class="num">${formatNumber(s.total_marks, 0)} / ${formatNumber(s.max_possible_marks, 0)}</td>
        <td class="num"><strong>${formatNumber(s.average_marks, 2, "%")}</strong></td>
        <td><span class="badge badge-neutral">${escapeHtml(s.grade)}</span></td>
      </tr>
    `
    )
    .join("");
}

function renderAttendanceAlerts(filtered) {
  const banner = document.getElementById("attendanceAlertBanner");
  const wrap = document.getElementById("attendanceAlertsWrap");
  const tbody = document.getElementById("attendanceAlertsBody");

  const alerts = filtered.filter((s) => s.attendance_pct === null || s.attendance_pct < 75);

  if (alerts.length === 0) {
    banner.className = "alert alert-success";
    banner.textContent =
      filtered.length === 0
        ? "No students selected."
        : "No attendance alerts for this selection.";
    wrap.classList.add("hidden");
    tbody.innerHTML = "";
    return;
  }

  banner.className = "alert alert-warning";
  banner.textContent = `${alerts.length} student${alerts.length === 1 ? "" : "s"} have attendance below 75% or missing.`;
  wrap.classList.remove("hidden");

  tbody.innerHTML = alerts
    .sort((a, b) => (a.attendance_pct ?? -1) - (b.attendance_pct ?? -1))
    .map(
      (s) => `
      <tr>
        <td>${escapeHtml(s.student_id)}</td>
        <td><strong>${escapeHtml(s.student_name)}</strong></td>
        <td>${escapeHtml(s.class_name)}</td>
        <td class="num">${s.attendance_pct !== null ? formatNumber(s.attendance_pct, 2, "%") : "Missing"}</td>
        <td><span class="badge ${s.is_attendance_missing ? "badge-fail" : "badge-warn"}">${escapeHtml(s.attendance_status)}</span></td>
      </tr>
    `
    )
    .join("");
}

function sortStudents(list) {
  const [field, dir] = state.sortBy.split(":");
  const factor = dir === "desc" ? -1 : 1;

  return [...list].sort((a, b) => {
    const valA = a[field];
    const valB = b[field];
    if (typeof valA === "string" || typeof valB === "string") {
      return String(valA ?? "").localeCompare(String(valB ?? "")) * factor;
    }
    const numA = valA ?? (dir === "asc" ? Infinity : -Infinity);
    const numB = valB ?? (dir === "asc" ? Infinity : -Infinity);
    return (numA - numB) * factor;
  });
}

function renderFullReport(filtered) {
  const tbody = document.getElementById("fullReportBody");
  const sorted = sortStudents(filtered);

  if (sorted.length === 0) {
    tbody.innerHTML = `<tr><td colspan="10" class="empty-state">No student records match the current filters.</td></tr>`;
    return;
  }

  tbody.innerHTML = sorted
    .map((s) => {
      const reason = s.attention_reason && s.attention_reason !== "None" ? s.attention_reason : "On Track";
      const badgeClass = getResultBadgeClass(s.pass_status);
      const attDisplay = s.attendance_pct !== null ? formatNumber(s.attendance_pct, 2, "%") : "Missing";
      return `
        <tr>
          <td>#${s.overall_rank ?? "-"}</td>
          <td>${escapeHtml(s.student_id)}</td>
          <td><strong>${escapeHtml(s.student_name)}</strong></td>
          <td>${escapeHtml(s.class_name)}</td>
          <td class="num">${formatNumber(s.total_marks, 0)}</td>
          <td class="num">${formatNumber(s.average_marks, 2, "%")}</td>
          <td><span class="badge badge-neutral">${escapeHtml(s.grade)}</span></td>
          <td><span class="badge ${badgeClass}">${escapeHtml(s.pass_status)}</span></td>
          <td class="num">${attDisplay}</td>
          <td>${escapeHtml(reason)}</td>
        </tr>
      `;
    })
    .join("");
}

function renderDashboard() {
  const filtered = getFilteredStudents();
  renderKpis(filtered);
  renderCharts(filtered);
  renderTopStudents(filtered);
  renderAttendanceAlerts(filtered);
  renderFullReport(filtered);
}

function downloadFilteredCsv() {
  const filtered = sortStudents(getFilteredStudents());
  if (filtered.length === 0) return;

  const columns = Object.keys(state.students[0]).filter((k) => !k.startsWith("_"));
  const csvRows = [
    columns.join(","),
    ...filtered.map((row) =>
      columns
        .map((col) => {
          const val = row[col] === null || row[col] === undefined ? "" : String(row[col]);
          return /[",\n]/.test(val) ? `"${val.replace(/"/g, '""')}"` : val;
        })
        .join(",")
    ),
  ];

  const blob = new Blob([csvRows.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "filtered_student_report.csv";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

function bindEvents() {
  document.getElementById("statusFilter").addEventListener("change", (e) => {
    state.statusFilter = e.target.value;
    renderDashboard();
  });

  document.getElementById("studentSearch").addEventListener("input", (e) => {
    state.searchQuery = e.target.value;
    renderDashboard();
  });

  document.getElementById("sortSelect").addEventListener("change", (e) => {
    state.sortBy = e.target.value;
    renderFullReport(getFilteredStudents());
  });

  document.getElementById("toggleAllStudentsBtn").addEventListener("click", () => {
    const visibleIds = state.students
      .filter((s) => state.selectedClasses.has(s.class_name))
      .map((s) => s.student_id);
    const allSelected = visibleIds.every((id) => state.selectedStudentIds.has(id));
    if (allSelected) {
      visibleIds.forEach((id) => state.selectedStudentIds.delete(id));
    } else {
      visibleIds.forEach((id) => state.selectedStudentIds.add(id));
    }
    renderStudentChecklist();
    renderDashboard();
  });

  document.getElementById("resetFiltersBtn").addEventListener("click", () => {
    state.selectedClasses = new Set(state.students.map((s) => s.class_name));
    state.selectedStudentIds = new Set(state.students.map((s) => s.student_id));
    state.statusFilter = "all";
    state.searchQuery = "";
    state.sortBy = "overall_rank:asc";
    document.getElementById("statusFilter").value = "all";
    document.getElementById("studentSearch").value = "";
    document.getElementById("sortSelect").value = "overall_rank:asc";
    renderClassFilters();
    renderStudentChecklist();
    renderDashboard();
  });

  document.getElementById("downloadCsvBtn").addEventListener("click", downloadFilteredCsv);
}

async function fetchCsv(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Failed to load ${path} (${response.status})`);
  }
  return parseCsv(await response.text());
}

async function init() {
  try {
    const [studentsRaw, classesRaw, subjectsRaw, subjectMarksRaw] = await Promise.all([
      fetchCsv(DATA_FILES.students),
      fetchCsv(DATA_FILES.classes),
      fetchCsv(DATA_FILES.subjects),
      fetchCsv(DATA_FILES.subjectMarks),
    ]);

    state.students = studentsRaw.map(normalizeStudent);
    state.classes = classesRaw.map(normalizeClassKpi);
    state.subjects = subjectsRaw;
    state.subjectMarks = subjectMarksRaw.map(normalizeSubjectMark);

    state.selectedClasses = new Set(state.students.map((s) => s.class_name));
    state.selectedStudentIds = new Set(state.students.map((s) => s.student_id));

    bindEvents();
    renderClassFilters();
    renderStudentChecklist();
    renderDashboard();
  } catch (err) {
    const banner = document.getElementById("errorBanner");
    banner.textContent = `Unable to load dashboard datasets: ${err.message}`;
    banner.classList.remove("hidden");
  }
}

init();
