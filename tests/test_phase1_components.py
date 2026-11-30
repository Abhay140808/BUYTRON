import unittest

from shopping.adapter import commit, final_product
from shopping.prefix import PrefixManager
from shopping.verification import satisfies


class Phase1ComponentTests(unittest.TestCase):
    def test_prefix_manager_preserves_order_and_deduplicates_event_id(self):
        prefix = PrefixManager()
        self.assertTrue(prefix.push("black", event_id="1"))
        self.assertFalse(prefix.push("black", event_id="1"))
        self.assertTrue(prefix.push("shoes", event_id="2"))
        self.assertEqual(prefix.words, ["black", "shoes"])
        self.assertEqual(prefix.version, 2)

    def test_verifier_rejects_incomplete_rows_and_exact_mismatches(self):
        self.assertFalse(satisfies({"product_id": "p"}, {"colour": "black"}))
        self.assertFalse(satisfies({"colour": "black", "price": 2001},
                                   {"colour": "black", "max_price": 2000}))
        self.assertTrue(satisfies({"colour": "Black", "price": "2000"},
                                  {"colour": "black", "max_price": 2000}))

    def test_output_adapter_fails_closed_on_empty_ids(self):
        self.assertIsNone(commit(""))
        self.assertIsNone(final_product(None))
        self.assertEqual(commit("P1"), {"commit": "P1"})
        self.assertEqual(final_product("P1"), "P1")


if __name__ == "__main__":
    unittest.main()
