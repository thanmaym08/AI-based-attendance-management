"""Automated unit & API tests for WP3 Recognition Engine."""

import os
import sys
import cv2
import numpy as np
from fastapi.testclient import TestClient

ENGINE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ENGINE_ROOT not in sys.path:
    sys.path.insert(0, ENGINE_ROOT)

from core.config import get_model_path, load_config
from core.detector import YuNetDetector
from core.matcher import FaceMatcher
from core.recognizer import SFaceRecognizer
from preprocessing.photo_validator import PhotoValidator
from api.main import app


def _unit_vec(seed: int, dim: int = 128) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(dim,)).astype(np.float32)
    return v / np.linalg.norm(v)


def test_models_load_and_detect_empty():
    cfg = load_config()
    det = YuNetDetector(get_model_path("face_detection_yunet_2023mar.onnx"), cfg)
    rec = SFaceRecognizer(get_model_path("face_recognition_sface_2021dec.onnx"))
    val = PhotoValidator(det, cfg)

    blank = np.full((480, 640, 3), 120, dtype=np.uint8)
    faces = det.detect_single(blank)
    assert len(faces) == 0

    res = val.validate(blank)
    assert res.valid is False
    assert res.checks["brightness"] is True
    assert res.checks["exact_one_face"] is False

    dark = np.zeros((480, 640, 3), dtype=np.uint8)
    res_dark = val.validate(dark)
    assert res_dark.valid is False
    assert res_dark.checks["brightness"] is False
    assert rec is not None


def test_self_consistency_check():
    base = _unit_vec(1)
    good_batch = np.vstack([base + np.random.default_rng(i).normal(0, 0.02, 128) for i in range(10)]).astype(np.float32)
    good_batch /= np.linalg.norm(good_batch, axis=1, keepdims=True)
    ok, min_sim, _ = SFaceRecognizer.check_self_consistency(good_batch, threshold=0.50)
    assert ok is True
    assert min_sim >= 0.50

    bad_batch = good_batch.copy()
    bad_batch[9] = _unit_vec(999)  # Imposter 10th photo
    ok_bad, _, worst_idx = SFaceRecognizer.check_self_consistency(bad_batch, threshold=0.50)
    assert ok_bad is False
    assert worst_idx == 9


def test_faiss_matcher_roster_merge_and_intruder(tmp_path):
    cfg = load_config()
    store_file = str(tmp_path / "student_vectors.npz")
    matcher = FaceMatcher(cfg, storage_path=store_file)

    v1 = _unit_vec(10)
    v2 = _unit_vec(20)
    v_intruder = _unit_vec(30)

    matcher.upsert_student("1BM24MC001", v1, section="MCA-A", name="Anil")
    matcher.upsert_student("1BM24MC002", v2, section="MCA-A", name="Priya")
    matcher.upsert_student("1BM24MC099", v_intruder, section="MCA-B", name="Rahul")

    # Persistence check: reload a fresh FaceMatcher from the saved .npz file
    reloaded = FaceMatcher(cfg, storage_path=store_file)
    is_dup_reloaded, dup_id_reloaded, _ = reloaded.check_duplicate(v1)
    assert is_dup_reloaded is True
    assert dup_id_reloaded == "1BM24MC001"

    # Duplicate check
    is_dup, dup_id, _ = matcher.check_duplicate(v1)
    assert is_dup is True
    assert dup_id == "1BM24MC001"

    is_dup_new, _, _ = matcher.check_duplicate(_unit_vec(40))
    assert is_dup_new is False

    # Multi-photo merge: Anil in photo 1, Priya + Intruder Rahul in photo 2
    # v_missing not in any photo -> Absent
    matcher.upsert_student("1BM24MC003", _unit_vec(50), section="MCA-A", name="Kiran")
    res = matcher.match_classroom(
        photo_embeddings=[[v1], [v2, v_intruder]],
        roster_student_ids=["1BM24MC001", "1BM24MC002", "1BM24MC003"],
    )

    present_ids = {p["student_id"] for p in res["present"]}
    absent_ids = {a["student_id"] for a in res["absent"]}
    intruder_ids = {i["student_id"] for i in res["intruders"]}

    assert present_ids == {"1BM24MC001", "1BM24MC002"}
    assert absent_ids == {"1BM24MC003"}
    assert intruder_ids == {"1BM24MC099"}

    # DPDP Right-to-Erase
    assert matcher.delete_student("1BM24MC001") is True
    assert matcher.delete_student("1BM24MC001") is False


def test_fastapi_endpoints():
    with TestClient(app) as client:
        r_health = client.get("/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "alive"

        r_ready = client.get("/ready")
        assert r_ready.status_code == 200
        assert r_ready.json()["status"] == "ready"

        blank = np.full((480, 640, 3), 120, dtype=np.uint8)
        ok, buf = cv2.imencode(".jpg", blank)
        assert ok
        r_val = client.post("/validate-photo", files={"photo": ("test.jpg", buf.tobytes(), "image/jpeg")})
        assert r_val.status_code == 200
        assert r_val.json()["valid"] is False

        r_live = client.post(
            "/validate-liveness-pair",
            files={
                "frame1": ("f1.jpg", buf.tobytes(), "image/jpeg"),
                "frame2": ("f2.jpg", buf.tobytes(), "image/jpeg"),
            },
        )
        assert r_live.status_code == 200
        assert r_live.json()["live"] is False
