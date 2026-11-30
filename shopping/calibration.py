"""Optional held-out empirical confidence calibration utilities."""


class BinnedCalibrator:
    def __init__(self, bins, support=None):
        self.bins = sorted((float(lo), float(hi), float(prob)) for lo, hi, prob in bins)
        self.support = {float(key): int(value) for key, value in (support or {}).items()}

    @classmethod
    def fit(cls, scores, outcomes, *, bin_count=10):
        if len(scores) != len(outcomes) or not scores:
            raise ValueError("Calibration requires paired held-out scores and outcomes")
        # Keep identical raw evidence scores in the same bin. Quantile splitting
        # can otherwise create overlapping duplicate ranges for discrete signals.
        grouped = {}
        for raw, outcome in zip(scores, outcomes):
            grouped.setdefault(float(raw), []).append(bool(outcome))
        bins = [(value, value, sum(labels) / len(labels))
                for value, labels in sorted(grouped.items())]
        return cls(bins, {value: len(labels) for value, labels in grouped.items()})

    def predict(self, score):
        score = float(score)
        for low, high, probability in self.bins:
            if low <= score <= high:
                return probability
        return None

    def predict_lower(self, score, z=1.96):
        """Wilson lower confidence bound; small bins cannot imply high safety."""
        probability = self.predict(score)
        if probability is None:
            return None
        n = self.support.get(float(score), 0)
        if n == 0:
            return None
        denominator = 1 + z * z / n
        center = probability + z * z / (2 * n)
        radius = z * ((probability * (1 - probability) / n + z * z / (4 * n * n)) ** 0.5)
        return max(0.0, (center - radius) / denominator)

    def to_dict(self):
        return {"format": "buytron-binned-calibrator-v1", "bins": self.bins,
                "support": self.support}

    @classmethod
    def from_dict(cls, payload):
        if payload.get("format") != "buytron-binned-calibrator-v1":
            raise ValueError("Unsupported calibrator artifact")
        return cls(payload["bins"], payload.get("support"))
