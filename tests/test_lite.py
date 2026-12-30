import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from keepcore_lite import LiteMemoryStore  # noqa: E402


class TestLite(unittest.TestCase):
    def setUp(self):
        self.s = LiteMemoryStore(":memory:")

    def tearDown(self):
        self.s.close()

    def test_add_and_recall_english(self):
        self.s.add_memory("preference", "I prefer jasmine tea in the morning.")
        self.s.add_memory("fact", "The office printer is on floor three.")
        hits = self.s.recall("What tea do I prefer?")
        self.assertTrue(hits)
        self.assertIn("jasmine", hits[0]["content"])

    def test_add_and_recall_chinese(self):
        self.s.add_memory("preference", "我喜欢早上喝茉莉花茶。")
        self.s.add_memory("fact", "办公室的打印机在三楼。")
        hits = self.s.recall("我喜欢喝什么茶？")
        self.assertTrue(hits)
        self.assertIn("茉莉花茶", hits[0]["content"])

    def test_no_match_returns_empty(self):
        self.s.add_memory("fact", "Mina lives in Wuhan.")
        self.assertEqual(self.s.recall("quantum chromodynamics lattice"), [])

    def test_invalid_layer_and_empty(self):
        with self.assertRaises(ValueError):
            self.s.add_memory("nope", "x")
        with self.assertRaises(ValueError):
            self.s.add_memory("fact", "  ")

    def test_list_stats_delete(self):
        mid = self.s.add_memory("fact", "Mina lives in Wuhan.")
        self.s.add_memory("episode", "Visited the lake yesterday.")
        self.assertEqual(self.s.stats()["total_memories"], 2)
        self.assertEqual(len(self.s.list_memories(layer="fact")), 1)
        self.assertTrue(self.s.delete_memory(mid))
        self.assertFalse(self.s.delete_memory(mid))
        self.assertEqual(self.s.stats()["total_memories"], 1)

    def test_export_import_roundtrip(self):
        self.s.add_memory("fact", "Mina lives in Wuhan.")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "out.json"
            self.assertEqual(self.s.export_json(p), 1)
            with LiteMemoryStore(":memory:") as s2:
                self.assertEqual(s2.import_json(p), 1)
                self.assertTrue(s2.recall("Where does Mina live?"))

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "m.db"
            with LiteMemoryStore(db) as s:
                s.add_memory("fact", "The cat is called Mochi.")
            with LiteMemoryStore(db) as s:
                self.assertIn("Mochi", s.recall("cat name")[0]["content"])



class TestLiteRecallGate(unittest.TestCase):
    """Regression: Chinese stopwords and single-character hits must not
    produce irrelevant recall."""

    def setUp(self):
        self.s = LiteMemoryStore(":memory:")

    def tearDown(self):
        self.s.close()

    def test_chinese_stopword_only_query_returns_empty(self):
        self.s.add_memory("episode", "昨天去了江边散步。")
        self.assertEqual(self.s.recall("今天天气怎么样"), [])

    def test_single_char_query_returns_empty(self):
        self.s.add_memory("preference", "我喜欢早上喝茉莉花茶。")
        self.assertEqual(self.s.recall("我"), [])

    def test_pure_stopword_bigram_query_returns_empty(self):
        # Regression: a CJK bigram made only of stopword characters
        # must not count as a strong hit.
        self.s.add_memory("episode", "我们昨天是的去了江边散步。")
        self.assertEqual(self.s.recall("我们"), [])
        self.assertEqual(self.s.recall("是的"), [])
        # A bigram with a non-stopword character still matches.
        self.assertTrue(self.s.recall("江边散步"))


if __name__ == "__main__":
    unittest.main()
