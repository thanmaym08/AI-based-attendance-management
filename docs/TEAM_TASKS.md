# 👥 Team Task Board, Role Segregation & Verification (`TEAM_TASKS.md`)

> **Project:** Contineo AI Classroom Attendance  
> **Rule #1:** Never push directly to `main` or `develop`. Always work on your feature branch and open a Pull Request (PR) to `develop`.  
> **Rule #2:** Never commit raw face photos (`.jpg`, `.png`, etc.) — GitHub CI will block the commit (DPDP Act 2023).

---

## 1. Branch & Folder Ownership (Avoid Merge Conflicts)

| Role | Work Package | Branch Name | Folder You Own |
| :--- | :--- | :--- | :--- |
| **Team Leader** | Planning, Gates, Pitch | `feature/docs-planning` | `docs/`, `TIMELINE.md` |
| **Mobile Dev** | WP1 (Student) + WP2 (Faculty) | `feature/wp1-student-app` / `feature/wp2-faculty-app` | `mobile/student_app/`, `mobile/faculty_app/` |
| **You (ML / CV)** | WP3 (Recognition Engine) | `feature/wp3-recognition-engine` | `recognition-engine/`, `config/` |
| **Backend Dev** | WP4 (Contineo Connector & DB) | `feature/wp4-integration` | `integration/` |
| **Full-Stack / QA** | WP5 (Admin Dashboard & Testing) | `feature/wp5-admin-dashboard` | `admin-dashboard/`, `recognition-engine/tests/` |

---

## 2. Exact Feature Segregation (Who Builds What)

Every requirement from our project discussion is mapped to a single owner so there is zero overlap or confusion:

| Feature / Requirement | Owner | Exact Deliverable | How We Verify It Works |
| :--- | :--- | :--- | :--- |
| **Professor Verification by Admin** | **WP5 (QA/Full-Stack)** + **WP4 (Backend)** | Admin approves/rejects Faculty accounts (`is_verified` flag) before they can create classes or take attendance | Unverified faculty gets `403 Forbidden` on `/recognize` & class creation; verified faculty succeeds |
| **Branch / Stream / Sub-branch / Section Templates** (e.g., `BMSIT → MCA → Year → Sec A/B`) | **WP4 (Backend)** + **WP2 (Mobile)** | Auto-sync from Contineo + template creation UI for Faculty/Admin to pick Stream, Specialization, Section & Student count | API `GET /classes/templates` returns hierarchical tree; Mobile dropdowns render Stream → Section |
| **Many-to-Many Mapping** (1 Prof → Many Subjects/Sections; Students join subjects) | **WP4 (Backend)** | Junction tables (`faculty_subject_section`, `student_subject_enrollment`) + Student invite/join flow | Test DB query: 1 student USN links to multiple subjects with only **1 face embedding** |
| **Temporary / Combined Classes (e.g., Placement)** | **WP2 (Mobile)** + **WP3 (ML)** + **WP4 (Backend)** | "Combined Class" toggle in Faculty app; merges multiple section rosters into 1 session | Passing `sections=["MCA-A", "MCA-B"]` marks both sections present & suppresses false Intruder alerts |
| **42-Class Allocation, Timetable & Period Selection** | **WP4 (Backend)** + **WP2 (Mobile)** | Shows scheduled slot + `conducted / 42` counter; allows manual Period & Time override | Faculty app defaults to current timetable slot and allows switching period/time |
| **Student Registration & 1-Time Guided Selfie** | **WP1 (Mobile)** + **WP3 (ML)** | Contineo login + DPDP consent + Stream/Section/Specialization registration + 2–3 selfies | Selfies deleted immediately after `/enrol`; encrypted embedding stored in DB (< 2 min) |
| **Original 12MP Photo Capture (15–90 students)** | **WP2 (Mobile)** | `ResolutionPreset.max`, JPEG Q95, **no resizing** (`D12`) | Uploaded image metadata confirms native camera resolution (`~4000×3000`), not `1080p` |
| **Face Detection, Roster Verification & Intruder Alert** | **WP3 (ML — YOU)** | YuNet `2×2` tiling + SFace + Two-tier FAISS (`D11`, `D12`) | ≥90% accuracy at Gate 2, ≥95% & <1% false marks at Gate 3, <60s total |
| **Counts, Low-Confidence Flag & Manual Override** | **WP2 (Mobile)** + **WP3 (ML)** | Returns `present_count`, `absent_list`, `low_confidence` warning + 1-tap `Mark Present / Leave Absent` | Review screen displays counts & lets professor toggle any flagged/absent student before Submit |
| **Contineo Server Sync (Payload & Retry)** | **WP4 (Backend)** | `ContineoAdapter` (`mock_contineo.py` now, live Sandbox later) with idempotent `session_id` | Submitting twice with same `session_id` does not duplicate attendance in Contineo |
| **Daily Structured Folder Logs (DPDP-Safe)** | **WP4 (Backend)** | Saves `attendance_record.json` & `audit_summary.csv` in `data/attendance_logs/<Stream>/<Year>/<Date>/<Period>_<Subject>/` | Folder exists after `/submit` with P/A logs & **0 image files** |

