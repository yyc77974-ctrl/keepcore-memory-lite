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



class TestLiteHardening(unittest.TestCase):
    def test_parameter_validation(self):
        with LiteMemoryStore(":memory:") as s:
            for bad in (-0.1, 1.1, float("nan"), float("inf")):
                with self.assertRaises(ValueError):
                    s.add_memory("fact", "x y", importance=bad)
            with self.assertRaises(TypeError):
                s.add_memory("fact", "x y", importance="high")
            with self.assertRaises(TypeError):
                s.add_memory("fact", None)
            with self.assertRaises(TypeError):
                s.recall(None)
            for bad_limit in (0, -1):
                with self.assertRaises(ValueError):
                    s.recall("tea", limit=bad_limit)
            with self.assertRaises(TypeError):
                s.recall("tea", limit=1.5)
            with self.assertRaises(ValueError):
                s.list_memories(layer="nope")
            with self.assertRaises(ValueError):
                s.delete_memory("")

    def test_concurrent_writes_and_reads_one_instance(self):
        import threading
        with tempfile.TemporaryDirectory() as d:
            with LiteMemoryStore(Path(d) / "m.db") as s:
                errors = []
                def worker(n):
                    try:
                        for i in range(25):
                            s.add_memory("fact", f"worker {n} note {i} about jasmine tea")
                            s.recall("jasmine tea")
                    except Exception as e:  # noqa: BLE001
                        errors.append(e)
                threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join()
                self.assertEqual(errors, [])
                self.assertEqual(s.stats()["total_memories"], 200)

    def test_import_is_atomic_on_invalid_row(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('[{"layer":"fact","content":"Mina lives in Wuhan."},'
                         '{"layer":"nope","content":"bad row"}]', encoding="utf-8")
            with LiteMemoryStore(":memory:") as s:
                with self.assertRaises(ValueError):
                    s.import_json(p)
                self.assertEqual(s.stats()["total_memories"], 0)


class TestChineseRecallSet(unittest.TestCase):
    """Small fixed Chinese recall set: top hit must contain the answer."""

    CASES = [
        ("我喜欢早上喝茉莉花茶。", "我喜欢喝什么茶？", "茉莉花茶"),
        ("小明住在武汉，是一名设计师。", "小明住在哪里？", "武汉"),
        ("妈妈的生日是三月十五号。", "妈妈生日是什么时候？", "三月十五"),
        ("我每周三晚上去游泳。", "我什么时候去游泳？", "周三"),
        ("这台电脑的内存是三十二吉字节。", "电脑内存多大？", "三十二"),
        ("我不吃香菜，闻到就头疼。", "我不吃什么？", "香菜"),
        ("项目截止日期定在下周五。", "项目什么时候截止？", "下周五"),
        ("猫的名字叫麻薯。", "猫叫什么名字？", "麻薯"),
    ]
    DISTRACTORS = ["办公室的打印机在三楼。", "昨天去了江边散步。",
                   "会议改到下午三点。", "The office printer is on floor three."]

    def test_chinese_recall_top_hit(self):
        with LiteMemoryStore(":memory:") as s:
            for content, _, _ in self.CASES:
                s.add_memory("fact", content)
            for content in self.DISTRACTORS:
                s.add_memory("episode", content)
            for _, query, expected in self.CASES:
                hits = s.recall(query)
                self.assertTrue(hits, query)
                self.assertIn(expected, hits[0]["content"], query)

    def test_chinese_no_answer_returns_empty(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "小明住在武汉。")
            self.assertEqual(s.recall("量子色动力学格点计算"), [])


class TestLiteRecallHardening112(unittest.TestCase):
    """Regression for external review findings (1.1.2)."""

    def test_function_words_are_not_evidence(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我的猫很可爱")
            self.assertEqual(s.recall("我的护照号码是多少"), [])
            self.assertEqual(s.recall("我的生日是什么时候"), [])

    def test_newer_statement_outranks_older(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我住在北京")
            s.add_memory("fact", "上个月我搬到上海了")
            hits = s.recall("我住在哪里")
            self.assertTrue(hits)
            self.assertIn("上海", hits[0]["content"])

    def test_paraphrase_and_single_char(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我对花生过敏")
            s.add_memory("fact", "我的猫很可爱")
            self.assertIn("过敏", s.recall("我有什么忌口")[0]["content"])
            self.assertIn("猫", s.recall("猫")[0]["content"])

    def test_export_import_preserves_id_time_order(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "out.json"
            with LiteMemoryStore(":memory:") as s:
                ids = [s.add_memory("fact", f"note {i} about jasmine")
                       for i in range(3)]
                before = list(reversed(s.list_memories()))  # chronological
                s.export_json(p)
            with LiteMemoryStore(":memory:") as s2:
                self.assertEqual(s2.import_json(p), 3)
                after = list(reversed(s2.list_memories()))
                self.assertEqual([m["id"] for m in after], ids)
                self.assertEqual([m["created_at"] for m in after],
                                 [m["created_at"] for m in before])
                # Re-importing the same ids fails atomically.
                with self.assertRaises(ValueError):
                    s2.import_json(p)
                self.assertEqual(s2.stats()["total_memories"], 3)

    def test_secure_delete_removes_text_from_file(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "m.db"
            secret = "unique-secret-passphrase-xyzzy"
            with LiteMemoryStore(db) as s:
                mid = s.add_memory("fact", f"my code is {secret}")
                self.assertTrue(s.delete_memory(mid))
            blob = db.read_bytes()
            wal = Path(str(db) + "-wal")
            if wal.exists():
                blob += wal.read_bytes()
            self.assertNotIn(secret.encode(), blob)

    def test_cli_delete_export_import(self):
        import subprocess
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            db = str(Path(d) / "m.db")
            out = str(Path(d) / "out.json")
            def run(*args):
                return subprocess.run(
                    [sys.executable, "-m", "keepcore_lite", "--db", db, *args],
                    cwd=root, capture_output=True, text=True, check=True).stdout
            mid = run("add", "Mina lives in Wuhan.").strip()
            self.assertIn("exported 1", run("export", out))
            self.assertIn("deleted", run("delete", mid))
            self.assertIn("imported 1", run("import", out))
            self.assertIn("Wuhan", run("recall", "Where does Mina live?"))


class TestLiteAttribution113(unittest.TestCase):
    """Regression: other people's / intended moves must not outrank
    my own current address; mom's birthday is not my birthday."""

    def test_other_and_intended_moves_do_not_outrank_my_address(self):
        for extra in ("我朋友搬到广州了", "我想以后搬到深圳",
                      "我不打算搬到深圳", "听说房东搬到深圳了",
                      "我要是搬到深圳就好了", "我差点搬到深圳"):
            with LiteMemoryStore(":memory:") as s:
                s.add_memory("fact", "我住在北京")
                s.add_memory("fact", extra)
                hits = s.recall("我住在哪里")
                self.assertTrue(hits, extra)
                self.assertIn("北京", hits[0]["content"], extra)

    def test_asking_about_friend_or_intention_still_works(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我住在北京")
            s.add_memory("fact", "我朋友搬到广州了")
            s.add_memory("fact", "我打算以后搬到深圳")
            self.assertIn("广州",
                          s.recall("我朋友住在哪里")[0]["content"])
            self.assertIn("深圳",
                          s.recall("我打算搬到哪里")[0]["content"])
            self.assertIn("北京", s.recall("我住在哪里")[0]["content"])

    def test_moms_birthday_is_not_my_birthday(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "妈妈的生日是三月十五号。")
            self.assertEqual(s.recall("我的生日是什么时候"), [])
            self.assertIn("三月十五",
                          s.recall("妈妈生日是什么时候")[0]["content"])
            s.add_memory("fact", "我的生日是六月一号。")
            self.assertIn("六月一号",
                          s.recall("我的生日是什么时候")[0]["content"])


class EmotionTimelineStateTests(unittest.TestCase):
    def test_emotion_tags_bilingual_and_negation(self):
        from keepcore_lite import tag_emotion
        self.assertIn("joy", tag_emotion("今天很开心"))
        self.assertIn("gratitude", tag_emotion("谢谢你的帮助"))
        self.assertNotIn("joy", tag_emotion("我不开心"))
        self.assertNotIn("joy", tag_emotion("I am not happy"))
        self.assertIn("fear", tag_emotion("I feel anxious about tomorrow"))

    def test_emotion_word_boundary_and_negation_lookback(self):
        from keepcore_lite import tag_emotion
        # Substrings must not trigger ("cry" in cryptocurrency,
        # "love" in glove); distant English negators must suppress.
        self.assertEqual(tag_emotion("I bought cryptocurrency today."), [])
        self.assertEqual(tag_emotion("I lost my glove."), [])
        self.assertEqual(tag_emotion("I am not very happy."), [])
        self.assertEqual(tag_emotion("I am never sad."), [])
        self.assertEqual(tag_emotion("I no longer love it."), [])
        self.assertIn("joy", tag_emotion("I am very happy."))
        self.assertIn("affection", tag_emotion("I love it."))

    def test_emotion_stored_and_recalled(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("episode", "今天升职了，特别开心")
            s.add_memory("episode", "下雨了有点难过")
            hits = s.recall_by_emotion("joy")
            self.assertEqual(len(hits), 1)
            self.assertIn("升职", hits[0]["content"])
            self.assertIn("joy", hits[0]["emotions"])
            self.assertEqual(s.stats()["emotions"].get("sadness"), 1)
            with self.assertRaises(ValueError):
                s.recall_by_emotion("boredom")

    def test_timeline_grouped_and_markdown_export(self):
        import tempfile
        from pathlib import Path
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("episode", "今天很开心，去了公园")
            s.add_memory("fact", "我住在武汉")
            groups = s.timeline()
            self.assertEqual(len(groups), 1)
            self.assertEqual(len(groups[0]["items"]), 2)
            self.assertEqual(s.timeline(since="2999-01-01"), [])
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "timeline.md"
                self.assertEqual(s.export_timeline_markdown(out), 2)
                text = out.read_text(encoding="utf-8")
                self.assertIn("记忆时间线", text)
                self.assertIn("joy", text)

    def test_current_state_basic_slots(self):
        with LiteMemoryStore(":memory:") as s:
            self.assertEqual(s.current_state(),
                             {"home_city": None, "employer": None})
            s.add_memory("fact", "我住在北京")
            s.add_memory("fact", "我朋友搬到广州了")
            s.add_memory("fact", "我想以后搬到深圳")
            s.add_memory("fact", "上个月我搬到上海了")
            s.add_memory("fact", "我现在在星辰科技工作")
            state = s.current_state()
            self.assertEqual(state["home_city"], "上海")
            self.assertEqual(state["employer"], "星辰科技")

    def test_current_state_english(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "I live in Wuhan")
            s.add_memory("fact", "I work at Acme Labs")
            state = s.current_state()
            self.assertIn("Wuhan", state["home_city"])
            self.assertIn("Acme", state["employer"])

    def test_emotions_export_import_round_trip(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "backup.json"
            with LiteMemoryStore(":memory:") as s:
                s.add_memory("episode", "收到礼物很开心，谢谢你")
                s.export_json(path)
            with LiteMemoryStore(":memory:") as s2:
                s2.import_json(path)
                hits = s2.recall_by_emotion("gratitude")
                self.assertEqual(len(hits), 1)


if __name__ == "__main__":
    unittest.main()
