"""Small, inspectable prefix-only estimator for early-commit invalidation risk."""

import math

FEATURES = (
    "bias", "category", "colour", "size", "brand", "budget",
    "slot_coverage", "core_complete", "pending", "ambiguous",
    "prefix_length", "devanagari", "romanized_hinglish", "repair_cue",
    "recent_repair",
)
_HINGLISH = {"mujhe", "chahiye", "chaiye", "rang", "rupaye", "dekho",
             "dekhna", "mera", "meri", "nahi", "nahin", "badla", "galat",
             "naap", "chahiye"}
_REPAIR = {"actually", "sorry", "rather", "instead", "no", "not", "wait",
           "nahi", "nahin", "matlab", "मतलब", "नहीं"}


def vector(intent, words, tokens_since_repair=999):
    """Derive features using only this observed prefix and current parsed intent."""
    filters = intent.get("filters", {}) if isinstance(intent, dict) else {}
    keys = {key for key in ("category", "colour", "size", "brand", "max_price")
            if filters.get(key) not in (None, "")}
    tokens = [str(word).casefold().strip(".,!?;:…") for word in words]
    devanagari = any(any("\u0900" <= char <= "\u097f" for char in word)
                     for word in words)
    romanized = any(token in _HINGLISH for token in tokens)
    repair_cue = any(token in _REPAIR for token in tokens[-6:])
    recent_repair = tokens_since_repair < 3
    values = {
        "bias": 1.0,
        "category": float("category" in keys),
        "colour": float("colour" in keys),
        "size": float("size" in keys),
        "brand": float("brand" in keys),
        "budget": float("max_price" in keys),
        "slot_coverage": len(keys) / 5.0,
        "core_complete": float({"category", "brand", "colour", "size"} <= keys),
        "pending": float(bool(intent.get("pending"))),
        "ambiguous": float(bool(intent.get("ambiguous"))),
        "prefix_length": min(len(words), 40) / 40.0,
        "devanagari": float(devanagari),
        "romanized_hinglish": float(romanized),
        "repair_cue": float(repair_cue),
        "recent_repair": float(recent_repair),
    }
    return [values[name] for name in FEATURES]


class CorrectionRiskModel:
    """Logistic score; an uncalibrated ordering signal, not a probability."""

    def __init__(self, weights, *, feature_names=FEATURES):
        if tuple(feature_names) != FEATURES or len(weights) != len(FEATURES):
            raise ValueError("Unsupported correction-risk feature schema")
        self.weights = [float(weight) for weight in weights]

    def score(self, intent, words, tokens_since_repair=999):
        dot = sum(weight * value for weight, value in
                  zip(self.weights, vector(intent, words, tokens_since_repair)))
        # Stable logistic transform with bounded output for policy thresholds.
        if dot >= 0:
            exp = math.exp(-min(dot, 40))
            return 1.0 / (1.0 + exp)
        exp = math.exp(max(dot, -40))
        return exp / (1.0 + exp)

    def to_dict(self):
        return {"schema": "buytron-prefix-correction-risk-v1",
                "features": list(FEATURES), "weights": self.weights}

    @classmethod
    def from_dict(cls, payload):
        if payload.get("schema") != "buytron-prefix-correction-risk-v1":
            raise ValueError("Unsupported correction-risk artifact")
        return cls(payload["weights"], feature_names=payload["features"])
