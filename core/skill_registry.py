"""Load registry.yaml, embed mô tả skill, retrieve ứng viên theo cosine. Hot-reload theo mtime."""
import yaml
import numpy as np
from pathlib import Path
from langchain_huggingface import HuggingFaceEmbeddings

import config


class SkillRegistry:
    def __init__(self, path: Path = config.REGISTRY_PATH, embed_model: str = config.EMBED_MODEL):
        self.path = Path(path)
        self.embeddings = HuggingFaceEmbeddings(model_name=embed_model)
        self._mtime = None
        self.skills: list[dict] = []
        self._matrix: np.ndarray | None = None
        self._doc_to_skill: list[int] = []
        self.reload()

    # ---- hot reload ----
    def _changed(self) -> bool:
        m = self.path.stat().st_mtime
        return m != self._mtime

    def maybe_reload(self):
        if self._changed():
            self.reload()

    def reload(self):
        with open(self.path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        self.skills = [s for s in (data.get("skills") or []) if s.get("checkpoint")]
        self._mtime = self.path.stat().st_mtime
        if self.skills:
            all_docs = []
            self._doc_to_skill = []
            for i, s in enumerate(self.skills):
                for ex in self._skill_examples(s):
                    all_docs.append(ex)
                    self._doc_to_skill.append(i)
            vecs = self.embeddings.embed_documents(all_docs)
            self._matrix = self._l2norm(np.array(vecs, dtype=np.float32))
        else:
            self._matrix = None
            self._doc_to_skill = []
        print(f"[registry] nạp {len(self.skills)} skill: {[s['id'] for s in self.skills]}")

    @staticmethod
    def _skill_examples(s: dict) -> list[str]:
        f = s.get("frame", {})
        base = [
            s["canonical_prompt"],
            " ".join(filter(None, [f.get("action"), f.get("object"), f.get("target")])),
        ]
        return base + s.get("vi_examples", [])

    @staticmethod
    def _l2norm(m: np.ndarray) -> np.ndarray:
        n = np.linalg.norm(m, axis=-1, keepdims=True)
        return m / np.clip(n, 1e-8, None)

    # ---- retrieve ----
    def retrieve(self, query: str, k: int = config.RETRIEVE_K) -> list[dict]:
        self.maybe_reload()
        if self._matrix is None:
            return []
        q = self._l2norm(np.array([self.embeddings.embed_query(query)], dtype=np.float32))
        scores = (self._matrix @ q.T).ravel()

        skill_scores: dict[int, float] = {}
        for doc_idx, score in enumerate(scores):
            skill_idx = self._doc_to_skill[doc_idx]
            if skill_idx not in skill_scores or score > skill_scores[skill_idx]:
                skill_scores[skill_idx] = float(score)

        ranked = sorted(skill_scores.items(), key=lambda x: -x[1])[:k]
        return [{"skill": self.skills[i], "score": s} for i, s in ranked]

    def get(self, skill_id: str) -> dict | None:
        return next((s for s in self.skills if s["id"] == skill_id), None)
