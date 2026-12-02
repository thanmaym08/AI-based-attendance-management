# 📢 Contineo Official WP1 & WP2 Flow Update

> **Decision ID:** D14  
> **Date:** 2 December 2026  
> **Source:** Vaishnavi Keni & Kasheem (Contineo Office)  
> **Status:** ✅ Mandatory Baseline Spec

---

## 1. Key Changes from Initial Briefing

| Area | Earlier Assumption | Official Dec 2 Contineo Spec |
| :--- | :--- | :--- |
| **Contineo Sandbox API** | Needed before WP1/WP2 | **NOT required at this stage.** WP1 & WP2 share one local/cloud database directly. |
| **Student Login & Auth** | Contineo SSO | **Email + Password.** If not registered, show registration form. |
| **Enrolment Photos** | 2–3 selfies | **Exactly 10 valid live-captured photos** (gallery disabled). |
| **Photo Validation** | Basic quality check | **9 strict checks:** live-only + liveness, exactly 1 face, brightness, no blur, large & centered, **no glasses**, **no mask**, **plain background**, **all 10 match each other**. |
| **Duplicate Prevention** | USN check only | **Face vector duplicate check** against all registered students + USN/email uniqueness check. |
| **Faculty Accounts & Classes** | Pulled from Contineo timetable | Faculty accounts created from backend (`name`, `email`, `password`). Faculty lands on **Class list** and **can create a class if none exists**. |
| **Matching Rule** | Dual threshold | Match **only against opened class**, **one fixed similarity threshold** (`Present` vs `Absent`), display **USN + match %**. Merge across multiple photos (seen in any photo = Present). |
| **Faculty Correction** | 1-tap manual override | **Re-upload photos** if result looks wrong; nothing saved until faculty confirms. |

---

## 2. Architecture Impact & Potential Risks ("Gotchas")

1. **10-Photo Enrolment vs. < 2 min Target:**
   - 10 live photos with strict validation can frustrate students if validation is slow or overly sensitive (especially *"plain background"* in a hostel/corridor).
   - **Mitigation:** Run fast validation (< 300ms/photo), give clear instant feedback (*"Move to plain wall"*, *"Remove glasses"*, *"Too dark"*), and only retake the failed photo—never reset all 10.
2. **Glasses / Mask / Plain Background Detection (WP3):**
   - YuNet + SFace don't detect glasses/masks/background clutter out of the box.
   - **Mitigation:** Add lightweight OpenCV / MediaPipe checks in `recognition-engine/preprocessing/` (e.g., edge-density/glare around eye landmarks for glasses, lower-face landmark visibility for masks, background variance/segmentation for plain background).
3. **10-Photo Self-Consistency Check:**
   - Compare all 10 embeddings pairwise (or against their centroid) using `self_consistency_threshold: 0.50` before saving to DB. Prevents a student from sneaking a friend's face into their 10 photos.
4. **Cross-Section Fraud Detection (`D11`) Compatibility:**
   - Keep Tier-1 strictly matching **only** the opened class (as required by Contineo's matching rules). Keep Tier-2 Intruder Alert (`D11`) configurable (`fraud_detection.enabled`) so it can be toggled cleanly for demos.
