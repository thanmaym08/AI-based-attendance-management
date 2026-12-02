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

    # Section 3: Role-by-Role Feature Breakdown (Contineo Expected + Your Custom Features)
    story.append(Paragraph("3. Role-by-Role Feature Breakdown (Contineo Expected + Custom Features)", h2_style))
    story.append(Paragraph(
        "Each role below has its complete scope: what <b>Contineo expects</b> (left) and the <b>custom features we added</b> (right).",
        body_style
    ))

    role_feature_cards = [
        (
            "Student App (WP1 — Mobile Dev)",
            "• Email + password login (show registration if new).<br/>"
            "• Registration form: Name, USN, Email, <b>10 live camera photos</b> (no gallery).<br/>"
            "• Basic liveness check + retake only failed photo.<br/>"
            "• Block submit until 10 valid photos pass.<br/>"
            "• After registration, login shows student's own submitted data.",
            "• <b>Stream / Sub-branch / Section / Specialization</b> registration (e.g., BMSIT → MCA → Sec A/B).<br/>"
            "• <b>1-time face enrolment</b> linked across all joined subjects (Many-to-Many) so students don't re-enrol per subject."
        ),
        (
            "Faculty App (WP2 — Mobile Dev)",
            "• Faculty login (account created in backend: Name, Email, Password).<br/>"
            "• Land on Class list; create a class if none exists or open existing.<br/>"
            "• Load registered students of opened class from shared DB.<br/>"
            "• Upload 1+ classroom group photos.<br/>"
            "• Show Present (USN + match %) & Absent (USN).<br/>"
            "• Re-upload if wrong; Confirm & Save attendance to DB.",
            "• <b>Original 12MP Pixel Capture:</b> ResolutionPreset.max + JPEG Q95 + NO resizing (D12).<br/>"
            "• <b>Stream / Section / Student Count Templates</b> + Period/Time & <b>42-class allocation</b> selector (D13).<br/>"
            "• <b>Temporary / Combined Class Toggle</b> (e.g., Placement).<br/>"
            "• <b>Review UI:</b> Present/Absent counts, low-confidence warning + 1-tap manual override, & Cross-Section Intruder alert banner."
        ),
        (
            "ML / Computer Vision Engine (WP3 — You)",
            "• <b>9-Rule Photo Validator:</b> exact 1 face, brightness, no blur, large & centered, no glasses, no mask, plain background, liveness, all 10 match each other.<br/>"
            "• <b>Duplicate Face Check:</b> compare new student vs all registered students.<br/>"
            "• <b>Class-Only Matching:</b> 1 fixed threshold, output USN + match %.<br/>"
            "• <b>Multi-Photo Merge:</b> seen in any photo = Present.<br/>"
            "• <b>Targets:</b> >=95% acc, <1% false marks, <60s, Dockerized.",
            "• <b>Original Pixel + 2x2 Tiled YuNet Detection (D12):</b> keeps 35x35 px back-row faces sharp for 15–90 students.<br/>"
            "• <b>Cross-Section Fraud Detection (D11):</b> Two-tier FAISS flags Section A student sitting in Section B.<br/>"
            "• <b>Combined / Placement Class Merging (D13):</b> merges section rosters so joint classes don't trigger false alerts.<br/>"
            "• <b>Low-Confidence Flagging + CLAHE lighting normalization.</b>"
        ),
        (
            "Backend & Shared Database (WP4 — Backend Dev)",
            "• <b>One Shared Database:</b> Students, Face vectors, Faculty accounts, Classes, Attendance (no Contineo API needed yet).<br/>"
            "• Backend-created faculty accounts.<br/>"
            "• Reject duplicate USN / email on registration.<br/>"
            "• <b>DPDP Act:</b> store face vectors ONLY; delete raw photos after embedding & submit.<br/>"
            "• Later: REST Contineo connector, retry & audit log.",
            "• <b>Many-to-Many Schema:</b> 1 Prof → many subjects/sections; Students → many subjects.<br/>"
            "• <b>Faculty Verification Gate:</b> block unverified faculty from creating classes/attendance.<br/>"
            "• <b>Idempotent session_id</b> retry queue for Contineo sync.<br/>"
            "• <b>DPDP-Safe Daily Folder Logs:</b> save JSON/CSV summaries (0 photos) in data/attendance_logs/&lt;Stream&gt;/&lt;Year&gt;/&lt;Date&gt;/&lt;Period&gt;_&lt;Subject&gt;/."
        ),
        (
            "Admin Dashboard & Testing (WP5 — QA / Full-Stack)",
            "• Admin dashboard: enrolment status, accuracy per session, flagged low-confidence cases.<br/>"
            "• <b>DPDP Right-to-Erase</b> (delete student face vectors).<br/>"
            "• Pytest suite + Pilot Accuracy Report (class size & lighting) + Privacy & Security Note.",
            "• <b>Admin Faculty Verification Panel:</b> approve/grant privileges to professors.<br/>"
            "• <b>Intruder & Manual-Override Audit Viewer</b> in Admin Dashboard.<br/>"
            "• Test coverage for 15–90 student classrooms & Combined/Placement sessions."
        ),
        (
            "Team Leader (Coordination & Gates)",
            "• Confirm team, NDA & official DPDP consent wording.<br/>"
            "• Coordinate Contineo mentor & pilot institution.<br/>"
            "• Maintain Model & Licence Register; lead Gate 1/2/3 & Week 12 jury pitch.",
            "• Track daily teammate progress & GitHub PR compliance using <b>daily_progress_tracker.py</b> & <b>audit_collaborator_commits.py</b>."
        ),
    ]

    for role_title, contineo_text, custom_text in role_feature_cards:
        card_rows = [
            [Paragraph(f"<b>{role_title}</b>", ParagraphStyle(
                "CardHdr", parent=cell_bold, textColor=colors.white, fontSize=9
            )), ""],
            [Paragraph("<b>Contineo Expected Features</b>", cell_bold),
             Paragraph("<b>Your Custom Features (Added by Us)</b>", cell_bold)],
            [Paragraph(contineo_text, cell_style), Paragraph(custom_text, cell_style)],
        ]
        card = Table(card_rows, colWidths=[90 * mm, 90 * mm])
        card.setStyle(TableStyle([
            ("SPAN", (0, 0), (1, 0)),
            ("BACKGROUND", (0, 0), (1, 0), colors.HexColor("#1A237E")),
            ("BACKGROUND", (0, 1), (1, 1), colors.HexColor("#ECEFF1")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CFD8DC")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(card)
        story.append(Spacer(1, 5))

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
