import unittest

from shopping.policy import decide, should_search


def intent(**updates):
    return {"query": "shoes", "filters": {"category": "shoes"}, "confidence": 1.0,
            "pending": False, "ambiguous": False, **updates}


UNIQUE = {"status": "ok", "unique": True, "product_ids": ["shoe"]}


class PolicyTests(unittest.TestCase):
    def test_waits_on_ambiguity_pending_or_missing_flags(self):
        for prefix in (intent(ambiguous=True), intent(pending=True),
                       intent(correction_pending=True), {"confidence": 1}):
            self.assertFalse(should_search(prefix, None))
            self.assertIsNone(decide(prefix, UNIQUE, last_commit=None))

    def test_search_when_correction_resolves_or_late_budget_arrives(self):
        red = intent(filters={"category": "shoes", "colour": "red"})
        pending = intent(pending=True, filters=red["filters"])
        blue = intent(filters={"category": "shoes", "colour": "blue"})
        budget = intent(filters={**blue["filters"], "max_price": 1200})
        self.assertTrue(should_search(red, None))
        self.assertFalse(should_search(pending, red))
        self.assertTrue(should_search(red, pending))
        self.assertTrue(should_search(blue, pending))
        self.assertTrue(should_search(budget, blue))

    def test_ignore_prefix_reranking_without_a_filter_change(self):
        self.assertFalse(should_search(intent(query="shoes for running"), intent()))
        self.assertFalse(should_search(intent(filters={"category": "SHOES"}), intent()))
        self.assertFalse(should_search(intent(filters={}), None))

    def test_does_not_promote_a_displayed_hit_or_failed_lookup(self):
        for result in (None, {**UNIQUE, "unique": False}, {**UNIQUE, "status": "error"},
                       {**UNIQUE, "status": "empty"}, {**UNIQUE, "product_ids": ["a", "b"]}):
            self.assertIsNone(decide(intent(), result, last_commit=None))

    def test_commit_requires_resolved_confidence_and_is_not_repeated(self):
        for confidence in (0.84, float("nan"), None, True):
            self.assertIsNone(decide(intent(confidence=confidence), UNIQUE, last_commit=None))
        self.assertIsNone(decide(intent(filters={}), UNIQUE, last_commit=None))
        self.assertEqual(decide(intent(), UNIQUE, last_commit=None,
                                 calibrated_probability=0.99), "shoe")
        self.assertIsNone(decide(intent(), UNIQUE, last_commit="shoe",
                                 calibrated_probability=0.99))
        self.assertIsNone(decide(intent(), UNIQUE, last_commit=None,
                                 calibrated_probability=0.94))
        self.assertIsNone(decide(intent(), UNIQUE, last_commit=None,
                                 calibrated_probability=0.97,
                                 calibrated_threshold=0.975))
        self.assertEqual(decide(intent(), UNIQUE, last_commit=None,
                                calibrated_probability=0.97,
                                calibrated_threshold=0.97), "shoe")

    def test_repair_guard_blocks_until_enough_post_repair_tokens(self):
        self.assertIsNone(decide(intent(), UNIQUE, last_commit=None,
                                 calibrated_probability=0.99,
                                 tokens_since_repair=1, repair_guard=2))
        self.assertEqual(decide(intent(), UNIQUE, last_commit=None,
                                calibrated_probability=0.99,
                                tokens_since_repair=2, repair_guard=2), "shoe")
