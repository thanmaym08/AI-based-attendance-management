# 📸 Original Camera Pixel Clarity — Design Document

> **Decision ID:** D12  
> **Date:** 1 December 2026  
> **Status:** ✅ Approved  
> **Priority:** Critical — directly governs back-row accuracy (≥ 95% target)

---

## Problem

In a 40–60 student classroom (8 rows deep), a 12MP camera photo (`4000 × 3000` pixels) gives:
- **Front-row faces:** ~200×200 to 300×300 px
- **Back-row faces (Row 7–8):** only **~35×35 px**

If any layer in the pipeline downscales the image (e.g., mobile compression to 1080p, or server resize to `1920px` / `320×320`):
- A `1920×1440` downscale shrinks a 35×35 face to **~17×17 px** (unrecognizable by SFace)
- A `320×320` detector input shrinks it to **~2.8×2.8 px** (completely invisible to YuNet)

## Solution: End-to-End Original Pixel Preservation

### 1. Mobile Capture Contract (WP2 — Faculty App)
| Setting | Requirement | Why |
| :--- | :--- | :--- |
| Camera Resolution | `ResolutionPreset.max` (native 12MP sensor) | Never cap to 720p/1080p |
| Dimension Resize | **Disabled** (0 downscaling) | Preserve 4000×3000 original pixels |
| Encoding Format | JPEG Quality **95** (no PNG overhead, visually lossless) | ~3–5 MB/photo (3 photos ≈ 10–15 MB total, fast upload on 4G/Wi-Fi) |
| EXIF Orientation | Preserve EXIF or lossless rotate before upload | Prevents upside-down/sideways face detection failures |

### 2. Server Ingestion & Preprocessing (WP3 / WP4)
- **Zero downscaling** (`preprocessing.resize.enabled: false` in `config/engine_config.yaml`)
- **Max upload size:** raised to **50 MB** per request (handles 3× high-res 12MP photos)
- **EXIF auto-orient:** applied immediately on decode (`ImageOps.exif_transpose` / OpenCV orientation check)

### 3. Tiled Multi-Scale Detection (WP3 — Recognition Engine)
Running a detector at `320×320` loses back-row faces, while running a single raw `4000×3000` pass can still struggle with scale variance. We use **Hybrid Full-Frame + Overlapping Tile Detection**:

1. **Full-Frame Pass:** Detects large/medium faces (Rows 1–4) cleanly without tile-border cuts.
2. **2×2 Overlapping Native-Pixel Tiles (20% overlap):** Feeds 1:1 original-pixel crops (~`2400×1800` each) directly into YuNet so 35×35 back-row faces remain full-sized **35×35 px** during detection.
3. **Coordinate Merge + NMS:** Maps all bounding boxes back to original `4000×3000` coordinates and runs Non-Max Suppression (`nms_threshold: 0.3`).
4. **High-Quality Crop Upscaling:** Extracts each face from the **original 12MP image** and upscales to `112×112` using `cv2.INTER_LANCZOS4` before passing to SFace.

## Bandwidth & Latency Check (< 60s Target)

| Stage | Estimated Time (3× 12MP Photos) |
| :--- | :--- |
| Mobile upload (3 × 4 MB = 12 MB on 20 Mbps Wi-Fi/4G) | ~5–8 s |
| Decode + EXIF + CLAHE | ~1–2 s |
| YuNet (1 full-frame + 4 tiles per photo) | ~3–6 s (CPU) / <1 s (GPU) |
| SFace embedding extraction (60 faces) | ~1–2 s |
| FAISS Two-Tier Matching + Multi-Photo Merge | <0.1 s |
| **Total End-to-End** | **~10–18 s** (well under **60s** target) |
