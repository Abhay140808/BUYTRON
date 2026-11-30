import unittest
from unittest.mock import Mock

from shopping.retrieval import Retriever


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tools = Mock()
        self.retriever = Retriever(self.tools)

    def test_local_exhaustive_singleton_and_equivalent_query_cache(self):
        self.tools.search.return_value = [{"product_id": "one"}]
        first = {"query": "Black, SHOE shoe 9", "filters": {"size": 9, "colour": "Black"}}
        second = {"query": "shoe 9 BLACK", "filters": {"colour": "black", "size": "9"},
                  "final": True, "confidence": 1}
        result = self.retriever.retrieve(first)
        self.assertEqual(result, {"product_ids": ["one"], "unique": True, "status": "ok"})
        result["product_ids"].clear()
        self.assertEqual(self.retriever.retrieve(second)["product_ids"], ["one"])
        self.tools.search.assert_called_once_with(
            query="9 black shoe", filters={"colour": "black", "size": "9"}, k=10
        )
        self.tools.record_search.assert_not_called()

    def test_correction_and_late_budget_each_change_cache_key(self):
        self.tools.search.side_effect = [
            [{"product_id": "red"}], [{"product_id": "blue"}], [],
        ]
        for colour, budget, expected in [
            ("red", 3000, ["red"]), ("blue", 3000, ["blue"]), ("blue", 1200, []),
        ]:
            filters = {"category": "running shoes", "colour": colour, "max_price": budget}
            result = self.retriever.retrieve({"query": "daily", "filters": filters})
            self.assertEqual(result["product_ids"], expected)
            self.assertEqual(result["status"], "ok" if expected else "empty")
            self.tools.search.assert_called_with(query="daily", filters=filters, k=10)
        self.assertEqual(self.tools.search.call_count, 3)

    def test_rank_order_and_duplicate_rows_do_not_prove_uniqueness(self):
        self.tools.search.side_effect = [
            [{"product_id": "b"}, {"product_id": "a"}, {"product_id": "b"}],
            [{"product_id": "b"}] * 10,
        ]
        for query, expected in (("first", ["b", "a"]), ("second", ["b"])):
            self.assertEqual(
                self.retriever.retrieve({"query": query}),
                {"product_ids": expected, "unique": False, "status": "ok"},
            )

    def test_partial_external_envelope_is_not_a_local_singleton(self):
        self.tools.search.return_value = {
            "results": [{"id": "only-displayed"}], "hitCount": 1, "hasMore": True,
        }
        self.assertEqual(self.retriever.retrieve({}),
                         {"product_ids": [], "unique": False, "status": "error"})

    def test_failed_search_is_cached_but_changed_intent_can_recover(self):
        self.tools.search.side_effect = [TimeoutError(), [{"product_id": "blue"}]]
        for _ in range(2):
            self.assertEqual(self.retriever.retrieve({"filters": {"colour": "red"}}),
                             {"product_ids": [], "unique": False, "status": "error"})
        self.assertEqual(self.tools.search.call_count, 1)
        self.assertEqual(self.retriever.retrieve({"filters": {"colour": "blue"}})["status"], "ok")
        self.assertEqual(self.tools.search.call_count, 2)

    def test_invalid_hard_filter_is_not_silently_relaxed(self):
        for filters in ({"max_price": "2000"}, {"currency": "INR"}, {"size": ""}):
            with self.subTest(filters=filters):
                self.assertEqual(self.retriever.retrieve({"filters": filters})["status"], "error")
        self.tools.search.assert_not_called()

    def test_cache_is_not_shared_across_requests(self):
        self.tools.search.return_value = []
        self.retriever.retrieve({})
        Retriever(self.tools).retrieve({})
        self.assertEqual(self.tools.search.call_count, 2)
