"""Investigation report PDF — best of both generators.

From Repo A: applicant information table, styled headers, decision block.
From Repo B: risk category breakdown, per-document SHA-256 fingerprints.
New in v2: trust graph embedded, evidence column in findings table,
timestamped filenames (Repo A overwrote a single shared file — a race
condition and an audit-trail violation for a banking tool).
"""

import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

REPORT_DIR = "reports"

_HEADER = colors.HexColor("#1e3a8a")
_LIGHT = colors.HexColor("#eef2ff")

_SEV_COLOR = {"high": colors.HexColor("#dc2626"),
              "medium": colors.HexColor("#d97706"),
              "low": colors.HexColor("#2563eb"),
              "success": colors.HexColor("#16a34a")}


def _table(data, widths=None, header=True):
    t = Table(data, colWidths=widths)
    style = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
             ("FONTSIZE", (0, 0), (-1, -1), 9),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
             ("TOPPADDING", (0, 0), (-1, -1), 6)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), _HEADER),
                  ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        style.append(("ROWBACKGROUNDS", (0, 1), (-1, -1),
                      [colors.white, _LIGHT]))
    t.setStyle(TableStyle(style))
    return t


def generate_pdf_report(analysis: dict, graph_path: str = None) -> str:
    os.makedirs(REPORT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(REPORT_DIR, f"TruthLens_Report_{stamp}.pdf")

    styles = getSampleStyleSheet()
    styles["Title"].alignment = TA_CENTER
    body = styles["BodyText"]
    heading = styles["Heading2"]

    fraud = analysis["fraud"]
    shadow = analysis["shadow"]
    synthetic = analysis["synthetic"]
    documents = analysis["documents"]
    applicant = analysis["applicant"]
    metadata_results = analysis["metadata"]

    story = [
        Paragraph("TruthLens AI", styles["Title"]),
        Paragraph("Cross-Document Fraud Investigation Report", heading),
        Paragraph(f"Generated {datetime.now():%d %B %Y, %I:%M %p}", body),
        Spacer(1, 14),
    ]

    # Executive summary
    story.append(Paragraph("Executive Summary", heading))
    story.append(_table([
        ["Fraud Score", f"{fraud['fraudScore']} / 100",
         "Risk Level", fraud["risk"]],
        ["Decision", fraud["decision"],
         "Analysis Confidence", f"{fraud['aiConfidence']}%"],
        ["Shadow Credit Score", f"{shadow['shadow_score']} / 900",
         "Credit Tier", shadow["tier"]],
        ["Synthetic Borrower Probability", f"{synthetic['probability']}%",
         "Synthetic Risk", synthetic["risk_label"]],
    ], widths=[4.6 * cm, 3.4 * cm, 4.6 * cm, 3.4 * cm], header=False))
    story.append(Spacer(1, 14))

    # Applicant information (Repo A)
    if applicant:
        story.append(Paragraph("Reconstructed Applicant Profile", heading))
        rows = [["Field", "Value"]]
        for key, value in applicant.items():
            rows.append([key, str(value)])
        story.append(_table(rows, widths=[5 * cm, 11 * cm]))
        story.append(Spacer(1, 14))

    # Documents
    story.append(Paragraph("Documents Analysed", heading))
    rows = [["Document Type", "Filename", "Extraction"]]
    for doc in documents:
        rows.append([doc["documentType"], doc["filename"],
                     doc["extraction"]["confidence"]["level"]])
    story.append(_table(rows, widths=[5 * cm, 8 * cm, 3 * cm]))
    story.append(Spacer(1, 14))

    # Findings
    story.append(Paragraph("Findings & Evidence Trail", heading))
    for f in fraud["findings"]:
        color = _SEV_COLOR.get(f["severity"], colors.black).hexval()[2:]
        story.append(Paragraph(
            f"<font color='#{color}'><b>[{f['severity'].upper()}]</b>"
            f"</font> <b>{f['title']}</b> (+{f['points']} pts)<br/>"
            f"{f['description']}", body))
        story.append(Spacer(1, 4))
    story.append(Spacer(1, 10))

    # Risk breakdown (Repo B)
    story.append(Paragraph("Risk Category Breakdown", heading))
    rows = [["Category", "Score"]]
    for cat, score in fraud["riskBreakdown"].items():
        rows.append([cat, str(score)])
    story.append(_table(rows, widths=[8 * cm, 4 * cm]))
    story.append(Spacer(1, 14))

    # Trust graph (new: embedded in the report)
    if graph_path and os.path.exists(graph_path):
        story.append(Paragraph("Applicant Trust Graph", heading))
        story.append(Image(graph_path, width=16 * cm, height=8.6 * cm))
        story.append(Spacer(1, 14))

    # Fingerprints (Repo B)
    story.append(Paragraph("Document Fingerprints (SHA-256)", heading))
    for doc_name, meta in metadata_results.items():
        story.append(Paragraph(f"<b>{doc_name}</b>", body))
        story.append(Paragraph(meta["sha256"], body))
        for warning in meta.get("warnings", []):
            story.append(Paragraph(f"⚠ {warning}", body))
        story.append(Spacer(1, 6))

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "<b>Generated by TruthLens AI v2.0 — "
        "SuRaksha Cyber Hackathon 2.0</b>", body))

    SimpleDocTemplate(path, pagesize=A4).build(story)
    return path
