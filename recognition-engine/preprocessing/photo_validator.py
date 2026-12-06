"""
9-Rule Live Selfie Photo Validator (WP1 Enrolment)
==================================================
Enforces Contineo's Dec 2 WP1 validation rules fast (<300ms/photo):
  1. Exactly 1 face (reject 0 or >=2 faces)
  2. Brightness within configured range
  3. No blur (Laplacian variance on face ROI)
  4. Face large enough (>= min_face_size) & roughly centered
  5. No glasses (glare + frame edge heuristic around eye landmarks)
  6. No mask / covered face (lower-face skin continuity & contrast check)
  7. Plain, clean background (low edge/texture clutter outside face box)
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
import cv2
import numpy as np


@dataclass
class ValidationResult:
    valid: bool
    reason: str
    checks: Dict[str, bool] = field(default_factory=dict)
    metrics: Dict[str, Any] = field(default_factory=dict)
    face_row: Optional[np.ndarray] = None


class PhotoValidator:
    """Validates a single student enrolment selfie against Contineo WP1 rules."""

    def __init__(self, detector, cfg: Dict[str, Any]):
        self.detector = detector
        self.enrol_cfg = cfg.get("enrolment", {})

    def validate(self, bgr: np.ndarray) -> ValidationResult:
        h, w = bgr.shape[:2]
        checks: Dict[str, bool] = {}
        metrics: Dict[str, Any] = {"width": w, "height": h}

        # 1. Brightness check (global)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        mean_bright = float(np.mean(gray))
        b_min, b_max = self.enrol_cfg.get("brightness_range", [50, 210])
        metrics["brightness"] = round(mean_bright, 1)
        checks["brightness"] = b_min <= mean_bright <= b_max
        if not checks["brightness"]:
            msg = "Photo is too dark — move to a brighter spot." if mean_bright < b_min else "Photo is overexposed — avoid direct glare."
            return ValidationResult(False, msg, checks, metrics)

        # 2. Detect faces (single-image fast pass)
        faces = self.detector.detect_single(bgr)
        num_faces = len(faces)
        metrics["num_faces"] = num_faces
        checks["exact_one_face"] = num_faces == 1
        if num_faces == 0:
            return ValidationResult(False, "No face detected — look directly at the camera.", checks, metrics)
        if num_faces > 1:
            return ValidationResult(False, f"{num_faces} faces detected — only you should be in the frame.", checks, metrics)

        face = faces[0]
        fx, fy, fw, fh = [int(v) for v in face[:4]]
        fx, fy = max(0, fx), max(0, fy)
        fw, fh = min(w - fx, fw), min(h - fy, fh)
        metrics["face_box"] = [fx, fy, fw, fh]

        # 3. Face size check
        min_px = int(self.enrol_cfg.get("min_face_size", 112))
        checks["face_large_enough"] = min(fw, fh) >= min_px
        if not checks["face_large_enough"]:
            return ValidationResult(False, "Face is too far — move closer to the camera.", checks, metrics, face)

        # 4. Centering check (face center within central 60% of frame)
        if self.enrol_cfg.get("centered_face_check", True):
            cx = (fx + fw / 2.0) / w
            cy = (fy + fh / 2.0) / h
            checks["centered"] = (0.20 <= cx <= 0.80) and (0.15 <= cy <= 0.85)
            if not checks["centered"]:
                return ValidationResult(False, "Center your face inside the guide.", checks, metrics, face)

        # 5. Blur check (Laplacian variance on face ROI)
        face_gray = gray[fy : fy + fh, fx : fx + fw]
        blur_var = float(cv2.Laplacian(face_gray, cv2.CV_64F).var())
        blur_thresh = float(self.enrol_cfg.get("blur_threshold", 100.0))
        metrics["blur_variance"] = round(blur_var, 1)
        checks["no_blur"] = (not self.enrol_cfg.get("blur_detection", True)) or (blur_var >= blur_thresh)
        if not checks["no_blur"]:
            return ValidationResult(False, "Photo is blurry — hold the phone steady.", checks, metrics, face)

        # 6. No glasses check (eye-band high-frequency edge & specular glare)
        if self.enrol_cfg.get("no_glasses_check", True):
            checks["no_glasses"] = self._check_no_glasses(bgr, face, metrics)
            if not checks["no_glasses"]:
                return ValidationResult(False, "Glasses detected — please remove glasses and retake.", checks, metrics, face)

        # 7. No mask / covered face check (lower-face skin & contrast check)
        if self.enrol_cfg.get("no_mask_check", True):
            checks["no_mask"] = self._check_no_mask(bgr, face, metrics)
            if not checks["no_mask"]:
                return ValidationResult(False, "Face appears covered/masked — uncover nose and mouth.", checks, metrics, face)

        # 8. Plain background check (edge density outside face box)
        if self.enrol_cfg.get("plain_background_check", True):
            checks["plain_background"] = self._check_plain_background(gray, (fx, fy, fw, fh), metrics)
            if not checks["plain_background"]:
                return ValidationResult(False, "Background is cluttered — stand against a plain wall.", checks, metrics, face)

        # 9. Basic passive liveness / anti-spoof check
        if self.enrol_cfg.get("liveness_check", True):
            checks["liveness"] = self._check_passive_liveness(bgr, (fx, fy, fw, fh), metrics)
            if not checks["liveness"]:
                return ValidationResult(False, "Liveness check failed — avoid screen glare or printed photos.", checks, metrics, face)

        return ValidationResult(True, "Photo passed all checks.", checks, metrics, face)

    def check_liveness_pair(self, bgr1: np.ndarray, bgr2: np.ndarray) -> Dict[str, Any]:
        """
        Two-frame live camera liveness check: verifies slight natural head/landmark
        motion between two consecutive frames (defeats static photo spoofing).
        """
        f1 = self.detector.detect_single(bgr1)
        f2 = self.detector.detect_single(bgr2)
        if len(f1) != 1 or len(f2) != 1:
            return {"live": False, "reason": "Exactly one face required in both frames.", "motion_ratio": 0.0}

        lm1 = f1[0][4:14].reshape(5, 2)
        lm2 = f2[0][4:14].reshape(5, 2)
        eye_dist = max(10.0, float(np.linalg.norm(lm1[0] - lm1[1])))
        # Relative landmark shift normalized by inter-ocular distance
        rel1 = lm1 - lm1[2]  # relative to nose tip
        rel2 = lm2 - lm2[2]
        pose_delta = float(np.mean(np.linalg.norm(rel1 - rel2, axis=1)) / eye_dist)
        box_shift = float(np.linalg.norm(f1[0][:2] - f2[0][:2]) / eye_dist)
        motion = round(max(pose_delta, box_shift), 4)
        is_live = 0.015 <= motion <= 0.80
        reason = "Liveness verified." if is_live else "Hold live camera and move slightly (blink or turn head)."
        return {"live": is_live, "reason": reason, "motion_ratio": motion}

    @staticmethod
    def _check_passive_liveness(bgr: np.ndarray, face_box: tuple, metrics: Dict[str, Any]) -> bool:
        """Basic single-frame anti-spoof: reject heavy screen glare and flat printed textures."""
        fx, fy, fw, fh = face_box
        roi = bgr[fy : fy + fh, fx : fx + fw]
        if roi.size == 0:
            return False

        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        glare_ratio = float(np.mean(hsv[:, :, 2] >= 252))
        ycrcb = cv2.cvtColor(roi, cv2.COLOR_BGR2YCrCb)
        cr_std = float(np.std(ycrcb[:, :, 1]))
        metrics["glare_ratio"] = round(glare_ratio, 3)
        metrics["skin_cr_std"] = round(cr_std, 2)
        return (glare_ratio < 0.15) and (cr_std >= 2.0)

    @staticmethod
    def _check_no_glasses(bgr: np.ndarray, face: np.ndarray, metrics: Dict[str, Any]) -> bool:
        """Estimate glasses presence using bridge/eye-band horizontal+vertical edge density."""
        h, w = bgr.shape[:2]
        # YuNet landmarks: [4:6]=right_eye, [6:8]=left_eye
        re_x, re_y = face[4], face[5]
        le_x, le_y = face[6], face[7]
        eye_dist = max(10.0, float(np.hypot(le_x - re_x, le_y - re_y)))

        # Crop band spanning both eyes + nose bridge
        x1 = max(0, int(min(re_x, le_x) - 0.35 * eye_dist))
        x2 = min(w, int(max(re_x, le_x) + 0.35 * eye_dist))
        y1 = max(0, int(min(re_y, le_y) - 0.25 * eye_dist))
        y2 = min(h, int(max(re_y, le_y) + 0.25 * eye_dist))
        if x2 <= x1 or y2 <= y1:
            return True

        roi = cv2.cvtColor(bgr[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(roi, 60, 150)
        edge_ratio = float(np.mean(edges > 0))
        metrics["eye_edge_ratio"] = round(edge_ratio, 3)
        # Frames/glare create sharp edges around the eye bridge (>0.22)
        return edge_ratio < 0.22

    @staticmethod
    def _check_no_mask(bgr: np.ndarray, face: np.ndarray, metrics: Dict[str, Any]) -> bool:
        """Check lower-face skin-tone similarity against forehead/cheek region."""
        h, w = bgr.shape[:2]
        fx, fy, fw, fh = [int(v) for v in face[:4]]
        # Upper cheek/forehead reference vs lower mouth/chin region
        upper = bgr[max(0, fy + int(0.15 * fh)) : min(h, fy + int(0.40 * fh)), max(0, fx + int(0.25 * fw)) : min(w, fx + int(0.75 * fw))]
        lower = bgr[max(0, fy + int(0.60 * fh)) : min(h, fy + int(0.90 * fh)), max(0, fx + int(0.25 * fw)) : min(w, fx + int(0.75 * fw))]
        if upper.size == 0 or lower.size == 0:
            return True

        upper_hsv = cv2.cvtColor(upper, cv2.COLOR_BGR2HSV)
        lower_hsv = cv2.cvtColor(lower, cv2.COLOR_BGR2HSV)
        hue_diff = abs(float(np.mean(upper_hsv[:, :, 0])) - float(np.mean(lower_hsv[:, :, 0])))
        sat_diff = abs(float(np.mean(upper_hsv[:, :, 1])) - float(np.mean(lower_hsv[:, :, 1])))
        metrics["mask_hue_diff"] = round(hue_diff, 1)
        metrics["mask_sat_diff"] = round(sat_diff, 1)
        # Colored/surgical masks diverge strongly in hue/saturation from upper face skin
        return not (hue_diff > 28.0 and sat_diff > 35.0)

    @staticmethod
    def _check_plain_background(gray: np.ndarray, face_box: tuple, metrics: Dict[str, Any]) -> bool:
        """Check edge density outside the central person/face region."""
        h, w = gray.shape[:2]
        fx, fy, fw, fh = face_box
        mask = np.ones((h, w), dtype=np.uint8) * 255
        # Mask out expanded torso/head box
        px1 = max(0, fx - int(0.5 * fw))
        px2 = min(w, fx + int(1.5 * fw))
        py1 = max(0, fy - int(0.3 * fh))
        py2 = h
        mask[py1:py2, px1:px2] = 0

        bg_pixels = int(np.sum(mask > 0))
        if bg_pixels < 500:
            return True

        edges = cv2.Canny(gray, 50, 140)
        bg_edges = edges[mask > 0]
        bg_edge_ratio = float(np.mean(bg_edges > 0))
        metrics["bg_edge_ratio"] = round(bg_edge_ratio, 3)
        return bg_edge_ratio < 0.14
