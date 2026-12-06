# 📊 WP3 (ML & Computer Vision) — Live Progress Chart

> **Last Updated:** 6 December 2026  
> **Owner:** ML / CV Engineer (You)  
> **Branch:** `feature/wp3-recognition-engine`  

---

## 🎯 Two Views of Progress (Honest Breakdown)

| Scope | Progress | What It Means |
| :--- | :---: | :--- |
| **Core ML Coding (`ML-01` – `ML-08`)** | **7 / 8 (87.5%)** | The core Python + YuNet + SFace + FAISS + FastAPI software pipeline is built (ahead of Gate 1 schedule!). |
| **Full 12-Week ML Scope (Code + Real Data + Gates + Pilot + Jury)** | **~40%** | Code exists, **but** still needs real-face calibration, DB persistence with WP4, Gate 2 (`≥90%`), Gate 3 (`≥95%`), Live Pilot, and Jury Viva. |

---

## 1. Visual Progress Chart

```mermaid
xychart-beta
    title "12-Week ML Roadmap Completion (%)"
    x-axis ["G1 Arch/Code", "Real Selfies", "DB Persist", "G2 >=90%", "G3 >=95%", "Live Pilot", "Jury Report"]
    y-axis "Completion %" 0 --> 100
    bar [95, 10, 0, 0, 0, 0, 0]
```

```mermaid
flowchart LR
    subgraph Done["✅ Built (Core Pipeline — 7/8 Coding Tasks)"]
        M1["ML-01..03\nConfig & ONNX Models"] --> M2["ML-04..07\nValidator, Tiled YuNet,\nSFace, FAISS, FastAPI"]
    end

    subgraph Next["🔄 Next: Calibration & Persistence (Weeks 2-5)"]
        M3["ML-08a\nTest on Real Selfies &\nClassroom Photos"]
        M4["ML-08b\nConnect FAISS Vectors\nto WP4 Shared DB"]
    end

    subgraph Gates["🏁 Competition Milestones (Weeks 6-12)"]
        G2["Week 6: Gate 2\n>=90% Hidden Test"]
        G3["Week 8: Gate 3\n>=95% Acc, <1% FP"]
        P["Weeks 9-12\nPilot, Report & Viva"]
    end

    M2 --> M3 --> M4 --> G2 --> G3 --> P

    style M1 fill:#2e7d32,color:#fff
    style M2 fill:#2e7d32,color:#fff
    style M3 fill:#f9a825,color:#000
    style M4 fill:#f9a825,color:#000
    style G2 fill:#1565c0,color:#fff
    style G3 fill:#1565c0,color:#fff
    style P fill:#6a1b9a,color:#fff
```

---

## 2. Core Coding Tasks (`ML-01` – `ML-08`)

| Task ID | Module / File | Status | Progress | Verified By |
| :--- | :--- | :--- | :---: | :--- |
| **ML-01** | `config/engine_config.yaml`, `Dockerfile` | ✅ Done | 100% | Config loader + Docker multi-stage |
| **ML-02** | `docs/decisions/D11..D14` | ✅ Done | 100% | Reviewed & synced with Dec 2 spec |
| **ML-03** | `models/face_detection_yunet_2023mar.onnx` & `face_recognition_sface_2021dec.onnx` | ✅ Done | 100% | Apache 2.0 verified, downloaded |
| **ML-04** | `recognition-engine/preprocessing/image_utils.py` & `photo_validator.py` | ✅ Done (needs real-face tuning) | 95% | `pytest`: 9-rule check + passive & 2-frame liveness |
| **ML-05** | `recognition-engine/core/detector.py` | ✅ Done (benchmarked 2.79s/12MP) | 95% | YuNet single + `2×2` tiling + NMS (`~8.4s` for 3 photos) |
| **ML-06** | `recognition-engine/core/recognizer.py` | ✅ Done | 100% | `pytest`: SFace 128-d + self-consistency |
| **ML-07** | `recognition-engine/core/matcher.py` & `api/main.py` | ✅ Done (disk `.npz` persistence) | 100% | `pytest`: FAISS duplicate, persistence reload, merge, D11 intruder |
| **ML-08** | Live Photo Benchmarks (`15–90` students) & Threshold Tuning | 🔄 Pending real photos | 20% | CPU latency benchmarked; waiting for sample classroom photos |

---

## 3. Latest Automated Verification & Benchmarks
- **Pytest:** `pytest recognition-engine/tests/test_wp3_pipeline.py -v` → **4 passed in 5.23s** (6 Dec 2026)
  - `test_models_load_and_detect_empty` ✅
  - `test_self_consistency_check` ✅
  - `test_faiss_matcher_roster_merge_and_intruder` ✅ (includes `.npz` disk persistence reload)
  - `test_fastapi_endpoints` ✅ (includes `/validate-photo` & `/validate-liveness-pair`)
- **12MP Latency Benchmark (CPU):** `det.detect_classroom(4000×3000)` → **2.79s per 12MP photo** (**~8.37s for 3 photos**, well under the 15s optimization target & 60s total budget)

## 4. Remaining 12-Week ML Deliverables (Not Started Yet)
- [ ] **Real-Face Validation Calibration:** Tune glasses, mask, blur, and plain-background thresholds on real selfies so valid students aren't rejected.
- [ ] **WP4 Shared SQL Sync:** Hook persisted `.npz` vector store to WP4's Percona MySQL / shared DB schema.
- [ ] **Gate 2 (Week 6):** Hidden test set run (`≥ 90%` accuracy).
- [ ] **Gate 3 (Week 8):** Full integration + Docker verification (`≥ 95%` accuracy, `< 1%` false marks, `< 60s`).
- [ ] **Weeks 9–12:** Pilot accuracy report (by class size & lighting) + Tech stack justification for Jury Viva.
