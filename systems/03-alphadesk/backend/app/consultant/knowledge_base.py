"""Zero-dependency TF-IDF / Cosine RAG retriever over AlphaDesk's curated Quant Knowledge Base."""

from __future__ import annotations

from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class QuantKnowledgeBase:
    """Indexes curated quantitative trading markdown references for instant grounded retrieval."""

    def __init__(self, kb_dir: Path | None = None) -> None:
        self.kb_dir = kb_dir or (Path(__file__).resolve().parents[2] / "knowledge_base")
        self.chunks: list[dict[str, str]] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        self._load_and_index()

    def _load_and_index(self) -> None:
        if not self.kb_dir.exists():
            return
        for md_path in sorted(self.kb_dir.glob("*.md")):
            text = md_path.read_text(encoding="utf-8")
            sections = [s.strip() for s in text.split("\n## ") if s.strip()]
            title = md_path.stem.replace("_", " ").title()
            for idx, sec in enumerate(sections):
                content = sec if idx == 0 else f"## {sec}"
                self.chunks.append(
                    {
                        "source": md_path.name,
                        "title": title,
                        "content": content,
                    }
                )
        if self.chunks:
            self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self._matrix = self._vectorizer.fit_transform([c["content"] for c in self.chunks])

    def search(self, query: str, top_k: int = 3) -> list[dict[str, str | float]]:
        if not self.chunks or self._vectorizer is None or self._matrix is None:
            return []
        q_vec = self._vectorizer.transform([query])
        sims = cosine_similarity(q_vec, self._matrix)[0]
        top_indices = sims.argsort()[::-1][:top_k]
        results: list[dict[str, str | float]] = []
        for idx in top_indices:
            score = float(sims[idx])
            if score > 0.01:
                c = self.chunks[int(idx)]
                results.append(
                    {
                        "source": c["source"],
                        "title": c["title"],
                        "content": c["content"],
                        "score": round(score, 4),
                    }
                )
        return results
