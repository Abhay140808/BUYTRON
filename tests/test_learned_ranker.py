import tempfile
import unittest
from pathlib import Path

from shopping.learned_ranker import LearnedRanker


class LearnedRankerTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = [
            {"product_id": "a", "title": "Fast running shoes black", "brand": "A",
             "category": "running shoes", "colour": "black", "size": "9",
             "price": "1000", "description": "lightweight trainer"},
            {"product_id": "b", "title": "Fast running shoes blue", "brand": "A",
             "category": "running shoes", "colour": "blue", "size": "9",
             "price": "900", "description": "lightweight trainer"},
        ]
        self.rows = [{"words": ["black", "running", "shoes"], "target": "a"}]

    def test_fit_and_rank(self):
        model = LearnedRanker.fit(self.catalogue, self.rows)
        ranked = model.rank("black running shoes", self.catalogue)
        self.assertEqual(ranked[0]["product_id"], "a")

    def test_artifact_round_trip(self):
        model = LearnedRanker.fit(self.catalogue, self.rows)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ranker.json"
            model.save(path)
            loaded = LearnedRanker.load(path)
        self.assertEqual(model.rank("black", self.catalogue)[0]["product_id"],
                         loaded.rank("black", self.catalogue)[0]["product_id"])

    def test_unknown_artifact_is_rejected(self):
        with self.assertRaises(ValueError):
            LearnedRanker.from_dict({"format": "other"})


if __name__ == "__main__":
    unittest.main()
