"""
Lead Report Builder
-------------------
Takes a leads CSV (from lead_scraper.py) and turns it into a
professional, formatted Excel report:
  - styled header, colored rows, clickable website links
  - an auto "Opportunity" column that flags qualified prospects
  - a summary sheet with the numbers a client cares about

Usage:
    python make_report.py leads_dentist_tunis.csv
"""

import csv
import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Colors
NAVY = "10233F"
BLUE = "0A9CA8"
LIGHT = "EAF6F7"
GREEN = "1E8E5A"
AMBER = "B8860B"
WHITE = "FFFFFF"

thin = Side(style="thin", color="DDDDDD")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)


def opportunity(row):
    """Turn raw data into a sales signal the client can act on."""
    has_site = bool(row.get("Website", "").strip())
    has_phone = bool(row.get("Phone", "").strip())
    if has_phone and not has_site:
        return "HOT — has phone, no website"
    if not has_site:
        return "Prospect — no website"
    if has_phone and has_site:
        return "Established"
    return "Partial info"


def load(csv_path):
    with open(csv_path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def build(csv_path):
    rows = load(csv_path)
    if not rows:
        print("  CSV is empty.")
        return

    wb = Workbook()

    # ---- Sheet 1: Leads ----
    ws = wb.active
    ws.title = "Leads"
    headers = ["#", "Name", "Category", "Address", "Phone", "Website", "Email", "Opportunity"]

    # header row
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.font = Font(bold=True, color=WHITE, size=11)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(horizontal="left", vertical="center")
        cell.border = BORDER
    ws.row_dimensions[1].height = 26

    # data rows
    for i, row in enumerate(rows, start=1):
        opp = opportunity(row)
        values = [
            i, row.get("Name", ""), row.get("Category", ""), row.get("Address", ""),
            row.get("Phone", ""), row.get("Website", ""), row.get("Email", ""), opp,
        ]
        r = i + 1
        for c, v in enumerate(values, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=(c in (4,)))
            if i % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=LIGHT)
        # clickable website
        site = row.get("Website", "").strip()
        if site:
            link = ws.cell(row=r, column=6)
            link.hyperlink = site
            link.font = Font(color=BLUE, underline="single")
        # color the opportunity cell
        opp_cell = ws.cell(row=r, column=8)
        if opp.startswith("HOT"):
            opp_cell.font = Font(bold=True, color=WHITE)
            opp_cell.fill = PatternFill("solid", fgColor=GREEN)
        elif opp.startswith("Prospect"):
            opp_cell.font = Font(bold=True, color=AMBER)

    # column widths
    widths = [5, 34, 16, 38, 20, 34, 26, 28]
    for c, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows)+1}"

    # ---- Sheet 2: Summary ----
    s = wb.create_sheet("Summary")
    total = len(rows)
    with_phone = sum(1 for r in rows if r.get("Phone", "").strip())
    with_site = sum(1 for r in rows if r.get("Website", "").strip())
    hot = sum(1 for r in rows if opportunity(r).startswith("HOT"))

    s["B2"] = "LEAD REPORT — SUMMARY"
    s["B2"].font = Font(bold=True, size=16, color=NAVY)
    stats = [
        ("Total leads", total),
        ("With phone number", with_phone),
        ("With website", with_site),
        ("HOT prospects (phone, no website)", hot),
    ]
    for i, (label, val) in enumerate(stats, start=4):
        s.cell(row=i, column=2, value=label).font = Font(size=12)
        c = s.cell(row=i, column=3, value=val)
        c.font = Font(bold=True, size=12, color=BLUE)
    s.column_dimensions["B"].width = 38
    s.column_dimensions["C"].width = 14
    s["B10"] = "Prepared with a custom Python tool. Data from public sources."
    s["B10"].font = Font(italic=True, color="888888", size=10)

    out = csv_path.rsplit(".", 1)[0] + "_REPORT.xlsx"
    wb.save(out)
    print(f"\n  Professional report saved: {out}")
    print(f"  {total} leads | {with_phone} with phone | {hot} HOT prospects flagged")
    print("  Open it — this is what you attach as your sample.\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("  Usage: python make_report.py <leads_file.csv>")
    else:
        build(sys.argv[1])
