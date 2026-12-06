"""
Contineo AI Attendance — Recognition Engine API
================================================
FastAPI application for WP1 photo validation, student enrolment,
WP2 classroom recognition, and DPDP Right-to-Erase.
"""

from contextlib import asynccontextmanager
import logging
import time
from typing import List
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import numpy as np

from core.config import get_model_path, load_config
from core.detector import YuNetDetector
from core.matcher import FaceMatcher
from core.recognizer import SFaceRecognizer
from preprocessing.image_utils import apply_clahe, decode_image_with_exif
from preprocessing.photo_validator import PhotoValidator

logger = logging.getLogger("recognition-engine")
ml_state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load config, YuNet, SFace, and FAISS matcher once on startup."""
    cfg = load_config()
    yunet_path = get_model_path("face_detection_yunet_2023mar.onnx")
    sface_path = get_model_path("face_recognition_sface_2021dec.onnx")

    detector = YuNetDetector(yunet_path, cfg)
    recognizer = SFaceRecognizer(sface_path)
    validator = PhotoValidator(detector, cfg)
    matcher = FaceMatcher(cfg)

    ml_state["cfg"] = cfg
    ml_state["detector"] = detector
    ml_state["recognizer"] = recognizer
    ml_state["validator"] = validator
    ml_state["matcher"] = matcher
    logger.info("YuNet, SFace, PhotoValidator, and FAISS Matcher loaded.")
    yield
    ml_state.clear()


app = FastAPI(
    title="Contineo AI Attendance — Recognition Engine",
    description="WP3: Photo Validation, YuNet Tiled Detection, SFace Embeddings & FAISS Matching",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return {"status": "alive"}


@app.get("/ready")
async def readiness_check():
    if "matcher" not in ml_state:
        raise HTTPException(status_code=503, detail="Models not loaded yet")
    return {"status": "ready", "models_loaded": ["yunet", "sface", "faiss"]}


@app.post("/validate-photo")
async def validate_single_photo(photo: UploadFile = File(...)):
    """WP1: Fast (<300ms) 9-rule live selfie validator."""
    raw = await photo.read()
    try:
        bgr = decode_image_with_exif(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    res = ml_state["validator"].validate(bgr)
    return {
        "valid": res.valid,
        "reason": res.reason,
        "checks": res.checks,
        "metrics": res.metrics,
    }


@app.post("/validate-liveness-pair")
async def validate_liveness_pair(
    frame1: UploadFile = File(...),
    frame2: UploadFile = File(...),
):
    """WP1: Verify slight live-camera motion between 2 frames (anti-spoof)."""
    raw1, raw2 = await frame1.read(), await frame2.read()
    try:
        bgr1 = decode_image_with_exif(raw1)
        bgr2 = decode_image_with_exif(raw2)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ml_state["validator"].check_liveness_pair(bgr1, bgr2)


@app.post("/enrol")
async def enrol_student(
    student_id: str = Form(...),
    name: str = Form(""),
    section: str = Form(""),
    photos: List[UploadFile] = File(...),
):
    """
    WP1: Validate all N selfies (default 10), verify self-consistency
    across all photos, check for duplicate face in DB, store vector ONLY,
    and discard raw image bytes immediately (DPDP Act).
    """
    cfg = ml_state["cfg"]
    required = int(cfg.get("enrolment", {}).get("required_photos", 10))
    if len(photos) != required:
        raise HTTPException(
            status_code=400,
            detail=f"Exactly {required} valid live photos are required (received {len(photos)}).",
        )

    embeddings = []
    for idx, upload in enumerate(photos, start=1):
        raw = await upload.read()
        bgr = decode_image_with_exif(raw)
        val = ml_state["validator"].validate(bgr)
        if not val.valid or val.face_row is None:
            raise HTTPException(
                status_code=400,
                detail=f"Photo #{idx} failed validation: {val.reason}",
            )
        emb = ml_state["recognizer"].extract_embedding(bgr, val.face_row)
        embeddings.append(emb)
        del raw, bgr  # Discard raw photo immediately (DPDP)

    emb_mat = np.vstack(embeddings)
    sc_thresh = float(cfg.get("recognition", {}).get("matching", {}).get("self_consistency_threshold", 0.50))
    if cfg.get("enrolment", {}).get("self_consistency_check", True):
        ok, min_sim, worst_idx = ml_state["recognizer"].check_self_consistency(emb_mat, sc_thresh)
        if not ok:
            raise HTTPException(
                status_code=400,
                detail=f"Photo #{worst_idx + 1} does not match the other selfies (similarity={min_sim}).",
            )

    centroid = ml_state["recognizer"].average_embeddings(emb_mat)
    if cfg.get("enrolment", {}).get("duplicate_face_check", True):
        is_dup, dup_id, dup_sim = ml_state["matcher"].check_duplicate(centroid)
        if is_dup:
            raise HTTPException(
                status_code=409,
                detail=f"Face already registered under student_id={dup_id} (similarity={dup_sim}).",
            )

    ml_state["matcher"].upsert_student(student_id, centroid, section=section, name=name)
    return {
        "status": "enrolled",
        "student_id": student_id,
        "photos_processed": len(photos),
        "embedding_dim": int(centroid.shape[0]),
    }


@app.post("/recognize")
async def recognize_classroom(
    roster_student_ids: str = Form(..., description="Comma-separated student USNs in opened class"),
    photos: List[UploadFile] = File(...),
):
    """
    WP2: Detect faces in 1+ original-resolution classroom photos (D12),
    match only against opened class roster (with optional D11 intruder alert),
    merge across photos, and return Present (USN + match %) & Absent (USN).
    """
    t0 = time.perf_counter()
    roster = [s.strip() for s in roster_student_ids.split(",") if s.strip()]
    if not roster:
        raise HTTPException(status_code=400, detail="roster_student_ids cannot be empty.")

    cfg = ml_state["cfg"]
    clahe_cfg = cfg.get("preprocessing", {}).get("clahe", {})
    use_clahe = bool(clahe_cfg.get("enabled", True))
    clip = float(clahe_cfg.get("clip_limit", 2.0))
    grid = tuple(clahe_cfg.get("tile_grid_size", [8, 8]))

    photo_embeddings: List[List[np.ndarray]] = []
    total_faces = 0

    for upload in photos:
        raw = await upload.read()
        bgr = decode_image_with_exif(raw)
        det_input = apply_clahe(bgr, clip, grid) if use_clahe else bgr
        faces = ml_state["detector"].detect_classroom(det_input)

        embs = []
        for face in faces:
            embs.append(ml_state["recognizer"].extract_embedding(bgr, face))
        photo_embeddings.append(embs)
        total_faces += len(embs)
        del raw, bgr, det_input

    result = ml_state["matcher"].match_classroom(photo_embeddings, roster)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "total_faces_detected": total_faces,
        "present_count": len(result["present"]),
        "absent_count": len(result["absent"]),
        "processing_time_ms": elapsed_ms,
        **result,
    }


@app.delete("/students/{student_id}")
async def erase_student_biometrics(student_id: str):
    """DPDP Act Right-to-Erase: delete student face vector."""
    deleted = ml_state["matcher"].delete_student(student_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found.")
    return {"status": "erased", "student_id": student_id}
