# 👥 Team Task Board & GitHub Workflow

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
| **Backend Dev** | WP4 (Contineo Connector & API) | `feature/wp4-integration` | `integration/` |
| **Full-Stack / QA** | WP5 (Admin Dashboard & Testing) | `feature/wp5-admin-dashboard` | `admin-dashboard/`, `recognition-engine/tests/` |

---

## 2. How Every Teammate Works & Pushes to GitHub

Copy-paste these 5 steps for any teammate:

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
git commit -m "feat(wpX): short description of what you built"

# 4. Push your branch to GitHub
git push -u origin feature/<your-branch-name>

# 5. Open a Pull Request on GitHub:
#    base: develop  <--  compare: feature/<your-branch-name>
```

---

## 3. Assigned Tasks by Role

### 🎯 Team Leader (Management & Contineo Coordination)
- [ ] **TL-01:** Finalize teammate names & GitHub usernames; add them as Collaborators on GitHub (`Settings → Collaborators`).
- [ ] **TL-02:** Confirm NDA signing & get official DPDP consent wording from Contineo.
- [ ] **TL-03:** Ask Contineo mentor the 7 kickoff questions (`docs/OPEN_QUESTIONS.md`).
- [ ] **TL-04:** Prepare Gate 1 (Week 2) Architecture Sign-off presentation deck.
- [ ] **TL-05:** Track weekly progress in `TIMELINE.md` and review PRs into `develop`.

---

### 📱 Mobile App Developer (WP1 Student App + WP2 Faculty App — Flutter)
- [ ] **MOB-01:** Initialize Flutter project inside `mobile/student_app/` and `mobile/faculty_app/` (or unified app with role-based login).
- [ ] **MOB-02 (WP1):** Build **Contineo Login + DPDP Consent Screen** (must require explicit checkbox before opening camera).
- [ ] **MOB-03 (WP1):** Build **Guided Selfie Capture** (2–3 selfies with simple face-oval overlay, < 2 min flow).
- [ ] **MOB-04 (WP2):** Build **Faculty Class Capture** using `ResolutionPreset.max` + JPEG Quality `95` + **NO dimension resizing** (`docs/decisions/D12_ORIGINAL_PIXEL_CLARITY.md`).
- [ ] **MOB-05 (WP2):** Add **Subject / Period / Combined Class (Placement)** selector on Faculty screen (`docs/decisions/D13_ACADEMIC_HIERARCHY_AND_CONTINEO_SYNC.md`).
- [ ] **MOB-06 (WP2):** Build **Faculty Review Screen** showing:
  - Present count & Absent count
  - Low-confidence flagged faces with 1-tap `Mark Present` / `Leave Absent`
  - Cross-section Intruder warning banner (`Dismiss` / `Report`)
  - Final `Submit Attendance` button

---

### 🧠 ML / Computer Vision Engineer — YOU (WP3 Recognition Engine)
- [x] **ML-01:** Set up `config/engine_config.yaml`, `Dockerfile`, and FastAPI skeleton (`recognition-engine/api/main.py`).
- [x] **ML-02:** Document Cross-Section Fraud Detection (`D11`) & Original Pixel Clarity (`D12`).
- [ ] **ML-03:** Download & verify open-weight models (`YuNet` + `SFace` ONNX) and update `docs/MODEL_LICENCE_REGISTER.md`.
- [ ] **ML-04:** Implement `recognition-engine/preprocessing/` (EXIF auto-rotate, CLAHE lighting normalization, selfie quality check).
- [ ] **ML-05:** Implement `recognition-engine/core/detector.py` (YuNet full-frame + 2×2 overlapping tiles + NMS).
- [ ] **ML-06:** Implement `recognition-engine/core/recognizer.py` (SFace 128-d embedding + `INTER_LANCZOS4` crop upscaling).
- [ ] **ML-07:** Implement `recognition-engine/core/matcher.py` (FAISS `IndexFlatIP`, Tier-1 roster + Tier-2 global intruder detection + multi-photo merge).
- [ ] **ML-08:** Benchmark accuracy on teammate selfies & sample classroom photos (Target: ≥90% Gate 2, ≥95% Gate 3).

---

### 🔌 Backend & Integration Developer (WP4 Contineo Connector & DB)
- [ ] **BE-01:** Build **Mock Contineo Server** inside `integration/mock_contineo.py` (fake login, timetable with 42-class allocation, 15–90 student rosters, `POST /attendance/mark`).
- [ ] **BE-02:** Build **Contineo Adapter** (`integration/contineo_client.py`) with retry queue & idempotent `session_id`.
- [ ] **BE-03:** Set up **Percona MySQL** schema for:
  - Verified Faculty, Students (USN), Streams, Sections, Many-to-Many Subject Enrollment
  - Encrypted face embeddings (`AES-256-GCM`)
  - Audit logs & DPDP consent timestamps
- [ ] **BE-04:** Implement **DPDP-safe daily logger** saving JSON/CSV summaries (no images!) in `data/attendance_logs/<Stream>/<Year>/<Date>/<Period>_<Subject>/`.
- [ ] **BE-05:** Implement automatic deletion of raw selfies after `/enrol` and raw class photos after `/submit`.

---

### 📊 Full-Stack / QA Engineer (WP5 Admin Dashboard & Field Testing)
- [ ] **QA-01:** Build **Admin Dashboard** (`admin-dashboard/`) showing:
  - Faculty verification / approval panel
  - Student enrolment status per section
  - Session accuracy & flagged low-confidence / intruder logs
  - **DPDP Right-to-Erase button** (deletes student's embedding + logs action)
- [ ] **QA-02:** Write API integration tests (`pytest`) for `/enrol`, `/recognize`, `/submit`.
- [ ] **QA-03:** Maintain **Accuracy & Latency Tracking Sheet** across classroom sizes (15–90 students) and lighting conditions.
- [ ] **QA-04:** Coordinate field trials in BMSIT classrooms during Pilot Weeks 9–11.
