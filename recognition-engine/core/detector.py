"""
YuNet Face Detector (WP1 Single-Pass + WP2 12MP Tiled Classroom Detection)
==========================================================================
Implements Decision D12: preserves original 12MP camera pixels and uses
hybrid full-frame + 2x2 overlapping native-pixel tiles + NMS so 35x35 px
back-row faces remain detectable in 15-90 student classrooms.
"""

from typing import Any, Dict, List, Tuple
import cv2
import numpy as np


class YuNetDetector:
    """Wrapper around OpenCV Zoo YuNet (Apache 2.0)."""

    def __init__(self, model_path: str, cfg: Dict[str, Any]):
        det_cfg = cfg.get("recognition", {}).get("detection", {})
        self.model_path = model_path
        self.conf_thresh = float(det_cfg.get("confidence_threshold", 0.75))
        self.nms_thresh = float(det_cfg.get("nms_threshold", 0.30))

        tiling_cfg = det_cfg.get("tiling", {})
        self.tiling_enabled = bool(tiling_cfg.get("enabled", True))
        self.grid_rows, self.grid_cols = tiling_cfg.get("grid", [2, 2])
        self.overlap_ratio = float(tiling_cfg.get("overlap_ratio", 0.20))
        self.min_face_px = int(tiling_cfg.get("min_face_px", 24))

        self.detector = cv2.FaceDetectorYN.create(
            model=self.model_path,
            config="",
            input_size=(320, 320),
            score_threshold=self.conf_thresh,
            nms_threshold=self.nms_thresh,
            top_k=500,
        )

    def detect_single(self, bgr: np.ndarray) -> np.ndarray:
        """Run a single full-image detection pass at the image's native size."""
        h, w = bgr.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(bgr)
        if faces is None or len(faces) == 0:
            return np.empty((0, 15), dtype=np.float32)
        return faces

    def detect_classroom(self, bgr: np.ndarray) -> np.ndarray:
        """
        Hybrid full-frame + overlapping native-pixel tiled detection (D12).
        Returns deduplicated (N, 15) YuNet face rows in original image coordinates.
        """
        h, w = bgr.shape[:2]
        all_faces: List[np.ndarray] = []

        # 1. Full-frame pass (catches large front-row faces without tile-border cuts)
        full_faces = self.detect_single(bgr)
        if len(full_faces) > 0:
            all_faces.append(full_faces)

        # 2. Overlapping native-pixel tile pass (catches small back-row faces)
        if self.tiling_enabled and (w > 1280 or h > 960):
            for x0, y0, tile in self._generate_tiles(bgr):
                tile_faces = self.detect_single(tile)
                if len(tile_faces) == 0:
                    continue
                shifted = tile_faces.copy()
                # Shift bbox [0:2] and 5 landmarks [4:14] back to original image coords
                shifted[:, 0] += x0
                shifted[:, 1] += y0
                shifted[:, 4:14:2] += x0
                shifted[:, 5:14:2] += y0
                all_faces.append(shifted)

        if not all_faces:
            return np.empty((0, 15), dtype=np.float32)

        merged = np.vstack(all_faces)

        # Filter tiny noise boxes below min_face_px
        valid_mask = (merged[:, 2] >= self.min_face_px) & (merged[:, 3] >= self.min_face_px)
        merged = merged[valid_mask]
        if len(merged) == 0:
            return np.empty((0, 15), dtype=np.float32)

        # Deduplicate across full-frame + overlapping tiles via NMS
        boxes = merged[:, :4].tolist()
        scores = merged[:, 14].tolist()
        indices = cv2.dnn.NMSBoxes(boxes, scores, self.conf_thresh, self.nms_thresh)
        if len(indices) == 0:
            return np.empty((0, 15), dtype=np.float32)

        flat_idx = [int(i[0]) if isinstance(i, (list, tuple, np.ndarray)) else int(i) for i in indices]
        return merged[flat_idx]

    def _generate_tiles(self, bgr: np.ndarray) -> List[Tuple[int, int, np.ndarray]]:
        """Split image into overlapping grid tiles at 1:1 original pixels."""
        h, w = bgr.shape[:2]
        tile_w = int(np.ceil(w / self.grid_cols * (1.0 + self.overlap_ratio)))
        tile_h = int(np.ceil(h / self.grid_rows * (1.0 + self.overlap_ratio)))
        tile_w = min(w, tile_w)
        tile_h = min(h, tile_h)

        xs = np.linspace(0, max(0, w - tile_w), self.grid_cols, dtype=int) if self.grid_cols > 1 else [0]
        ys = np.linspace(0, max(0, h - tile_h), self.grid_rows, dtype=int) if self.grid_rows > 1 else [0]

        tiles = []
        for y0 in ys:
            for x0 in xs:
                tiles.append((int(x0), int(y0), bgr[y0 : y0 + tile_h, x0 : x0 + tile_w]))
        return tiles