---

## 3. How We Know Teammates Built What We Asked (Verification System)

When any teammate pushes code to GitHub, we verify alignment in **4 layers**:

1. **Task IDs in Commits & PRs:** Every PR uses `.github/PULL_REQUEST_TEMPLATE.md` and must reference their Task ID (e.g., `BE-01`, `MOB-04`).
2. **GitHub Actions CI (`.github/workflows/collaborator-audit.yml`):** Automatically runs on every push/PR to block raw face photos and warn on licence/dependency changes.
3. **Local Audit Script (`python scripts/audit_collaborator_commits.py --fetch`):** Maps changed files to `WP1–WP5` and flags API/config drift.
4. **In-Chat Senior Dev Review:** Ask `"Check what the collaborators did"` — the assistant inspects the actual git diffs against the table in **Section 2** above and tells you:
   - ✅ What they completed vs. what's still missing from their assigned task
   - ⚠️ Any mismatch with your ML API schema (`engine_config.yaml` / `main.py`)
   - 📋 Exact follow-up action items for you or that teammate.

---

## 4. How Every Teammate Works & Pushes to GitHub

```bash
# 1. Clone repo (first time only)
git clone https://github.com/thanmaym08/AI-based-attendance-management.git
cd AI-based-attendance-management

# 2. Get latest develop branch and create your feature branch
git checkout develop
git pull origin develop
git checkout -b feature/<your-branch-name>

# 3. Do your work inside YOUR owned folder, then stage & commit
git add <your-folder>/
git commit -m "feat(wpX): [TASK-ID] short description"

# 4. Push your branch to GitHub
git push -u origin feature/<your-branch-name>

# 5. Open a Pull Request on GitHub:
#    base: develop  <--  compare: feature/<your-branch-name>
```

---

## 5. Assigned Tasks Checklist by Role

### 🎯 Team Leader (Management & Contineo Coordination)
- [ ] **TL-01:** Finalize teammate names & GitHub usernames; add them as Collaborators on GitHub (`Settings → Collaborators`).
- [ ] **TL-02:** Confirm NDA signing & get official DPDP consent wording from Contineo.
- [ ] **TL-03:** Ask Contineo mentor the 7 kickoff questions (`docs/OPEN_QUESTIONS.md`).
- [ ] **TL-04:** Prepare Gate 1 (Week 2) Architecture Sign-off presentation deck.
- [ ] **TL-05:** Track weekly progress in `TIMELINE.md` and review PRs into `develop`.

