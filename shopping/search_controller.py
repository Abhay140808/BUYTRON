"""State-signature, budget-aware heuristic search scheduling."""

from .retrieval import _search_key


class SearchController:
    def __init__(self, budget=10, max_early_searches=1, trigger_mode="either",
                 trigger_stability=0):
        if trigger_mode not in {"either", "core", "budget"}:
            raise ValueError("trigger_mode must be 'either', 'core', or 'budget'")
        self.budget = budget
        self.max_early_searches = max_early_searches
        self.trigger_mode = trigger_mode
        self.trigger_stability = trigger_stability
        self.searched = set()
        self.first_seen = {}
        self.early_searches = 0

    @staticmethod
    def _state_key(intent):
        _, filters = _search_key(intent)
        return filters

    def decide(self, intent, *, searches_used=0, prior_intent=None,
               prefix_version=0):
        if intent.get("pending") or intent.get("ambiguous"):
            if intent.get("filters"):
                try:
                    key = self._state_key(intent)
                    self.first_seen.pop(key, None)
                except (TypeError, ValueError, OverflowError):
                    pass
            return "WAIT"
        if not intent.get("filters"):
            return "WAIT"
        filters_now = intent.get("filters", {})
        # The core trigger permits earlier search. The budget trigger is a
        # conservative revision-risk proxy: it waits for an extra constraint
        # that often arrives after a correction. It delays retrieval only;
        # final candidate generation and ranking remain unchanged.
        core_complete = all(key in filters_now
                            for key in ("category", "brand", "colour", "size"))
        budget_specific = ("category" in filters_now and
                           "max_price" in filters_now and len(filters_now) >= 3)
        trigger_ready = (core_complete if self.trigger_mode == "core" else
                         budget_specific if self.trigger_mode == "budget" else
                         core_complete or budget_specific)
        if not trigger_ready:
            return "WAIT"
        try:
            key = self._state_key(intent)
        except (TypeError, ValueError, OverflowError):
            return "WAIT"
        if key in self.searched:
            return "REUSE"
        first_seen = self.first_seen.setdefault(key, prefix_version)
        if prefix_version - first_seen < self.trigger_stability:
            return "WAIT"
        # Search each materially changed hard-filter state up to a bounded
        # per-request budget. Later constraints can shrink a broad prefix
        # result to a singleton that is safe enough for the commit policy.
        if (searches_used >= self.budget or
                self.early_searches >= self.max_early_searches):
            return "SKIP"
        # Each new ready state gets one lookup after its stability delay.
        self.searched.add(key)
        self.early_searches += 1
        return "SEARCH"
