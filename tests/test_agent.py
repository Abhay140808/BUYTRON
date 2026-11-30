"""Contract tests for prefix reporting, counted search, and final resolution."""

import unittest
import json
import os
import tempfile
from unittest.mock import patch

from agent import (Agent, CooldownEarlyCommitAgent, EarlyCommitAgent,
                   FinishOnlyAgent, PrefixSearchAgent, RiskAwareE5Agent)
from shopping.correction_risk import FEATURES, CorrectionRiskModel


def product(pid, *, category="running shoes", colour="black", brand="test",
            size="9", price=1000):
    return {"product_id": pid, "title": f"{colour} {brand} {category}",
            "brand": brand, "category": category, "colour": colour,
            "size": size, "price": price, "description": "test item"}


class Tools:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []
        self.searches = 0

    def search(self, *, query, filters, k):
        self.calls.append((query, dict(filters), k))
        self.searches += 1
        result = self.responses.pop(0) if self.responses else []
        if isinstance(result, Exception):
            raise result
        return result

    def record_search(self, n=1):
        self.searches += n


class AgentContractTests(unittest.TestCase):
    def test_observe_reports_prefix_and_search_is_counted(self):
        tools = Tools([product("p1", brand="Strydo")])
        agent = PrefixSearchAgent(tools)
        agent.start("opaque")
        self.assertEqual(agent.observe("black")["filters"], {"colour": "black"})
        for word in ("Strydo", "running", "shoes", "size", "9"):
            output = agent.observe(word)
        self.assertGreaterEqual(output["confidence"], 0.0)
        self.assertEqual(len(tools.calls), 1)
        self.assertEqual(tools.searches, 1)
        self.assertEqual(agent.finish(), "p1")
        self.assertEqual(tools.searches, 1)  # final lookup reuses the same hard-state search

    def test_late_constraint_causes_final_search_and_hard_verification(self):
        tools = Tools([product("right", colour="black", price=1500)])
        agent = PrefixSearchAgent(tools)
        agent.start(None)
        agent.observe("black")
        agent.observe("running")
        agent.observe("shoes")
        agent.observe("under")
        agent.observe("2000")
        self.assertEqual(agent.finish(), "right")
        self.assertEqual(tools.calls[-1][1]["max_price"], 2000)

    def test_correction_replaces_stale_colour_in_final_query(self):
        tools = Tools([product("white", colour="white")])
        agent = PrefixSearchAgent(tools)
        agent.start(None)
        for word in "black running shoes no wait white".split():
            agent.observe(word)
        self.assertEqual(agent.finish(), "white")
        self.assertEqual(tools.calls[-1][1]["colour"], "white")

    def test_empty_error_and_malformed_rows_fail_closed(self):
        tools = Tools([], TimeoutError(), [{"product_id": "incomplete"}])
        agent = PrefixSearchAgent(tools)
        for response in (None, None, None):
            agent.start(object())
            agent.observe("black")
            agent.observe("running")
            agent.observe("shoes")
            self.assertIsNone(agent.finish())

    def test_start_resets_request_state_without_using_request_id(self):
        tools = Tools([product("first")], [product("second")])
        agent = PrefixSearchAgent(tools)
        agent.start("same")
        agent.observe("black")
        agent.observe("running")
        self.assertEqual(agent.finish(), "first")
        agent.start("same")
        agent.observe("black")
        agent.observe("running")
        self.assertEqual(agent.finish(), "second")
        self.assertEqual(len(tools.calls), 2)  # request-local cache reset


