"""Small deterministic lexical ranker trained from request-level supervision.

This model uses only the observed query and candidate catalogue text at runtime.
Training examples are full-request target labels; prefix labels are not implied.
"""

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path


_TOKEN = re.compile(r"[a-z0-9]+")


def _tokens(text):
    return _TOKEN.findall(str(text).casefold())


def _text(product):
    return " ".join(str(product.get(key, "")) for key in
                    ("title", "brand", "category", "colour", "size", "description"))


class LearnedRanker:
    """A supervised BM25-style scorer with term weights fit on tune requests."""

    def __init__(self, document_frequency, document_count, average_length,
                 idf, products=None, k1=1.2, b=0.75):
        self.document_frequency = document_frequency
        self.document_count = document_count
        self.average_length = average_length or 1.0
        self.idf = idf
        self.products = products or {}
        self.k1 = k1
        self.b = b

    @classmethod
    def fit(cls, catalogue, requests):
        """Fit IDF and query-term weights from request text and gold target only."""
        docs = {p["product_id"]: Counter(_tokens(_text(p))) for p in catalogue}
        lengths = [sum(tf.values()) for tf in docs.values()]
        df = Counter()
        for tf in docs.values():
            df.update(tf.keys())
        n = len(docs)
        idf = {term: math.log(1 + (n - freq + 0.5) / (freq + 0.5))
               for term, freq in df.items()}
        weights = defaultdict(float)
        for row in requests:
            target = row.get("target")
            if target not in docs:
                raise ValueError(f"Unknown target product: {target}")
            terms = set(_tokens(" ".join(row.get("words", []))))
            for term in terms:
                if term in docs[target]:
                    weights[term] += 1.0
        # Normalize weights to keep them interpretable and bounded.
        peak = max(weights.values(), default=1.0)
        learned = {term: 0.5 + 0.5 * value / peak for term, value in weights.items()}
        products = {p["product_id"]: {key: p[key] for key in
                    ("product_id", "title", "brand", "category", "colour", "size", "price", "description")}
                    for p in catalogue}
        return cls(dict(df), n, sum(lengths) / max(n, 1), learned, products)

    def score(self, query, product):
        q = set(_tokens(query))
        tf = Counter(_tokens(_text(product)))
        length = sum(tf.values())
        score = 0.0
        for term in q:
            freq = tf[term]
            if not freq:
                continue
            idf = math.log(1 + (self.document_count -
                                self.document_frequency.get(term, 0) + 0.5) /
                           (self.document_frequency.get(term, 0) + 0.5))
            norm = freq + self.k1 * (1 - self.b + self.b * length / self.average_length)
            score += idf * (freq * (self.k1 + 1) / norm) * self.idf.get(term, 1.0)
        return score

    def rank(self, query, products):
        return sorted(products, key=lambda p: (-self.score(query, p),
                                               int(p.get("price", 0)),
                                               str(p.get("product_id", ""))))

    def rank_ids(self, query, product_ids):
        """Rank only backend-returned candidates using catalogue-bound metadata."""
        candidates = [self.products[pid] for pid in product_ids if pid in self.products]
        return [p["product_id"] for p in self.rank(query, candidates)]

    def to_dict(self):
        return {"format": "buytron-learned-ranker-v1",
                "document_frequency": self.document_frequency,
                "document_count": self.document_count,
                "average_length": self.average_length,
                "products": self.products,
                "term_weights": self.idf,
                "k1": self.k1, "b": self.b}

    @classmethod
    def from_dict(cls, payload):
        if payload.get("format") != "buytron-learned-ranker-v1":
            raise ValueError("Unsupported ranker artifact")
        return cls(payload["document_frequency"], payload["document_count"],
                   payload["average_length"], payload["term_weights"], payload["products"],
                   payload["k1"], payload["b"])

    def save(self, path):
        Path(path).write_text(json.dumps(self.to_dict(), sort_keys=True) + "\n",
                              encoding="utf-8")

    @classmethod
    def load(cls, path):
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
