import io
import os
import unicodedata
from django.db.models import Avg, Count, Q
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.academics.models import Enrollment, LecturerProfile, Major, StudentProfile, Subject
from apps.accounts.models import User
from apps.grading.models import Grade


def get_dashboard_metrics():
    total_students = StudentProfile.objects.count()
    active_students = StudentProfile.objects.filter(is_active=True).count()
    total_lecturers = LecturerProfile.objects.count()
    active_lecturers = LecturerProfile.objects.filter(is_active=True).count()
    total_subjects = Subject.objects.count()
    locked_subjects = Subject.objects.filter(is_grade_locked=True).count()
    total_majors = Major.objects.filter(is_active=True).count()

    total_accounts = User.objects.count()
    active_accounts = User.objects.filter(is_active=True).count()
    locked_accounts = total_accounts - active_accounts
    admin_accounts = User.objects.filter(role=User.Role.ADMIN).count()
    lecturer_accounts = User.objects.filter(role=User.Role.LECTURER).count()
    student_accounts = User.objects.filter(role=User.Role.STUDENT).count()

    graded_qs = Grade.objects.filter(final_score__isnull=False)
    total_graded = graded_qs.count()
    passed_count = graded_qs.filter(is_passed=True).count()
    avg_score_val = graded_qs.aggregate(avg=Avg("final_score"))["avg"]
    avg_score = round(float(avg_score_val), 2) if avg_score_val is not None else 0.0
    pass_rate = round((passed_count / total_graded) * 100, 1) if total_graded > 0 else 0.0

    subject_stats = []
    for subj in Subject.objects.select_related("major", "lecturer").order_by("code")[:10]:
        enrolled_count = subj.enrollments.count()
        s_grades = Grade.objects.filter(enrollment__subject=subj, final_score__isnull=False)
        s_total = s_grades.count()
        s_passed = s_grades.filter(is_passed=True).count()
        s_avg = s_grades.aggregate(avg=Avg("final_score"))["avg"]
        subject_stats.append(
            {
                "id": subj.id,
                "code": subj.code,
                "name": subj.name,
                "major_name": subj.major.name,
                "lecturer_name": subj.lecturer.full_name if subj.lecturer else None,
                "credits": subj.credits,
                "enrolled_count": enrolled_count,
                "graded_count": s_total,
                "avg_score": round(float(s_avg), 2) if s_avg is not None else None,
                "pass_rate": round((s_passed / s_total) * 100, 1) if s_total > 0 else None,
                "is_grade_locked": subj.is_grade_locked,
            }
        )

    major_stats = list(
        Major.objects.filter(is_active=True)
        .annotate(
            student_count=Count("students", filter=Q(students__is_active=True), distinct=True),
            subject_count=Count("subjects", distinct=True),
        )
        .values("id", "code", "name", "student_count", "subject_count")
        .order_by("code")
    )

    return {
        "kpis": {
            "total_students": total_students,
            "active_students": active_students,
            "total_lecturers": total_lecturers,
            "active_lecturers": active_lecturers,
            "total_subjects": total_subjects,
            "locked_subjects": locked_subjects,
            "open_subjects": total_subjects - locked_subjects,
            "total_majors": total_majors,
            "total_accounts": total_accounts,
            "active_accounts": active_accounts,
            "locked_accounts": locked_accounts,
            "admin_accounts": admin_accounts,
            "lecturer_accounts": lecturer_accounts,
            "student_accounts": student_accounts,
            "total_graded": total_graded,
            "passed_count": passed_count,
            "avg_score": avg_score,
            "pass_rate": pass_rate,
        },
        "subject_stats": subject_stats,
        "major_stats": major_stats,
    }


def get_subject_analytics(subject_id: int):
    """Thống kê chi tiết cho một môn học (sĩ số, điểm TB, tỷ lệ đạt/trượt, phổ điểm)."""
    report = get_report_data(subject_id=subject_id)
    rows = report["rows"]
    summary = report["summary"]

    letters = ["A", "B+", "B", "C+", "C", "D+", "D", "F"]
    counts = {letter: 0 for letter in letters}
    for r in rows:
        lg = r.get("letter_grade")
        if lg in counts:
            counts[lg] += 1
        elif lg:
            counts[lg] = counts.get(lg, 0) + 1

    graded_total = summary["graded_total"]
    distribution = [
        {
            "letter": letter,
            "count": count,
            "percent": round((count / graded_total) * 100, 1) if graded_total > 0 else 0.0,
        }
        for letter, count in counts.items()
    ]
    return {
        "summary": summary,
        "distribution": distribution,
        "rows": rows,
    }