class PrefixVariantTests(unittest.TestCase):
    def test_default_agent_waits_and_searches_only_at_finish(self):
        tools = Tools([product("p1")])
        agent = FinishOnlyAgent(tools)
        agent.start("opaque")
        for word in "black running shoes".split():
            output = agent.observe(word)
            self.assertNotIn("commit", output or {})
        self.assertEqual(tools.calls, [])
        self.assertEqual(agent.finish(), "p1")
        self.assertEqual(len(tools.calls), 1)

    def test_default_agent_is_the_early_commit_baseline(self):
        agent = Agent(Tools())
        self.assertTrue(agent._prefix_search)
        self.assertTrue(agent._early_commit)
        self.assertIsNotNone(agent._calibrator)

    def test_risk_gate_is_opt_in_and_defers_commit_without_filtering_final_search(self):
        payload = CorrectionRiskModel([0.0] * len(FEATURES)).to_dict()
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json",
                                         delete=False) as stream:
            json.dump(payload, stream)
            model_path = stream.name
        parsed = {"query": "black test running shoes 9",
                  "filters": {"category": "running shoes", "brand": "test",
                              "colour": "black", "size": "9"},
                  "confidence": .99, "pending": False, "ambiguous": False}
        try:
            tools = Tools([product("p", brand="test")])
            with patch("agent.parse", return_value=parsed), \
                    patch.object(CorrectionRiskModel, "score", return_value=.99):
                agent = RiskAwareE5Agent(tools, model_path=model_path,
                                         risk_threshold=.5)
                agent.start(None)
                outputs = [agent.observe(word) for word in
                           ("black", "test", "running", "shoes", "9")]
                self.assertTrue(all("commit" not in (out or {}) for out in outputs))
                self.assertEqual(agent.finish(), "p")
                self.assertGreaterEqual(tools.searches, 1)

            # The risk experiment never changes the production default.
            default = Agent(Tools())
            self.assertFalse(default._defer_commit_for_risk(parsed))
        finally:
            os.unlink(model_path)

    @patch("agent.parse")
    def test_prefix_search_variant_uses_parser_and_reuses_result(self, parse):
        parsed = {"query": "black", "filters": {"colour": "black"},
                  "confidence": .5, "pending": False, "ambiguous": False}
        parse.return_value = parsed
        tools = Tools([product("p")])
        agent = PrefixSearchAgent(tools)
        agent.start(None)
        out = agent.observe("black")
        self.assertEqual(out["filters"], {"colour": "black"})
        self.assertEqual(agent.finish(), "p")
        self.assertEqual(len(tools.calls), 1)
        parse.assert_called_with(["black"], final=True)

    @patch("agent.parse")
    def test_early_commit_variant_does_not_commit_without_singleton_evidence(self, parse):
        parse.return_value = {"query": "black", "filters": {"colour": "black"},
                              "confidence": .5, "pending": False, "ambiguous": False}
        tools = Tools([product("a"), product("b")])
        agent = EarlyCommitAgent(tools)
        agent.start(None)
        result = agent.observe("black")
        self.assertNotIn("commit", result or {})

    @patch("agent.parse")
    def test_cooldown_variant_waits_for_two_later_prefix_events(self, parse):
        parse.return_value = {
            "query": "black test running shoes 9",
            "filters": {"category": "running shoes", "brand": "test",
                        "colour": "black", "size": "9"},
            "confidence": .85, "pending": False, "ambiguous": False,
        }
        agent = CooldownEarlyCommitAgent(Tools([product("p")]))
        agent.start(None)
        first = agent.observe("one")
        second = agent.observe("two")
        third = agent.observe("three")
        self.assertNotIn("commit", first)
        self.assertNotIn("commit", second)
        self.assertEqual(third["commit"], "p")

    def test_calibrator_artifact_cannot_enable_commits_without_release_evidence(self):
        artifact = {
            "calibrator": {"format": "buytron-binned-calibrator-v1",
                           "bins": [[1.0, 1.0, 1.0]], "support": {"1.0": 500}},
            "report": {"early_commit_release_enabled": False},
        }
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json",
                                         delete=False) as stream:
            json.dump(artifact, stream)
            path = stream.name
        try:
            with patch.dict(os.environ, {"BUYTRON_CALIBRATOR_PATH": path}):
                agent = EarlyCommitAgent(Tools())
            self.assertIsNone(agent._calibrator)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
