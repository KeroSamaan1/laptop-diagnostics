"""
PDF report generator.

Takes the list of result dicts produced by the test modules and
builds a single-page condition report: an overall letter grade,
a per-component status table, and the detail notes underneath.
"""

from datetime import datetime

from fpdf import FPDF

# fpdf2's built-in fonts (Helvetica, etc.) only support Latin-1 characters.
# Smart punctuation from notes/strings gets swapped for plain ASCII so a
# stray em dash or curly quote never crashes report generation.
_CHAR_REPLACEMENTS = {
    "\u2014": "-",   # em dash
    "\u2013": "-",   # en dash
    "\u2018": "'",   # left single quote
    "\u2019": "'",   # right single quote
    "\u201c": '"',   # left double quote
    "\u201d": '"',   # right double quote
    "\u2026": "...",  # ellipsis
}


def _sanitize(text):
    """Replace characters outside fpdf2's default Latin-1 font support."""
    text = str(text)
    for bad, good in _CHAR_REPLACEMENTS.items():
        text = text.replace(bad, good)
    return text.encode("latin-1", errors="replace").decode("latin-1")

STATUS_COLORS = {
    "ok": (39, 80, 10),       # dark green text
    "warning": (133, 79, 11),  # dark amber text
    "fail": (121, 31, 31),     # dark red text
}

STATUS_FILLS = {
    "ok": (234, 243, 222),
    "warning": (250, 238, 218),
    "fail": (252, 235, 235),
}

# Worst-case status across all components maps to an overall letter grade.
GRADE_BY_STATUS = {
    "ok": "A",
    "warning": "B",
    "fail": "D",
}


def _overall_grade(results):
    """Grade is driven by the single worst status among all components."""
    statuses = [r["status"] for r in results]

    if "fail" in statuses:
        fail_count = statuses.count("fail")
        return "F" if fail_count > 1 else "D"
    if "warning" in statuses:
        return "B"
    return "A"


def _flatten_data(data, prefix=""):
    """Turn a (possibly nested) data dict into flat 'key: value' lines for printing."""
    lines = []
    for key, val in data.items():
        label = key.replace("_", " ")
        if isinstance(val, dict):
            lines.extend(_flatten_data(val, prefix=f"{label} - "))
        elif isinstance(val, list):
            if val and isinstance(val[0], dict):
                for i, item in enumerate(val):
                    lines.extend(_flatten_data(item, prefix=f"{label} [{i}] - "))
            else:
                lines.append(f"{prefix}{label}: {', '.join(str(v) for v in val)}")
        else:
            lines.append(f"{prefix}{label}: {val}")
    return lines


class ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 10, "Laptop Diagnostic Report", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, datetime.now().strftime("%Y-%m-%d %H:%M"), new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(4)


def generate(results, output_path="diagnostic-report.pdf", system_label=None):
    """
    Build the PDF report.

    results: list of result dicts, each shaped like
        {"name": str, "status": "ok"|"warning"|"fail", "data": dict, "notes": list[str]}
    output_path: where to save the PDF
    system_label: optional string (e.g. model name) shown under the title
    """
    pdf = ReportPDF()
    pdf.add_page()

    if system_label:
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 8, _sanitize(system_label), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    grade = _overall_grade(results)
    pdf.set_font("Helvetica", "B", 28)
    pdf.cell(0, 16, f"Overall grade: {grade}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 11)
    col_widths = [50, 30, 110]
    headers = ["Component", "Status", "Summary"]
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 8, h, border=1)
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    for r in results:
        status = r["status"]
        fill = STATUS_FILLS.get(status, (255, 255, 255))
        text_color = STATUS_COLORS.get(status, (0, 0, 0))

        pdf.set_fill_color(*fill)
        pdf.set_text_color(*text_color)

        summary = r["notes"][0] if r["notes"] else ""
        summary = _sanitize(summary)
        if len(summary) > 60:
            summary = summary[:57] + "..."

        pdf.cell(col_widths[0], 8, _sanitize(r["name"]), border=1, fill=True)
        pdf.cell(col_widths[1], 8, status.upper(), border=1, fill=True)
        pdf.cell(col_widths[2], 8, summary, border=1, fill=True)
        pdf.ln()

    pdf.set_text_color(0, 0, 0)
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Details", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    for r in results:
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, _sanitize(r["name"]), new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9)
        for note in r["notes"]:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(0, 5, _sanitize(f"  - {note}"))

        for line in _flatten_data(r["data"]):
            pdf.set_text_color(90, 90, 90)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(0, 5, _sanitize(f"    {line}"))
            pdf.set_text_color(0, 0, 0)

        pdf.ln(2)

    pdf.output(output_path)
    return output_path