def get_report_data(subject_id=None, student_id=None, search=""):
    qs = (
        Enrollment.objects.select_related("student", "student__major", "subject", "grade")
        .order_by("subject__code", "student__student_code")
    )
    if subject_id:
        qs = qs.filter(subject_id=subject_id)
    if student_id:
        qs = qs.filter(student_id=student_id)
    if search:
        qs = qs.filter(
            Q(student__student_code__icontains=search)
            | Q(student__full_name__icontains=search)
            | Q(subject__code__icontains=search)
            | Q(subject__name__icontains=search)
        )

    rows = []
    final_scores = []
    passed_count = 0
    failed_count = 0

    for enr in qs:
        grade = getattr(enr, "grade", None)
        has_final = bool(grade and grade.final_score is not None)
        if has_final:
            score_val = float(grade.final_score)
            final_scores.append(score_val)
            if grade.is_passed:
                passed_count += 1
            else:
                failed_count += 1

        rows.append(
            {
                "student_code": enr.student.student_code,
                "student_name": enr.student.full_name,
                "major_name": enr.student.major.name,
                "subject_code": enr.subject.code,
                "subject_name": enr.subject.name,
                "credits": enr.subject.credits,
                "process_score": float(grade.process_score) if grade and grade.process_score is not None else None,
                "exam_score": float(grade.exam_score) if grade and grade.exam_score is not None else None,
                "final_score": float(grade.final_score) if has_final else None,
                "letter_grade": grade.letter_grade if has_final else "",
                "gpa_4": float(grade.gpa_4) if grade and grade.gpa_4 is not None else None,
                "is_passed": grade.is_passed if has_final else None,
            }
        )

    graded_total = len(final_scores)
    avg_score = round(sum(final_scores) / graded_total, 2) if graded_total > 0 else 0.0
    pass_rate = round((passed_count / graded_total) * 100, 1) if graded_total > 0 else 0.0
    fail_rate = round((failed_count / graded_total) * 100, 1) if graded_total > 0 else 0.0

    return {
        "summary": {
            "total_enrollments": len(rows),
            "graded_total": graded_total,
            "average_score": avg_score,
            "passed_count": passed_count,
            "failed_count": failed_count,
            "pass_rate": pass_rate,
            "fail_rate": fail_rate,
        },
        "rows": rows,
    }


