"""Untuned prefix policy; finish ranking is an integration responsibility."""

from .retrieval import _search_key

MIN_PARSER_CONFIDENCE = 0.85
MIN_CALIBRATED_LOWER_BOUND = 0.95


def _ready(intent):
    return (intent.get("pending") is False and
            intent.get("correction_pending", False) is not True and
            intent.get("ambiguous") is False)


def should_search(intent, previous_intent):
    """Only search ready, constrained prefixes with materially changed filters."""
    if not _ready(intent):
        return False
    try:
        _, filters = _search_key(intent)
        if not filters:
            return False
        if previous_intent is None or not _ready(previous_intent):
            return True
        _, previous_filters = _search_key(previous_intent)
    except (TypeError, ValueError, OverflowError):
        return False
    # Local keywords rerank but do not change the filtered match universe.
    # Finish still resolves using the full effective query and filters.
    return filters != previous_filters


def decide(intent, retrieval, *, last_commit, calibrated_probability=None,
           calibrated_threshold=MIN_CALIBRATED_LOWER_BOUND,
           tokens_since_repair=999, repair_guard=2):
    """Commit only on full parser confidence and explicit uniqueness evidence.

    ``tokens_since_repair`` is the number of observed tokens since the last
    slot REPLACE/NEGATE/RETRACT event (from RequestState.tokens_since_repair).
    ``repair_guard`` is the minimum number of stable tokens required after any
    repair event before an early commit is allowed.  Setting it to 2 blocks
    premature commits on all correction patterns observed in the dev set while
    imposing zero earliness loss on plain requests (which never have repairs).
    """
    if not _ready(intent) or not retrieval:
        return None
    confidence = intent.get("confidence")
    # Parser confidence is a heuristic capped at 0.85 for an explicit,
    # resolved category request. It is a gate, not a probability estimate.
    if (type(confidence) not in (float, int) or
            confidence < MIN_PARSER_CONFIDENCE):
        return None
    if (type(calibrated_probability) not in (float, int) or
            calibrated_probability < calibrated_threshold):
        return None
    # Block the commit if a slot repair happened recently: the shopper may
    # still be mid-correction.  Plain requests never trigger this guard.
    if (type(tokens_since_repair) not in (int, float) or
            tokens_since_repair < repair_guard):
        return None
    try:
        if not _search_key(intent)[1]:
            return None
    except (TypeError, ValueError, OverflowError):
        return None
    if retrieval.get("status") != "ok" or retrieval.get("unique") is not True:
        return None
    ids = retrieval.get("product_ids")
    if not isinstance(ids, (list, tuple)) or len(ids) != 1:
        return None
    product_id = ids[0]
    if isinstance(product_id, str) and product_id.strip() and product_id != last_commit:
        return product_id
    return None
