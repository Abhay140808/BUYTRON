"""Official AgentX adapter and explicit opt-in prefix experiments."""

import os
import json
from pathlib import Path

from shopping.intent import parse
from shopping.policy import decide, MIN_CALIBRATED_LOWER_BOUND
from shopping.retrieval import Retriever
from shopping.state import RequestState
from shopping.verification import verify
from shopping.learned_ranker import LearnedRanker
from shopping.adapter import final_product
from shopping.search_controller import SearchController
from shopping.ranking import rank as weighted_rank
from shopping.calibration import BinnedCalibrator


class Agent:
    """Default E5 agent with two-token search stability and a repair latch."""

    _prefix_search = True
    _early_commit = True
    _max_early_searches = 1
    _commit_cooldown = 0
    _search_trigger_mode = "either"
    _search_trigger_stability = 2
    _commit_threshold = MIN_CALIBRATED_LOWER_BOUND
    _repair_guard = 0

    def _defer_commit_for_risk(self, intent):
        """Keep commits paused while a correction or negation cue is unresolved."""
        state = getattr(self, "_state", None)
        return bool(getattr(state, "correction_in_progress", False))

    def __init__(self, tools, *, model_path=None):
        self._tools = tools
        path = model_path or os.environ.get("BUYTRON_RANKER_PATH")
        try:
            self._ranker = LearnedRanker.load(path) if path else None
        except (OSError, ValueError, KeyError, TypeError):
            self._ranker = None
        default_calibration = (Path(__file__).resolve().parent /
                               "models" / "synthetic-early-commit-calibrator-v2.json")
        calibration_path = os.environ.get("BUYTRON_CALIBRATOR_PATH", str(default_calibration))
        try:
            with open(calibration_path, encoding="utf-8") as stream:
                payload = json.load(stream)
            report = payload.get("report", {})
            release_ready = report.get("early_commit_release_enabled") is True
            self._calibrator = (BinnedCalibrator.from_dict(payload["calibrator"])
                                if release_ready and "calibrator" in payload else None)
        except (OSError, ValueError, KeyError, TypeError):
            self._calibrator = None

    def _parse_intent(self, words, *, final=False):
        """Parser hook for opt-in NLU agents; production E5 keeps the rules."""
        return parse(words, final=final)

    def start(self, request_id):
        self._state = RequestState()
        self._prefix = self._state.prefix
        self._words = self._prefix.words
        self._retriever = Retriever(self._tools)
        self._search_controller = SearchController(
            max_early_searches=self._max_early_searches,
            trigger_mode=self._search_trigger_mode,
            trigger_stability=self._search_trigger_stability)
        self._prefix_results = {}
        self._prefix_search_versions = {}
        self._previous_intent = None
        self._last_commit = None

    def observe(self, word):
        current_intent, previous = self._state.observe(word, self._parse_intent)
        if not self._prefix_search:
            return None
        intent = current_intent
        self._previous_intent = intent
        action = self._search_controller.decide(
            intent, searches_used=getattr(self._tools, "searches", 0),
            prior_intent=previous, prefix_version=self._state.prefix_version)
        result = None
        try:
            state_key = self._search_controller._state_key(intent)
        except (TypeError, ValueError, OverflowError):
            state_key = None
        if action == "SEARCH":
            result = self._retriever.retrieve(intent)
            if state_key is not None:
                self._prefix_results[state_key] = result
                self._prefix_search_versions[state_key] = self._state.prefix_version
        elif action == "REUSE" and state_key is not None:
            result = self._prefix_results.get(state_key)
        if self._early_commit and result:
            searched_at = self._prefix_search_versions.get(state_key, self._state.prefix_version)
            stable_long_enough = (self._state.prefix_version - searched_at >=
                                  self._commit_cooldown)
            if stable_long_enough:
                raw_evidence = (1.0 if result.get("unique") is True else
                                0.5 if result.get("status") == "ok" else 0.0)
                probability = self._calibrator.predict_lower(raw_evidence) if self._calibrator else None
                product_id = decide(
                    intent, result,
                    last_commit=self._last_commit,
                    calibrated_probability=probability,
                    calibrated_threshold=self._commit_threshold,
                    tokens_since_repair=self._state.tokens_since_repair,
                    repair_guard=self._repair_guard,
                )
            else:
                product_id = None
            if product_id is not None:
                if self._defer_commit_for_risk(intent):
                    product_id = None
            if product_id is not None:
                self._last_commit = product_id
                from shopping.adapter import commit
                return commit(product_id)
        return {"filters": dict(intent.get("filters", {})),
                "confidence": intent.get("confidence", 0.0)}

    def finish(self):
        if not self._words:
            return None
        intent = self._parse_intent(self._words, final=True)
        result, products = self._retriever.retrieve_detailed(intent)
        if result["status"] == "ok" and result["product_ids"]:
            candidates = result["product_ids"]
            result_rows = [products[pid] for pid in candidates if pid in products]
            candidates = [p["product_id"] for p in weighted_rank(result_rows, intent)]
            if self._ranker:
                try:
                    candidates = self._ranker.rank_ids(intent["query"], candidates)
                except (AttributeError, KeyError, TypeError):
                    pass
            for product_id in candidates:
                product = products.get(product_id)
                if verify(product_id, {product_id: product}, intent["filters"]):
                    return final_product(product_id)
        return final_product(None)