def export_report_excel(report_data, title="BÁO CÁO KẾT QUẢ HỌC TẬP") -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "BaoCaoDiem"

    ws.merge_cells("A1:K1")
    ws["A1"] = title
    ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    summary = report_data["summary"]
    ws.merge_cells("A2:K2")
    ws["A2"] = (
        f"Tổng đã chấm: {summary['graded_total']} | "
        f"Điểm trung bình: {summary['average_score']} | "
        f"Tỷ lệ đạt: {summary['pass_rate']}% ({summary['passed_count']} Đạt / {summary['failed_count']} Trượt)"
    )
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="334155")
    ws["A2"].alignment = Alignment(horizontal="center")

    headers = [
        "STT",
        "Mã SV",
        "Họ và tên",
        "Ngành học",
        "Mã môn",
        "Tên môn học",
        "Tín chỉ",
        "Điểm quá trình",
        "Điểm thi",
        "Điểm tổng kết",
        "Điểm chữ",
        "Kết quả",
    ]
    ws.unmerge_cells("A1:K1")
    ws.unmerge_cells("A2:K2")
    ws.merge_cells("A1:L1")
    ws.merge_cells("A2:L2")

    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    ws.append([])
    ws.append(headers)
    header_row = 4
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=header_row, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[header_row].height = 24

    for idx, row in enumerate(report_data["rows"], start=1):
        result_text = "Đạt" if row["is_passed"] is True else ("Trượt" if row["is_passed"] is False else "Chưa có điểm")
        values = [
            idx,
            row["student_code"],
            row["student_name"],
            row["major_name"],
            row["subject_code"],
            row["subject_name"],
            row["credits"],
            row["process_score"] if row["process_score"] is not None else "",
            row["exam_score"] if row["exam_score"] is not None else "",
            row["final_score"] if row["final_score"] is not None else "",
            row["letter_grade"] or "",
            result_text,
        ]
        ws.append(values)
        current_row = header_row + idx
        for col_idx in range(1, len(headers) + 1):
            c = ws.cell(row=current_row, column=col_idx)
            c.border = thin_border
            c.alignment = Alignment(
                horizontal="left" if col_idx in (3, 4, 6) else "center",
                vertical="center",
            )

    widths = [6, 14, 24, 24, 12, 28, 10, 15, 12, 15, 12, 14]
    for i, w in enumerate(widths, start=1):
        col_letter = ws.cell(row=header_row, column=i).column_letter
        ws.column_dimensions[col_letter].width = w

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def _register_unicode_font():
    font_candidates = [
        ("CustomUnicode", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        ("CustomUnicode", r"C:\Windows\Fonts\tahoma.ttf", r"C:\Windows\Fonts\tahomabd.ttf"),
        ("CustomUnicode", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for name, regular_path, bold_path in font_candidates:
        if os.path.exists(regular_path):
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, regular_path))
            bold_name = f"{name}-Bold"
            if os.path.exists(bold_path) and bold_name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(bold_name, bold_path))
                return name, bold_name
            return name, name
    return "Helvetica", "Helvetica-Bold"


def _safe_text(text: str, use_ascii_fallback: bool) -> str:
    if not use_ascii_fallback:
        return text
    normalized = unicodedata.normalize("NFKD", str(text))
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).replace("đ", "d").replace("Đ", "D")


def export_report_pdf(report_data, title="BÁO CÁO KẾT QUẢ HỌC TẬP") -> io.BytesIO:
    buffer = io.BytesIO()
    font_regular, font_bold = _register_unicode_font()
    ascii_fallback = font_regular == "Helvetica"

    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=24,
        leftMargin=24,
        topMargin=24,
        bottomMargin=24,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName=font_bold,
        fontSize=15,
        textColor=colors.HexColor("#1E3A8A"),
        alignment=1,
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "ReportSub",
        parent=styles["Normal"],
        fontName=font_regular,
        fontSize=10,
        textColor=colors.HexColor("#334155"),
        alignment=1,
        spaceAfter=14,
    )

    summary = report_data["summary"]
    subtitle = (
        f"Đã chấm: {summary['graded_total']} | Điểm TB: {summary['average_score']} | "
        f"Tỷ lệ đạt: {summary['pass_rate']}% ({summary['passed_count']} Đạt / {summary['failed_count']} Trượt)"
    )

    elements = [
        Paragraph(_safe_text(title, ascii_fallback), title_style),
        Paragraph(_safe_text(subtitle, ascii_fallback), sub_style),
    ]

    table_headers = [
        "STT",
        "Mã SV",
        "Họ và tên",
        "Mã môn",
        "Tên môn học",
        "TC",
        "Quá trình",
        "Điểm thi",
        "Tổng kết",
        "Chữ",
        "Kết quả",
    ]
    data = [[_safe_text(h, ascii_fallback) for h in table_headers]]
    for idx, r in enumerate(report_data["rows"], start=1):
        res_text = "Đạt" if r["is_passed"] is True else ("Trượt" if r["is_passed"] is False else "-")
        data.append(
            [
                str(idx),
                _safe_text(r["student_code"], ascii_fallback),
                _safe_text(r["student_name"], ascii_fallback),
                _safe_text(r["subject_code"], ascii_fallback),
                _safe_text(r["subject_name"], ascii_fallback),
                str(r["credits"]),
                str(r["process_score"]) if r["process_score"] is not None else "-",
                str(r["exam_score"]) if r["exam_score"] is not None else "-",
                str(r["final_score"]) if r["final_score"] is not None else "-",
                r["letter_grade"] or "-",
                _safe_text(res_text, ascii_fallback),
            ]
        )

    col_widths = [32, 68, 130, 58, 155, 28, 55, 55, 55, 38, 60]
    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), font_bold),
                ("FONTNAME", (0, 1), (-1, -1), font_regular),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("ALIGN", (2, 1), (2, -1), "LEFT"),
                ("ALIGN", (4, 1), (4, -1), "LEFT"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 12))
    doc.build(elements)
    buffer.seek(0)
    return buffer


