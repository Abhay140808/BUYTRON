"""Small deterministic contextual fallback for rule-parser edge cases.

The classifier is deliberately abstaining: it flags consequential ambiguity
instead of manufacturing a hard slot value.
"""


def classify_context(words):
    tokens = [str(word).casefold().strip(".,!?;:") for word in words]
    result = {"ambiguous": False, "event": None, "soft_preferences": {}}
    if "light" in tokens and any(token in {"shoe", "shoes", "sneaker", "sneakers"}
                                  for token in tokens):
        result["ambiguous"] = True
        result["event"] = "AMBIGUOUS"
    if any(token in {"preferably", "prefer", "preferiría"} for token in tokens):
        result["event"] = "PREFERENCE"
    return result