### 📱 Mobile App Developer (WP1 Student App + WP2 Faculty App — Flutter)
- [ ] **MOB-01:** Initialize Flutter project inside `mobile/student_app/` and `mobile/faculty_app/`.
- [ ] **MOB-02 (WP1):** Build **Contineo Login + DPDP Consent + Stream/Section/Specialization/Subject Registration**.
- [ ] **MOB-03 (WP1):** Build **1-Time Guided Selfie Capture** (2–3 selfies, face-oval overlay, < 2 min flow).
- [ ] **MOB-04 (WP2):** Build **Faculty Class Capture** using `ResolutionPreset.max` + JPEG Q95 + **no resizing** (`D12`).
- [ ] **MOB-05 (WP2):** Build **Stream/Subject/Period (`X/42`) & Combined/Placement Class** selector (`D13`).
- [ ] **MOB-06 (WP2):** Build **Faculty Review Screen** (Present/Absent counts, Low-Confidence warning + 1-tap override, Intruder alert, Submit button).

### 🧠 ML / Computer Vision Engineer — YOU (WP3 Recognition Engine)
- [x] **ML-01:** Set up `config/engine_config.yaml`, `Dockerfile`, and FastAPI skeleton (`recognition-engine/api/main.py`).
- [x] **ML-02:** Document Cross-Section Fraud Detection (`D11`), Original Pixel Clarity (`D12`), & Academic Hierarchy (`D13`).
- [ ] **ML-03:** Download & verify open-weight models (`YuNet` + `SFace` ONNX) and update `docs/MODEL_LICENCE_REGISTER.md`.
- [ ] **ML-04:** Implement `recognition-engine/preprocessing/` (EXIF auto-rotate, CLAHE, selfie quality check).
- [ ] **ML-05:** Implement `recognition-engine/core/detector.py` (YuNet full-frame + 2×2 overlapping tiles + NMS).
- [ ] **ML-06:** Implement `recognition-engine/core/recognizer.py` (SFace 128-d embedding + `INTER_LANCZOS4` crop upscaling).
- [ ] **ML-07:** Implement `recognition-engine/core/matcher.py` (FAISS `IndexFlatIP`, Tier-1 roster + Tier-2 global intruder detection + combined-class merge + multi-photo merge).
- [ ] **ML-08:** Benchmark accuracy on teammate selfies & sample classroom photos (15–90 students).

### 🔌 Backend & Integration Developer (WP4 Contineo Connector & DB)
- [ ] **BE-01:** Build **Mock Contineo Server** inside `integration/mock_contineo.py` (login, verified faculty, timetable with 42-class counter, 15–90 student rosters, `POST /attendance/mark`).
- [ ] **BE-02:** Build **Contineo Adapter** (`integration/contineo_client.py`) with retry queue & idempotent `session_id`.
- [ ] **BE-03:** Set up **Percona MySQL** schema (Verified Faculty, Students, Streams, Sections, Many-to-Many Subject Enrollment, AES-256-GCM encrypted embeddings, DPDP audit logs).
- [ ] **BE-04:** Implement **DPDP-safe daily logger** saving JSON/CSV summaries (no images!) in `data/attendance_logs/<Stream>/<Year>/<Date>/<Period>_<Subject>/`.
- [ ] **BE-05:** Implement automatic deletion of raw selfies after `/enrol` and raw class photos after `/submit`.

### 📊 Full-Stack / QA Engineer (WP5 Admin Dashboard & Field Testing)
- [ ] **QA-01:** Build **Admin Dashboard** (`admin-dashboard/`) with **Faculty Verification/Approval**, enrolment status, session accuracy, intruder logs, and **DPDP Right-to-Erase**.
- [ ] **QA-02:** Write API integration tests (`pytest`) verifying every row in Section 2's "How We Verify It Works" column.
- [ ] **QA-03:** Maintain **Accuracy & Latency Tracking Sheet** across classroom sizes (15–90 students) and lighting conditions.
- [ ] **QA-04:** Coordinate field trials in BMSIT classrooms during Pilot Weeks 9–11.
