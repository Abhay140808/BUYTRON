import unittest

from shopping.state import RequestState
from shopping.verification import satisfies, verify


def parser(words):
    value = words[-1]
    return {"query": " ".join(words), "filters": {"colour": value},
            "confidence": 1.0, "pending": False, "ambiguous": False}


class RequestStateTests(unittest.TestCase):
    def test_records_prefix_versions_and_correction_provenance(self):
        state = RequestState()
        state.observe("black", parser)
        state.observe("actually", parser)
        state.observe("white", parser)
        self.assertEqual(state.prefix_version, 3)
        self.assertEqual(state.slots["colour"].value, "white")
        self.assertEqual(state.slots["colour"].provenance, "corrected")
        self.assertIn("REPLACE", [event["event"] for event in state.history])
        self.assertEqual(state.tokens_since_repair, 0)
        state.observe("white", parser)
        self.assertEqual(state.tokens_since_repair, 1)

    def test_plain_request_has_no_repair_cooldown(self):
        state = RequestState()
        state.observe("black", parser)
        self.assertEqual(state.tokens_since_repair, 999)


class VerificationTests(unittest.TestCase):
    def test_exact_hard_constraints_and_price_ceiling(self):
        product = {"product_id": "p", "colour": "black", "price": "999"}
        self.assertTrue(satisfies(product, {"colour": "BLACK", "max_price": 1000}))
        self.assertFalse(satisfies(product, {"colour": "white"}))
        self.assertFalse(satisfies(product, {"max_price": 500}))
        self.assertIsNone(verify("p", {"p": product}, {"colour": "white"}))


if __name__ == "__main__":
    unittest.main()
