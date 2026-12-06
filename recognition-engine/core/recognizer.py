"""
SFace Face Recognizer (OpenCV Zoo — Apache 2.0)
===============================================
Extracts L2-normalized 128-d face embeddings from aligned crops and
verifies 10-photo enrolment self-consistency (Dec 2 Contineo spec).
"""

from typing import Tuple
import cv2
import numpy as np


class SFaceRecognizer:
    """Wrapper around OpenCV Zoo SFace (Apache 2.0)."""

    def __init__(self, model_path: str):
        self.recognizer = cv2.FaceRecognizerSF.create(model=model_path, config="")

    def extract_embedding(self, bgr: np.ndarray, face_row: np.ndarray) -> np.ndarray:
        """
        Align face using 5-point landmarks from original-resolution image,
        extract 128-d SFace feature vector, and L2-normalize for cosine similarity.
        """
        aligned = self.recognizer.alignCrop(bgr, face_row)
        feat = self.recognizer.feature(aligned)
        vec = feat.flatten().astype(np.float32)
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec

    @staticmethod
    def average_embeddings(embeddings: np.ndarray) -> np.ndarray:
        """Compute L2-normalized centroid embedding across multiple selfies."""
        mean_vec = np.mean(embeddings, axis=0).astype(np.float32)
        norm = float(np.linalg.norm(mean_vec))
        if norm > 0:
            mean_vec /= norm
        return mean_vec

    @staticmethod
    def check_self_consistency(
        embeddings: np.ndarray, threshold: float = 0.50
    ) -> Tuple[bool, float, int]:
        """
        Verify all N enrolment photos belong to the same student (Dec 2 spec).
        Returns (all_consistent, min_similarity, worst_photo_index).
        """
        if len(embeddings) < 2:
            return True, 1.0, -1

        centroid = SFaceRecognizer.average_embeddings(embeddings)
        sims = embeddings @ centroid  # Cosine similarity (both L2-normalized)
        min_idx = int(np.argmin(sims))
        min_sim = float(sims[min_idx])
        return min_sim >= threshold, round(min_sim, 4), min_idx
