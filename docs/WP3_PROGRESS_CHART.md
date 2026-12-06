# 📊 WP3 (ML & Computer Vision) — Live Progress Chart

> **Last Updated:** 6 December 2026  
> **Owner:** ML / CV Engineer (You)  
> **Branch:** `feature/wp3-recognition-engine`  
> **Overall WP3 Core Completion:** **87.5% (7 / 8 tasks complete)** — ready for real classroom photo benchmarking (`ML-08`)

---

## 1. Visual Progress Chart

```mermaid
xychart-beta
    title "WP3 Module Completion (%)"
    x-axis ["Scaffold", "Models", "Validator", "Detector", "Recognizer", "FAISS Match", "FastAPI", "Benchmarks"]
    y-axis "Completion %" 0 --> 100
    bar [100, 100, 100, 100, 100, 100, 100, 15]
```

```mermaid
flowchart LR
    M1["✅ ML-01\nScaffold & Config\n100%"] --> M2["✅ ML-02\nD11-D14 Design\n100%"]
    M2 --> M3["✅ ML-03\nYuNet + SFace Models\n100%"]
    M3 --> M4["✅ ML-04\n9-Rule Validator\n100%"]
    M4 --> M5["✅ ML-05\n2x2 Tiled Detector\n100%"]
    M5 --> M6["✅ ML-06\nSFace + Consistency\n100%"]
    M6 --> M7["✅ ML-07\nFAISS + Intruder\n100%"]
    M7 --> M8["🔄 ML-08\nLive Photo Benchmarks\nNext Step"]

    style M1 fill:#2e7d32,color:#fff
    style M2 fill:#2e7d32,color:#fff
    style M3 fill:#2e7d32,color:#fff
    style M4 fill:#2e7d32,color:#fff
    style M5 fill:#2e7d32,color:#fff
    style M6 fill:#2e7d32,color:#fff
    style M7 fill:#2e7d32,color:#fff
    style M8 fill:#f9a825,color:#000
```

---

## 2. Detailed Module Status

| Task ID | Module / File | Status | Progress | Verified By |
| :--- | :--- | :--- | :---: | :--- |
| **ML-01** | `config/engine_config.yaml`, `Dockerfile` | ✅ Done | 100% | Config loader + Docker multi-stage |
| **ML-02** | `docs/decisions/D11..D14` | ✅ Done | 100% | Reviewed & synced with Dec 2 spec |
| **ML-03** | `models/face_detection_yunet_2023mar.onnx` & `face_recognition_sface_2021dec.onnx` | ✅ Done | 100% | Apache 2.0 verified, downloaded |
| **ML-04** | `recognition-engine/preprocessing/image_utils.py` & `photo_validator.py` | ✅ Done | 100% | `pytest`: brightness, blur, 1-face, glasses, mask, plain bg |
| **ML-05** | `recognition-engine/core/detector.py` | ✅ Done | 100% | YuNet single + `2×2` native-pixel tiling + NMS |
| **ML-06** | `recognition-engine/core/recognizer.py` | ✅ Done | 100% | `pytest`: SFace 128-d + 10-photo self-consistency |
| **ML-07** | `recognition-engine/core/matcher.py` & `api/main.py` | ✅ Done | 100% | `pytest`: FAISS duplicate check, multi-photo merge, D11 intruder, DPDP erase |
| **ML-08** | Accuracy & Latency Benchmark (`15–90` students) | 🔄 Next | 15% | Waiting for sample classroom / teammate photos |

---

## 3. Latest Automated Verification
- **Command:** `pytest recognition-engine/tests/test_wp3_pipeline.py -v`
- **Result:** **4 passed in 10.20s** (6 Dec 2026)
  - `test_models_load_and_detect_empty` ✅
  - `test_self_consistency_check` ✅
  - `test_faiss_matcher_roster_merge_and_intruder` ✅
  - `test_fastapi_endpoints` ✅
