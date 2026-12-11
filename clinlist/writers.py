"""
--------------------------------------------------------------------------------
Program    : writers.py
Project    : clinical-listings-python (study CLP-101, simulated)
Author     : Nishanth
Purpose    : Write listings to one Excel workbook + one PDF per listing.
Input      : Listing objects from listings.py
Output     : output/CLP-101_listings.xlsx, output/pdf/*.pdf
Notes      : This is basically my PROC REPORT + ODS part.
--------------------------------------------------------------------------------
Modification history
  Date        By         Change
  11DEC2026   Nishanth   Initial version
--------------------------------------------------------------------------------
"""

from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .simulate import STUDYID

PROGRAM = "run_all.py"
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
HEAD_FONT = Font(bold=True, color="FFFFFF")
THIN = Side(style="thin", color="BFBFBF")


def _run_stamp():
    return datetime.now().strftime("%d%b%Y %H:%M").upper()


def _cell(v):
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return ""
    return v


# --------------------------------------------------------------------------- Excel
def write_excel(listings, path):
    stamp = _run_stamp()
    wb = Workbook()
    toc = wb.active
    toc.title = "Index"
    toc.append([f"{STUDYID} - Clinical Data Listings"])
    toc["A1"].font = Font(bold=True, size=13)
    toc.append([f"Run date: {stamp}   Program: {PROGRAM}"])
    toc.append([])
    toc.append(["Listing", "Title", "Population", "Records", "Sheet"])
    for c in toc[4]:
        c.font, c.fill = HEAD_FONT, HEAD_FILL

    for lst in listings:
        ws = wb.create_sheet(lst.sheet_name)
        r = toc.max_row + 1
        toc.append([lst.number, lst.title, lst.population, len(lst.df), lst.sheet_name])
        toc.cell(r, 5).hyperlink = f"#'{lst.sheet_name}'!A1"
        toc.cell(r, 5).font = Font(color="0563C1", underline="single")

        ncol = len(lst.df.columns)
        ws.append([STUDYID])
        ws.append([f"Listing {lst.number}: {lst.title}"])
        ws.append([f"Population: {lst.population}"])
        ws.append([])
        ws["A1"].font = Font(bold=True)
        ws["A2"].font = Font(bold=True, size=12)
        hdr_row = 5
        ws.append(list(lst.df.columns))
        for c in ws[hdr_row]:
            c.font, c.fill = HEAD_FONT, HEAD_FILL
            c.alignment = Alignment(wrap_text=True, vertical="center")
            c.border = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)

        if lst.df.empty:
            ws.append(["No records meet the criteria for this listing."])
        for row in lst.df.itertuples(index=False):
            ws.append([_cell(v) for v in row])
            for c in ws[ws.max_row]:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                c.border = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)

        ws.append([])
        for f in lst.footnotes:
            ws.append([f"Note: {f}"])
        ws.append([f"Program: {PROGRAM}   Run date: {stamp}"])

        for i, col in enumerate(lst.df.columns, start=1):
            longest = max([len(str(col)) * 0.6] + [len(str(x).split("\n")[0]) for x in lst.df[col].head(500)])
            ws.column_dimensions[get_column_letter(i)].width = min(max(10, longest + 2), 60)
        ws.freeze_panes = ws.cell(hdr_row + 1, 3)
        if not lst.df.empty:
            ws.auto_filter.ref = f"A{hdr_row}:{get_column_letter(ncol)}{hdr_row + len(lst.df)}"

    for col, w in zip("ABCDE", (12, 55, 24, 10, 14)):
        toc.column_dimensions[col].width = w
    wb.save(path)


# --------------------------------------------------------------------------- PDF
_BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=7, leading=8.5)
_HEAD = ParagraphStyle("head", parent=_BODY, fontName="Helvetica-Bold", textColor=colors.white)
_TITLE = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=10, leading=13, alignment=1)
_SMALL = ParagraphStyle("small", fontName="Helvetica", fontSize=7, leading=9)


def _p(text, style):
    return Paragraph(str(text).replace("&", "&amp;").replace("<", "&lt;").replace("\n", "<br/>"), style)


def _suppress_repeats(df, cols):
    # blank arm/subject when same as row above, like GROUP/ORDER cols in PROC REPORT
    out = df.copy().astype(object)
    cols = [c for c in cols if c in out.columns]
    if out.empty or not cols:
        return out
    key = out[cols].astype(str).agg("|".join, axis=1)
    same_subj = key.eq(key.shift())
    same_arm = out[cols[0]].astype(str).eq(out[cols[0]].astype(str).shift())
    out.loc[same_subj, cols] = ""
    out.loc[same_arm & ~same_subj, cols[0]] = ""
    return out


def write_pdf(lst, path, stamp=None):
    stamp = stamp or _run_stamp()
    page_w, page_h = landscape(A4)
    margin = 12 * mm
    avail = page_w - 2 * margin
    footer_lines = [f"Note: {f}" for f in lst.footnotes]
    bottom = 14 * mm + 9 * len(footer_lines)

    cols = list(lst.df.columns)
    rel = [lst.widths.get(c, 1.0) for c in cols]
    col_w = [avail * r / sum(rel) for r in rel]
    body = _suppress_repeats(lst.df, lst.group_cols)

    def make_story():
        data = [[_p(c, _HEAD) for c in cols]]
        if body.empty:
            data.append([_p("No records meet the criteria for this listing.", _BODY)] + [""] * (len(cols) - 1))
        for row in body.itertuples(index=False):
            data.append([_p(_cell(v), _BODY) for v in row])
        style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3864")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]
        if body.empty:
            style.append(("SPAN", (0, 1), (-1, 1)))
        else:  # light rule where a new subject starts
            for i, v in enumerate(body[cols[1]], start=1):
                if v != "" and i > 1:
                    style.append(("LINEABOVE", (0, i), (-1, i), 0.3, colors.HexColor("#BFBFBF")))
        tbl = Table(data, colWidths=col_w, repeatRows=1)
        tbl.setStyle(TableStyle(style))
        return [_p(f"Listing {lst.number}", _TITLE), _p(lst.title, _TITLE),
                _p(f"Population: {lst.population}", _TITLE), Spacer(1, 4 * mm), tbl]

    def decorate(total):
        def on_page(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.drawString(margin, page_h - 9 * mm, STUDYID)
            canvas.drawRightString(page_w - margin, page_h - 9 * mm, f"Page {doc.page} of {total}")
            y = 9 * mm + 9 * len(footer_lines)
            for line in footer_lines:
                canvas.drawString(margin, y, line)
                y -= 9
            canvas.drawString(margin, 7 * mm, f"Program: {PROGRAM}")
            canvas.drawRightString(page_w - margin, 7 * mm, f"Run date: {stamp}")
            canvas.restoreState()
        return on_page

    def build(total):
        doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=margin, rightMargin=margin,
                                topMargin=14 * mm, bottomMargin=bottom,
                                title=f"Listing {lst.number} {lst.title}", author=PROGRAM)
        cb = decorate(total)
        doc.build(make_story(), onFirstPage=cb, onLaterPages=cb)
        return doc.page

    # two passes: the first one counts pages so the header can say "Page x of y"
    build(build("?"))


def write_all(listings, out_dir):
    out_dir = Path(out_dir)
    pdf_dir = out_dir / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    stamp = _run_stamp()
    write_excel(listings, out_dir / f"{STUDYID}_listings.xlsx")
    for lst in listings:
        write_pdf(lst, pdf_dir / f"l_{lst.number.replace('.', '_')}.pdf", stamp)
