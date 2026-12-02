#!/usr/bin/env python3
"""
Generate Shareable Team Instructions & Daily Plan PDF
=====================================================
Reads config/daily_schedule.yaml and generates:
  docs/Contineo_Team_Instructions_and_Daily_Plan.pdf

Usage:
  python scripts/generate_team_pdf.py
"""

import os
import yaml
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCHEDULE_PATH = os.path.join(REPO_ROOT, "config", "daily_schedule.yaml")
OUTPUT_PDF = os.path.join(REPO_ROOT, "docs", "Contineo_Team_Instructions_and_Daily_Plan.pdf")


def build_pdf():
    with open(SCHEDULE_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    doc = SimpleDocTemplate(
        OUTPUT_PDF,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle", parent=styles["Title"], fontSize=18, textColor=colors.HexColor("#1A237E"), spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        "DocSub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#455A64"), spaceAfter=10
    )
    h2_style = ParagraphStyle(
        "H2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#0D47A1"), spaceBefore=10, spaceAfter=5
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontSize=9, leading=13, spaceAfter=4
    )
    cell_style = ParagraphStyle(
        "Cell", parent=styles["Normal"], fontSize=8, leading=10.5
    )
    cell_bold = ParagraphStyle(
        "CellBold", parent=styles["Normal"], fontSize=8, leading=10.5, fontName="Helvetica-Bold"
    )
    code_style = ParagraphStyle(
        "CodeBlock", parent=styles["Code"], fontSize=8, leading=11,
        backColor=colors.HexColor("#F5F7FA"), leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=8
    )

    story = []

    # Header
    story.append(Paragraph("Contineo AI Classroom Attendance — Team Guide & Daily Plan", title_style))
    story.append(Paragraph(
        f"Repository: {data['project']['repo']}  |  Start Date: {data['project']['start_date']}  |  Aligned with Dec 2 Contineo Spec",
        subtitle_style
    ))

    # Section 1: Official Rules Summary
    story.append(Paragraph("1. Official Project Rules (Dec 2 Contineo Spec)", h2_style))
    rules = [
        "<b>No Contineo API needed right now:</b> WP1 (Student App) & WP2 (Faculty App) share ONE database directly.",
        "<b>WP1 Student App:</b> Email + password login. Registration requires Name, USN, Email, and <b>10 live camera photos</b> (no gallery uploads + basic liveness check).",
        "<b>9 Photo Validation Rules:</b> Exactly 1 face, brightness in range, no blur, large & centered, <b>no glasses</b>, <b>no mask</b>, <b>plain background</b>, all 10 photos match each other, and duplicate check against existing students.",
        "<b>WP2 Faculty App:</b> Backend-created account (Name, Email, Password). Faculty creates/opens a class, uploads 1+ group photos (<b>original 12MP pixels, JPEG Q95, NO resizing</b>), views Present (USN + match %) & Absent (USN), re-uploads if needed, and confirms before saving.",
        "<b>DPDP Act 2023 Privacy Rule:</b> Only face vectors are stored. Raw photos are deleted after embedding/submit. <b>NEVER commit .jpg/.png face photos to GitHub</b> (CI will block your push).",
    ]
    for r in rules:
        story.append(Paragraph(f"• {r}", body_style))

    # Section 2: Role & Folder Ownership
    story.append(Paragraph("2. Role, Branch & Folder Ownership (Do Not Edit Other Folders)", h2_style))
    role_rows = [[
        Paragraph("Role", cell_bold),
        Paragraph("Work Package", cell_bold),
        Paragraph("Branch Name", cell_bold),
        Paragraph("Owned Folder", cell_bold),
    ]]
    for _, meta in data["roles"].items():
        role_rows.append([
            Paragraph(meta["title"], cell_bold),
            Paragraph(meta["wp"], cell_style),
            Paragraph(meta["branch"], cell_style),
            Paragraph(meta["folder"], cell_style),
        ])
    role_table = Table(role_rows, colWidths=[38 * mm, 45 * mm, 52 * mm, 45 * mm])
    role_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A237E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CFD8DC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(role_table)

    # Section 3: Contineo Required Features vs. Your Custom Features (By Role)
    story.append(Paragraph("3. Complete Feature Breakdown by Role (Contineo Spec + Custom Features)", h2_style))
    story.append(Paragraph(
        "<b>A. Contineo Official Required Features (Briefing PDF + Dec 2 Spec)</b>",
        body_style
    ))
    contineo_rows = [
        [Paragraph("Role", cell_bold), Paragraph("Contineo Required Features to Build", cell_bold)],
        [Paragraph("Team Leader", cell_bold), Paragraph(
            "NDA & consent text, Gate 1/2/3 reviews, Model & Licence Register oversight, Week 12 jury pitch & viva.", cell_style
        )],
        [Paragraph("Mobile Dev (WP1+2)", cell_bold), Paragraph(
            "WP1: Email/password login, registration (Name, USN, Email, 10 live photos only - no gallery, liveness, retake failed shot, view submitted data). "
            "WP2: Faculty login, Class list (create/open class), upload 1+ group photos, view Present (USN + match %) & Absent (USN), re-upload or Confirm & Save.", cell_style
        )],
        [Paragraph("ML / CV (WP3)", cell_bold), Paragraph(
            "9-rule photo validator (1 face, brightness, blur, large/centered, no glasses, no mask, plain background, liveness, all 10 match each other), "
            "duplicate face rejection, class-only matching (1 fixed threshold), multi-photo merge, Dockerized API (>=95% acc, <1% false marks, <60s).", cell_style
        )],
        [Paragraph("Backend (WP4)", cell_bold), Paragraph(
            "Shared database (Students, Face vectors, Faculty accounts, Classes, Attendance), backend-created faculty accounts, duplicate USN/email rejection, "
            "delete raw photos after embedding/submit, REST API + later Contineo ERP connector & audit log.", cell_style
        )],
        [Paragraph("QA / Admin (WP5)", cell_bold), Paragraph(
            "Admin dashboard (enrolment status, accuracy per session, flagged cases, DPDP Right-to-Erase), pytest suite, Pilot Accuracy Report.", cell_style
        )],
    ]
    contineo_table = Table(contineo_rows, colWidths=[38 * mm, 142 * mm])
    contineo_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A237E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CFD8DC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(contineo_table)
    story.append(Spacer(1, 6))

    story.append(Paragraph(
        "<b>B. Custom Value-Add Features Introduced by Our Team (Divided by Role)</b>",
        body_style
    ))
    custom_rows = [
        [Paragraph("Role", cell_bold), Paragraph("Custom Features Assigned to This Role", cell_bold)],
        [Paragraph("ML / CV (WP3)", cell_bold), Paragraph(
            "1) Original 12MP Pixel Clarity + 2x2 overlapping tiled detection (catches 35x35 px back-row faces for 15-90 students). "
            "2) Cross-Section Fraud Detection (D11: flags Section A student sitting in Section B). "
            "3) Combined/Placement Class roster merging (D13). "
            "4) Low-confidence flagging + CLAHE lighting normalization.", cell_style
        )],
        [Paragraph("Mobile Dev (WP1+2)", cell_bold), Paragraph(
            "1) ResolutionPreset.max + JPEG Q95 + zero resizing (D12). "
            "2) Stream/Sub-branch/Section/Specialization & Student Count templates (e.g., BMSIT -> MCA -> Sec A/B). "
            "3) Period/Time & 42-class allocation selector + Combined/Placement Class toggle. "
            "4) Review UI: Present/Absent counts, low-confidence 1-tap manual override, Intruder alert banner.", cell_style
        )],
        [Paragraph("Backend (WP4)", cell_bold), Paragraph(
            "1) Many-to-Many DB schema (1 Prof -> many subjects/sections; Students join all subjects with 1 embedding). "
            "2) Faculty verification enforcement (unverified faculty blocked). "
            "3) Idempotent session_id retry queue for Contineo sync. "
            "4) DPDP-safe daily folder logs: data/attendance_logs/<Stream>/<Year>/<Date>/<Period>_<Subject>/ (JSON/CSV only, 0 photos).", cell_style
        )],
        [Paragraph("QA / Admin (WP5)", cell_bold), Paragraph(
            "1) Admin Faculty Verification/Approval panel (grant privileges before faculty can create classes). "
            "2) Intruder & manual-override audit log viewer in Admin Dashboard.", cell_style
        )],
        [Paragraph("Team Leader", cell_bold), Paragraph(
            "Monitor daily progress & PR compliance via scripts/daily_progress_tracker.py and scripts/audit_collaborator_commits.py.", cell_style
        )],
    ]
    custom_table = Table(custom_rows, colWidths=[38 * mm, 142 * mm])
    custom_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#00695C")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CFD8DC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(custom_table)

    # Section 4: GitHub Workflow
    story.append(Paragraph("4. How to Push Your Work to GitHub (Every Teammate)", h2_style))
    git_cmds = (
        "git clone https://github.com/thanmaym08/AI-based-attendance-management.git<br/>"
        "cd AI-based-attendance-management<br/>"
        "git checkout develop &amp;&amp; git pull origin develop<br/>"
        "git checkout -b feature/&lt;your-branch-name&gt;<br/>"
        "<i># Work only inside your owned folder, then:</i><br/>"
        "git add &lt;your-folder&gt;/<br/>"
        "git commit -m \"feat(wpX): short description\"<br/>"
        "git push -u origin feature/&lt;your-branch-name&gt;<br/>"
        "<i># Open a Pull Request on GitHub into: develop (never push directly to main!)</i>"
    )
    story.append(Paragraph(git_cmds, code_style))

    story.append(PageBreak())

    # Section 5: Daily & Milestone Schedule
    story.append(Paragraph("5. Day-by-Day & Milestone Schedule (With Exact Dates)", h2_style))
    story.append(Paragraph(
        "Progress is monitored daily against GitHub commits in your owned folder. Push small commits every day!",
        body_style
    ))

    sched_rows = [[
        Paragraph("Date / Phase", cell_bold),
        Paragraph("Team Lead", cell_bold),
        Paragraph("Mobile (WP1+2)", cell_bold),
        Paragraph("ML / CV (WP3)", cell_bold),
        Paragraph("Backend (WP4)", cell_bold),
        Paragraph("QA / Admin (WP5)", cell_bold),
    ]]

    for item in data["schedule"]:
        t = item["tasks"]
        date_cell = Paragraph(f"<b>{item['date']}</b><br/>{item['phase']}", cell_style)
        sched_rows.append([
            date_cell,
            Paragraph(t.get("team_lead", ""), cell_style),
            Paragraph(t.get("mobile", ""), cell_style),
            Paragraph(t.get("ml", ""), cell_style),
            Paragraph(t.get("backend", ""), cell_style),
            Paragraph(t.get("qa", ""), cell_style),
        ])

    sched_table = Table(
        sched_rows,
        colWidths=[27 * mm, 29 * mm, 32 * mm, 32 * mm, 31 * mm, 29 * mm],
        repeatRows=1,
    )
    sched_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D47A1")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CFD8DC")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(sched_table)

    doc.build(story)
    print(f"✅ PDF generated at: {OUTPUT_PDF}")


if __name__ == "__main__":
    build_pdf()
