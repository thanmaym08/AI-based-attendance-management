# 🏫 Academic Hierarchy, Combined Classes & Contineo Sync — Design Document

> **Decision ID:** D13  
> **Date:** 1 December 2026  
> **Status:** ✅ Proposed & Documented (confirm Contineo endpoints in Mentor Meeting)  
> **Priority:** High — governs WP1, WP2, WP4, WP5, and DPDP Compliance

---

## 1. Academic Hierarchy & Many-to-Many Mapping

### Core Principle: Enrol Face Once, Link Everywhere
A student takes **2–3 selfies once** (< 2 min target). Their encrypted face embedding is tied to their unique **USN / `student_id`** and automatically available to every subject, section, and temporary class they belong to.

```
Institution (e.g., BMSIT)
 └── Stream / Branch (e.g., MCA, CSE, ECE)
      └── Batch / Year (e.g., 2026)
           └── Section (e.g., A, B, C)
                └── Subject Allocation (e.g., 42 classes/sem)
                     └── Period / Timetable Slot
```

### Roles & Privileges
| Role | Privileges | Source of Truth |
| :--- | :--- | :--- |
| **Admin** | Verify & approve Faculty accounts; manage Streams/Sections; view audit logs; handle DPDP erasure requests | Contineo Admin / WP5 Dashboard |
| **Faculty (Verified)** | View assigned subjects & timetable (`X / 42` classes); take attendance; create **Temporary / Combined Classes** (e.g., Placement); review & override flagged faces; submit to Contineo | Contineo Faculty Login |
| **Student** | Login via Contineo; give explicit DPDP consent; complete 1-time guided selfie enrolment; view own attendance | Contineo Student Login |

### Handling Many-to-Many & Temporary Classes (e.g., Placement)
- **Many-to-Many:** One professor can teach multiple subjects across multiple sections (`faculty_subject_section` mapping).
- **Combined / Placement Mode:** Faculty can select **multiple sections** (e.g., `MCA-A + MCA-B` or `All Final Year Branches`) for a single session.
  - WP3 merges the FAISS roster indices of all selected sections for **Tier 1 matching**, preventing false "Intruder" alerts during joint sessions.

---

## 2. Contineo Server Integration Contract (WP4 Adapter Pattern)

> [!IMPORTANT]
> **Don't duplicate Contineo data entry.** Pull Streams, Sections, Subjects, Timetables, and Rosters from Contineo wherever available; only use local creation for temporary/combined sessions or sandbox fallback.

### Inbound (Contineo → Our System)
1. **Authentication:** Verify user credentials / token and return role (`ADMIN` / `FACULTY` / `STUDENT`) + verified status.
2. **Faculty Timetable & Allocations:**
   - Returns today's scheduled slots + subject list + `classes_conducted / total_allocated` (e.g., `14 / 42`).
3. **Class Roster:**
   - Given `(subject_code, section_ids[], date, period)` → returns enrolled `[{ student_usn, name }]`.

### Outbound (Our System → Contineo)
```json
{
  "session_id": "sess_20261201_MCA_A_P3_uuid",
  "faculty_id": "FAC_1042",
  "stream": "MCA",
  "year": 2026,
  "sections": ["A"],
  "subject_code": "24MCA31",
  "date": "2026-12-01",
  "period_slot": "11:00-12:00",
  "is_combined_class": false,
  "summary": {
    "total_roster": 60,
    "present_count": 54,
    "absent_count": 6,
    "manual_overrides": 2
  },
  "records": [
    {
      "student_usn": "1BY24MC001",
      "status": "PRESENT",
      "source": "AI_AUTO",
      "confidence": 0.91
    },
    {
      "student_usn": "1BY24MC014",
      "status": "PRESENT",
      "source": "FACULTY_OVERRIDE",
      "confidence": 0.48,
      "note": "Low confidence flagged — confirmed present by professor"
    }
  ]
}
```
- **Idempotency:** `session_id` prevents duplicate attendance entries if campus Wi-Fi/4G drops and WP4 retries.

---

## 3. Faculty Review Screen Requirements (WP2)
Before submitting to Contineo, the professor sees:
1. **Counts at a glance:** `Present: 54 | Absent: 6 | Low-Confidence: 2 | Intruders: 1`
2. **Flagged / Low-Confidence Section:** Shows warning *"Low recognition accuracy — please verify"* with a **1-tap `Mark Present` / `Leave Absent`** toggle.
3. **Absent / Unrecognized List:** Allows quick manual check-off if a student was missed due to occlusion.
4. **Intruder Alerts (D11):** Students from another section (disabled/merged in Combined Class mode).

---

## 4. Organized Daily Folder Storage vs. DPDP Act 2023

> [!CAUTION]
> **DPDP Act 2023 Rule (Briefing Page 12):** Raw classroom photos MUST be deleted immediately after faculty submission, and enrolment selfies MUST be deleted immediately after embedding extraction.

- ❌ **NEVER save raw photos** in `MCA/2026/2026-12-01/Period_3/`
- ✅ **DO save structured attendance & audit records** in that exact hierarchy:
  ```text
  data/attendance_logs/
   └── MCA/
        └── 2026/
             └── 2026-12-01/
                  └── Period_3_24MCA31/
                       ├── attendance_record.json   # P/A list, counts, overrides, Contineo sync status
                       └── audit_summary.csv        # Exportable daily register (no images/biometrics)
  ```