def export_roster_excel(subject: Subject) -> io.BytesIO:
    """Xuất danh sách sinh viên tham gia môn học ra Excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "DanhSachSinhVien"

    ws.merge_cells("A1:F1")
    ws["A1"] = f"DANH SÁCH SINH VIÊN MÔN HỌC: [{subject.code}] {subject.name}"
    ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    lecturer_name = subject.lecturer.full_name if subject.lecturer else "Chưa phân công"
    ws.merge_cells("A2:F2")
    ws["A2"] = f"Ngành: {subject.major.name} | Số tín chỉ: {subject.credits} | Giảng viên: {lecturer_name}"
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="334155")
    ws["A2"].alignment = Alignment(horizontal="center")

    headers = ["STT", "Mã sinh viên", "Họ và tên", "Ngành học", "Email", "Số điện thoại"]
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    ws.append([])
    ws.append(headers)
    header_row = 4
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=header_row, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[header_row].height = 24

    enrollments = subject.enrollments.select_related("student", "student__major").order_by("student__student_code")
    for idx, enr in enumerate(enrollments, start=1):
        st = enr.student
        ws.append([idx, st.student_code, st.full_name, st.major.name, st.email or "", st.phone or ""])
        current_row = header_row + idx
        for col_idx in range(1, len(headers) + 1):
            c = ws.cell(row=current_row, column=col_idx)
            c.border = thin_border
            c.alignment = Alignment(horizontal="left" if col_idx in (3, 4, 5) else "center", vertical="center")

    widths = [6, 16, 26, 26, 28, 16]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=header_row, column=i).column_letter].width = w

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def export_roster_pdf(subject: Subject) -> io.BytesIO:
    """Xuất danh sách sinh viên tham gia môn học ra PDF."""
    buffer = io.BytesIO()
    font_regular, font_bold = _register_unicode_font()
    ascii_fallback = font_regular == "Helvetica"

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=24,
        leftMargin=24,
        topMargin=24,
        bottomMargin=24,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "RosterTitle",
        parent=styles["Heading1"],
        fontName=font_bold,
        fontSize=14,
        textColor=colors.HexColor("#1E3A8A"),
        alignment=1,
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "RosterSub",
        parent=styles["Normal"],
        fontName=font_regular,
        fontSize=10,
        textColor=colors.HexColor("#334155"),
        alignment=1,
        spaceAfter=14,
    )

    lecturer_name = subject.lecturer.full_name if subject.lecturer else "Chưa phân công"
    title = f"DANH SÁCH SINH VIÊN MÔN HỌC: [{subject.code}] {subject.name}"
    subtitle = f"Ngành: {subject.major.name} | Tín chỉ: {subject.credits} | Giảng viên: {lecturer_name}"

    elements = [
        Paragraph(_safe_text(title, ascii_fallback), title_style),
        Paragraph(_safe_text(subtitle, ascii_fallback), sub_style),
    ]

    headers = ["STT", "Mã SV", "Họ và tên", "Ngành học", "Email", "SĐT"]
    data = [[_safe_text(h, ascii_fallback) for h in headers]]
    enrollments = subject.enrollments.select_related("student", "student__major").order_by("student__student_code")
    for idx, enr in enumerate(enrollments, start=1):
        st = enr.student
        data.append(
            [
                str(idx),
                _safe_text(st.student_code, ascii_fallback),
                _safe_text(st.full_name, ascii_fallback),
                _safe_text(st.major.name, ascii_fallback),
                _safe_text(st.email or "-", ascii_fallback),
                _safe_text(st.phone or "-", ascii_fallback),
            ]
        )

    table = Table(data, colWidths=[32, 72, 130, 120, 125, 72], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), font_bold),
                ("FONTNAME", (0, 1), (-1, -1), font_regular),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("ALIGN", (2, 1), (4, -1), "LEFT"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 12))
    doc.build(elements)
    buffer.seek(0)
    return buffer
