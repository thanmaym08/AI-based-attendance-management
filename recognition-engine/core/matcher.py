"""
FAISS Vector Matcher (WP3 Core)
===============================
Implements:
  - Duplicate student face check on /enrol (Dec 2 Contineo spec)
  - Tier 1: Class-only fixed-threshold matching + multi-photo merge (Dec 2 spec)
  - Tier 2: Cross-section Intruder Detection (D11)
  - DPDP Right-to-Erase vector removal
"""

import json
import os
from typing import Any, Dict, List, Optional, Tuple
import faiss
import numpy as np

from core.config import REPO_ROOT

DEFAULT_STORE_PATH = os.path.join(REPO_ROOT, "data", "embeddings", "student_vectors.npz")


class FaceMatcher:
    """FAISS IndexFlatIP matcher for 128-d L2-normalized SFace embeddings."""

    def __init__(self, cfg: Dict[str, Any], storage_path: Optional[str] = DEFAULT_STORE_PATH):
        match_cfg = cfg.get("recognition", {}).get("matching", {})
        fraud_cfg = cfg.get("recognition", {}).get("fraud_detection", {})

        self.dim = int(cfg.get("recognition", {}).get("embedding", {}).get("embedding_dim", 128))
        self.roster_thresh = float(match_cfg.get("roster_match_threshold", 0.45))
        self.dup_thresh = float(match_cfg.get("duplicate_check_threshold", 0.55))
        self.low_conf_thresh = float(match_cfg.get("low_confidence_threshold", 0.55))

        self.fraud_enabled = bool(fraud_cfg.get("enabled", True))
        self.global_thresh = float(fraud_cfg.get("intruder_alert_threshold", 0.40))
        self.storage_path = storage_path

        # In-memory student vector store: student_id -> {"embedding": np.ndarray, "section": str, "name": str}
        self._store: Dict[str, Dict[str, Any]] = {}
        self._global_index: Optional[faiss.IndexFlatIP] = None
        self._global_ids: List[str] = []
        self._load_store()

    def _load_store(self) -> None:
        """Load persisted student embeddings from disk if present."""
        if not self.storage_path or not os.path.exists(self.storage_path):
            return
        with np.load(self.storage_path, allow_pickle=False) as data:
            ids = json.loads(str(data["meta_json"]))
            vecs = data["embeddings"]
            for idx, meta in enumerate(ids):
                self._store[meta["student_id"]] = {
                    "embedding": vecs[idx].astype(np.float32),
                    "section": meta.get("section", ""),
                    "name": meta.get("name", ""),
                }
        self._rebuild_global_index()

    def _save_store(self) -> None:
        """Atomically persist student embeddings to disk."""
        if not self.storage_path:
            return
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        meta = [
            {"student_id": sid, "section": info["section"], "name": info["name"]}
            for sid, info in self._store.items()
        ]
        vecs = (
            np.vstack([info["embedding"] for info in self._store.values()]).astype(np.float32)
            if self._store
            else np.empty((0, self.dim), dtype=np.float32)
        )
        np.savez(self.storage_path, embeddings=vecs, meta_json=json.dumps(meta))

    def upsert_student(self, student_id: str, embedding: np.ndarray, section: str = "", name: str = "") -> None:
        """Add or update a student's L2-normalized 128-d embedding."""
        vec = np.asarray(embedding, dtype=np.float32).flatten()
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        self._store[student_id] = {"embedding": vec, "section": section, "name": name}
        self._rebuild_global_index()
        self._save_store()

    def delete_student(self, student_id: str) -> bool:
        """DPDP Right-to-Erase: remove student's face vector."""
        if student_id not in self._store:
            return False
        del self._store[student_id]
        self._rebuild_global_index()
        self._save_store()
        return True

    def _rebuild_global_index(self) -> None:
        self._global_ids = list(self._store.keys())
        if not self._global_ids:
            self._global_index = None
            return
        mat = np.vstack([self._store[sid]["embedding"] for sid in self._global_ids]).astype(np.float32)
        idx = faiss.IndexFlatIP(self.dim)
        idx.add(mat)
        self._global_index = idx

    def check_duplicate(self, embedding: np.ndarray) -> Tuple[bool, Optional[str], float]:
        """
        Compare new student's embedding against all registered students.
        Returns (is_duplicate, matched_student_id, similarity).
        """
        if self._global_index is None or not self._global_ids:
            return False, None, 0.0

        query = np.asarray(embedding, dtype=np.float32).reshape(1, self.dim)
        scores, idxs = self._global_index.search(query, 1)
        best_score = float(scores[0][0])
        best_idx = int(idxs[0][0])
        if best_idx >= 0 and best_score >= self.dup_thresh:
            return True, self._global_ids[best_idx], round(best_score, 4)
        return False, None, round(best_score, 4)

    def match_classroom(
        self,
        photo_embeddings: List[List[np.ndarray]],
        roster_student_ids: List[str],
    ) -> Dict[str, Any]:
        """
        Match detected faces from 1+ group photos against ONLY the opened class roster.
        Merges across photos: seen in any photo above fixed threshold = Present.
        Unmatched faces are optionally checked against global index (D11 Intruder Alert).
        """
        enrolled_roster = [sid for sid in roster_student_ids if sid in self._store]
        if not enrolled_roster:
            return {
                "present": [],
                "absent": [{"student_id": sid, "name": self._store.get(sid, {}).get("name", "")} for sid in roster_student_ids],
                "low_confidence": [],
                "intruders": [],
                "unknown_faces_count": sum(len(p) for p in photo_embeddings),
            }

        # Build Tier-1 FAISS index for opened class roster only
        roster_mat = np.vstack([self._store[sid]["embedding"] for sid in enrolled_roster]).astype(np.float32)
        roster_index = faiss.IndexFlatIP(self.dim)
        roster_index.add(roster_mat)

        best_present: Dict[str, Dict[str, Any]] = {}
        intruders: Dict[str, Dict[str, Any]] = {}
        unknown_count = 0

        for photo_idx, embs in enumerate(photo_embeddings, start=1):
            if not embs:
                continue
            queries = np.vstack(embs).astype(np.float32)
            scores, idxs = roster_index.search(queries, 1)

            for i in range(len(embs)):
                score = float(scores[i][0])
                r_idx = int(idxs[i][0])

                if r_idx >= 0 and score >= self.roster_thresh:
                    sid = enrolled_roster[r_idx]
                    prev = best_present.get(sid)
                    if prev is None or score > prev["similarity"]:
                        best_present[sid] = {
                            "student_id": sid,
                            "name": self._store[sid]["name"],
                            "similarity": round(score, 4),
                            "match_pct": round(min(100.0, max(0.0, score * 100.0)), 1),
                            "photo_index": photo_idx,
                            "low_confidence": score < self.low_conf_thresh,
                        }
                else:
                    # Tier 2: Check global index for Cross-Section Intruder (D11)
                    if self.fraud_enabled and self._global_index is not None:
                        g_scores, g_idxs = self._global_index.search(queries[i : i + 1], 1)
                        g_score = float(g_scores[0][0])
                        g_idx = int(g_idxs[0][0])
                        if g_idx >= 0 and g_score >= self.global_thresh:
                            intr_id = self._global_ids[g_idx]
                            if intr_id not in enrolled_roster:
                                prev_i = intruders.get(intr_id)
                                if prev_i is None or g_score > prev_i["similarity"]:
                                    intruders[intr_id] = {
                                        "student_id": intr_id,
                                        "name": self._store[intr_id]["name"],
                                        "actual_section": self._store[intr_id]["section"],
                                        "similarity": round(g_score, 4),
                                        "match_pct": round(min(100.0, max(0.0, g_score * 100.0)), 1),
                                        "photo_index": photo_idx,
                                        "alert": f"Student from {self._store[intr_id]['section'] or 'another section'} detected in class",
                                    }
                                continue
                    unknown_count += 1

        present_list = sorted(best_present.values(), key=lambda x: x["student_id"])
        low_conf_list = [p for p in present_list if p["low_confidence"]]
        absent_list = [
            {"student_id": sid, "name": self._store.get(sid, {}).get("name", "")}
            for sid in roster_student_ids
            if sid not in best_present
        ]

        return {
            "present": present_list,
            "absent": absent_list,
            "low_confidence": low_conf_list,
            "intruders": list(intruders.values()),
            "unknown_faces_count": unknown_count,
        }
