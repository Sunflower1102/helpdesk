from __future__ import annotations  # Python 3.9

import io
import os
from datetime import datetime
from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ..models import fmt_dt
from .sla import get_sla_info


def build_excel_report(tickets, summary: dict, days_label: str) -> bytes:
    wb = Workbook()

    # Sheet 1: Executive Summary
    ws_sum = wb.active
    ws_sum.title = "Tổng quan KPI"
    navy_fill = PatternFill("solid", fgColor="0F2438")
    sub_fill = PatternFill("solid", fgColor="E6F4F7")
    white_bold = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Segoe UI", size=14, bold=True, color="0F2438")
    bold_font = Font(name="Segoe UI", size=10, bold=True, color="1E293B")
    reg_font = Font(name="Segoe UI", size=10, color="1E293B")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws_sum["A1"] = "BÁO CÁO TỔNG QUAN IT HELPDESK – CÔNG TY MINH PHÁT"
    ws_sum["A1"].font = title_font
    ws_sum["A2"] = f"Phạm vi thời gian: {days_label} · Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    ws_sum["A2"].font = Font(name="Segoe UI", size=9, italic=True, color="64748B")

    ws_sum.append([])
    ws_sum.append(["Chỉ số KPI", "Giá trị"])
    for col in range(1, 3):
        cell = ws_sum.cell(row=4, column=col)
        cell.fill = navy_fill
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="left", vertical="center")

    kpis = [
        ("Tổng số phiếu", summary["total"]),
        ("Phiếu đang mở", summary["open_count"]),
        ("Phiếu chưa phân công", summary["unassigned_count"]),
        ("Phiếu quá hạn SLA", summary["breached_count"]),
        ("Tỷ lệ hoàn tất (%)", f"{summary['completion_rate']}%"),
        ("Tỷ lệ đạt SLA (%)", f"{summary['sla_rate']}%"),
        ("Thời gian xử lý trung bình (giờ)", summary["avg_hours"]),
        ("Điểm hài lòng CSAT trung bình", f"{summary['csat_avg']} / 5.0 ({summary['csat_count']} lượt)"),
    ]
    for idx, (k, v) in enumerate(kpis, start=5):
        c1, c2 = ws_sum.cell(row=idx, column=1, value=k), ws_sum.cell(row=idx, column=2, value=v)
        c1.font, c2.font = bold_font, reg_font
        c1.border = c2.border = border
        if idx % 2 == 1:
            c1.fill = c2.fill = sub_fill
    ws_sum.column_dimensions["A"].width = 36
    ws_sum.column_dimensions["B"].width = 28

    # Sheet 2: Tickets list
    ws = wb.create_sheet("Danh sách phiếu")
    headers = [
        "Mã phiếu", "Tiêu đề", "Danh mục", "Phòng ban", "Ưu tiên",
        "Trạng thái", "Tình trạng SLA", "Hạn SLA", "Người tạo",
        "Người xử lý", "Đánh giá CSAT", "Ngày tạo", "Cập nhật cuối", "Ghi chú khắc phục",
    ]
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = navy_fill
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="center", vertical="center")

    zebra_fill = PatternFill("solid", fgColor="F8FAFC")
    for r_idx, t in enumerate(tickets, start=2):
        sla = get_sla_info(t)
        row_vals = [
            t.ticket_code,
            t.title,
            t.category,
            t.department,
            t.priority,
            t.status,
            sla["label"],
            fmt_dt(t.sla_due_at) if t.sla_due_at else "",
            t.requester,
            t.assignee or "Chưa phân công",
            f"{t.csat_score}/5" if t.csat_score else "",
            fmt_dt(t.created_at),
            fmt_dt(t.updated_at),
            t.resolution_note or "",
        ]
        ws.append(row_vals)
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.font = reg_font
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=(c_idx in (2, 14)))
            if r_idx % 2 == 0:
                cell.fill = zebra_fill

    widths = [12, 34, 22, 26, 10, 14, 18, 17, 20, 20, 14, 17, 17, 36]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _find_unicode_fonts() -> tuple[str | None, str | None]:
    candidates = [
        (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        # macOS – trước đây thiếu, PDF có thể lỗi font tiếng Việt trên máy Mac
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
    ]
    for reg, bold in candidates:
        if os.path.exists(reg):
            return reg, bold if os.path.exists(bold) else reg
    return None, None


def build_pdf_report(tickets, summary: dict, load_rows: list[dict], days_label: str) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    reg_font, bold_font = _find_unicode_fonts()
    if reg_font:
        pdf.add_font("UniFont", "", reg_font)
        pdf.add_font("UniFont", "B", bold_font)
        fam = "UniFont"
    else:
        fam = "Helvetica"

    # Header banner
    pdf.set_fill_color(15, 36, 56)
    pdf.rect(0, 0, 210, 28, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(fam, "B", 15)
    pdf.set_xy(12, 7)
    pdf.cell(0, 7, "BÁO CÁO VẬN HÀNH IT HELPDESK – MINH PHÁT", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(fam, "", 9)
    pdf.set_x(12)
    pdf.cell(
        0, 6,
        f"Phạm vi: {days_label}   |   Xuất lúc: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        new_x="LMARGIN", new_y="NEXT",
    )

    pdf.set_text_color(30, 41, 59)
    pdf.set_y(34)

    # KPI section
    pdf.set_font(fam, "B", 11)
    pdf.cell(0, 7, "1. Chỉ số tổng quan (KPI)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(fam, "", 9.5)

    kpi_pairs = [
        ("Tổng số phiếu", str(summary["total"]), "Đang mở / Chưa giao", f"{summary['open_count']} / {summary['unassigned_count']}"),
        ("Tỷ lệ hoàn tất", f"{summary['completion_rate']}%", "Tỷ lệ đạt SLA", f"{summary['sla_rate']}% ({summary['breached_count']} quá hạn)"),
        ("Thời gian xử lý TB", f"{summary['avg_hours']} giờ", "Điểm hài lòng CSAT", f"{summary['csat_avg']}/5.0 ({summary['csat_count']} lượt)"),
    ]
    for k1, v1, k2, v2 in kpi_pairs:
        pdf.set_fill_color(244, 247, 250)
        pdf.cell(44, 7, k1, border=1, fill=True)
        pdf.set_font(fam, "B", 9.5)
        pdf.cell(49, 7, v1, border=1)
        pdf.set_font(fam, "", 9.5)
        pdf.cell(44, 7, k2, border=1, fill=True)
        pdf.set_font(fam, "B", 9.5)
        pdf.cell(49, 7, v2, border=1, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(fam, "", 9.5)

    pdf.ln(5)
    pdf.set_font(fam, "B", 11)
    pdf.cell(0, 7, "2. Hiệu suất Kỹ thuật viên IT", new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(15, 36, 56)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(fam, "B", 9)
    pdf.cell(76, 7, "Kỹ thuật viên", border=1, fill=True)
    pdf.cell(35, 7, "Đang xử lý", border=1, fill=True, align="C")
    pdf.cell(35, 7, "Đã hoàn tất", border=1, fill=True, align="C")
    pdf.cell(40, 7, "Tỷ lệ xong", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(30, 41, 59)
    pdf.set_font(fam, "", 9)
    for r in load_rows:
        pdf.cell(76, 6.5, r["full_name"], border=1)
        pdf.cell(35, 6.5, str(r["doing"]), border=1, align="C")
        pdf.cell(35, 6.5, str(r["done"]), border=1, align="C")
        pdf.cell(40, 6.5, f"{r['rate']}%", border=1, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)
    pdf.set_font(fam, "B", 11)
    pdf.cell(0, 7, f"3. Danh sách phiếu gần đây (tối đa 25 phiếu / tổng {len(tickets)})", new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(15, 36, 56)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(fam, "B", 8.5)
    cols = [("Mã", 18), ("Tiêu đề", 68), ("Ưu tiên", 16), ("Trạng thái", 24), ("SLA", 28), ("Người xử lý", 32)]
    for title, w in cols:
        pdf.cell(w, 7, title, border=1, fill=True, align="C" if w < 30 else "L")
    pdf.ln()

    pdf.set_text_color(30, 41, 59)
    pdf.set_font(fam, "", 8.2)
    for t in tickets[:25]:
        sla = get_sla_info(t)
        short_title = (t.title[:38] + "…") if len(t.title) > 39 else t.title
        pdf.cell(18, 6.5, t.ticket_code or "", border=1, align="C")
        pdf.cell(68, 6.5, short_title, border=1)
        pdf.cell(16, 6.5, t.priority, border=1, align="C")
        pdf.cell(24, 6.5, t.status, border=1, align="C")
        pdf.cell(28, 6.5, sla["label"], border=1, align="C")
        pdf.cell(32, 6.5, (t.assignee or "Chưa giao")[:18], border=1, new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
