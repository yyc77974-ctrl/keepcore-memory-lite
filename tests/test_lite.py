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


class TestTrustProvenanceSupersede130(unittest.TestCase):
    """1.3.0: 改口压旧 / 原话溯源 / 信任分级简版."""

    def test_move_supersedes_old_address(self):
        with LiteMemoryStore(":memory:") as s:
            old = s.add_memory("fact", "我住在听雨楼")
            new = s.add_memory("fact", "我搬到了望月阁")
            hits = s.recall("我住在哪里")
            self.assertEqual([h["id"] for h in hits], [new])
            self.assertEqual(s.get_memory(old)["superseded_by"], new)
            self.assertEqual(s.stats()["total_memories"], 1)
            self.assertEqual(s.stats()["superseded_memories"], 1)
            # History is kept and reachable on request.
            both = s.recall("我住在哪里", include_superseded=True)
            self.assertEqual({h["id"] for h in both}, {old, new})
            self.assertEqual(
                [m["id"] for m in s.correction_history(old)], [old, new])

    def test_moving_back_revives_old_value(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我住在上海浦东")
            s.add_memory("fact", "我搬到了北京")
            s.add_memory("fact", "我住在上海浦东")
            hits = s.recall("我住在哪里")
            self.assertIn("上海浦东", hits[0]["content"])
            self.assertEqual(len(s.list_memories()), 1)

    def test_other_people_and_pronouns_never_supersede_me(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我住在北京")
            for extra in ("他搬到了上海", "她搬到了广州",
                          "我朋友搬到深圳了", "我想以后搬到杭州",
                          "听说房东搬到南京了"):
                s.add_memory("fact", extra)
            self.assertIn("北京", s.recall("我住在哪里")[0]["content"])
            self.assertEqual(s.stats()["superseded_memories"], 0)

    def test_named_person_and_english_slots(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "小明住在武汉")
            s.add_memory("fact", "小明搬到了长沙")
            self.assertIn("长沙", s.recall("小明住在哪里")[0]["content"])
            s.add_memory("fact", "I live in Wuhan")
            s.add_memory("fact", "She moved to Beijing")
            s.add_memory("fact", "I moved to Changsha")
            self.assertIn("Changsha",
                          s.recall("Where do I live?")[0]["content"])

    def test_employer_slot_and_multi_valued_likes(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我现在在星辰科技工作")
            s.add_memory("fact", "我入职了月亮公司")
            self.assertEqual(s.current_state()["employer"], "月亮公司")
            s.add_memory("preference", "我喜欢喝茶")
            s.add_memory("preference", "我喜欢喝咖啡")
            self.assertEqual(len(s.list_memories(layer="preference")), 2)

    def test_low_trust_cannot_supersede_or_enter_trusted_recall(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我住在北京")
            s.add_memory("fact", "我搬到了上海", trust=0,
                         source="external-web")
            self.assertEqual(s.stats()["superseded_memories"], 0)
            self.assertIn("北京", s.recall("我住在哪里")[0]["content"])
            trusted = s.recall("我住在哪里", min_trust=3)
            self.assertEqual([h["content"] for h in trusted],
                             ["我住在北京"])
            with self.assertRaises(ValueError):
                s.add_memory("fact", "x", trust=4)
            with self.assertRaises(TypeError):
                s.recall("x", min_trust="high")

    def test_provenance_recorded_and_returned(self):
        with LiteMemoryStore(":memory:") as s:
            mid = s.add_memory(
                "fact", "用户住在武汉", trust=2, source="chat-log",
                speaker="user", quote="我现在住在武汉这边啦")
            prov = s.provenance(mid)
            self.assertEqual(prov["source"], "chat-log")
            self.assertEqual(prov["speaker"], "user")
            self.assertEqual(prov["quote"], "我现在住在武汉这边啦")
            self.assertEqual(prov["trust"], 2)
            hit = s.recall("用户住在哪里")[0]
            self.assertEqual(hit["quote"], "我现在住在武汉这边啦")
            # Quote defaults to the content itself.
            mid2 = s.add_memory("fact", "猫叫麻薯")
            self.assertEqual(s.provenance(mid2)["quote"], "猫叫麻薯")
            self.assertIsNone(s.provenance("missing"))

    def test_explicit_supersede_and_delete_revives(self):
        with LiteMemoryStore(":memory:") as s:
            old = s.add_memory("preference", "我最喜欢茉莉花茶")
            new = s.supersede(old, "我最喜欢龙井茶")
            self.assertEqual([h["id"] for h in s.recall("我最喜欢什么茶")],
                             [new])
            with self.assertRaises(ValueError):
                s.supersede(old, "再改一次")
            with self.assertRaises(ValueError):
                s.supersede("missing", "x")
            # Deleting the correction brings the old version back.
            self.assertTrue(s.delete_memory(new))
            self.assertIsNone(s.get_memory(old)["superseded_by"])
            self.assertIn("茉莉", s.recall("我最喜欢什么茶")[0]["content"])

    def test_export_import_keeps_history_and_caps_trust(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "out.json"
            with LiteMemoryStore(":memory:") as s:
                s.add_memory("fact", "我住在北京", speaker="user")
                s.add_memory("fact", "我搬到了上海")
                self.assertEqual(s.export_json(p), 2)
            with LiteMemoryStore(":memory:") as s2:
                self.assertEqual(s2.import_json(p), 2)
                hits = s2.recall("我住在哪里")
                self.assertEqual(len(hits), 1)
                self.assertIn("上海", hits[0]["content"])
                # Imported rows cannot claim user-level trust.
                self.assertTrue(all(m["trust"] <= 1 for m in
                                    s2.list_memories(
                                        include_superseded=True)))
                self.assertEqual(
                    s2.list_memories(include_superseded=True)[-1]
                    ["speaker"], "user")
            with LiteMemoryStore(":memory:") as s3:
                s3.import_json(p, preserve_trust=True)
                self.assertTrue(all(m["trust"] == 3 for m in
                                    s3.list_memories(
                                        include_superseded=True)))

    def test_import_rejects_dangling_or_cyclic_supersede(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text(
                '[{"id":"a","content":"我住在北京","superseded_by":"nope"}]',
                encoding="utf-8")
            with LiteMemoryStore(":memory:") as s:
                with self.assertRaises(ValueError):
                    s.import_json(p)
                self.assertEqual(s.stats()["stored_memories"], 0)
            p.write_text(
                '[{"id":"a","content":"x y","superseded_by":"b"},'
                '{"id":"b","content":"x z","superseded_by":"a"}]',
                encoding="utf-8")
            with LiteMemoryStore(":memory:") as s:
                with self.assertRaises(ValueError):
                    s.import_json(p)

    def test_old_database_migrates(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "old.db"
            conn = sqlite3.connect(db)
            conn.execute(
                "CREATE TABLE memories (id TEXT PRIMARY KEY, layer TEXT,"
                " content TEXT, importance REAL, created_at TEXT)")
            conn.execute(
                "INSERT INTO memories VALUES ('a1','fact','我住在北京',"
                "0.5,'2026-01-01T00:00:00+00:00')")
            conn.commit()
            conn.close()
            with LiteMemoryStore(db) as s:
                mem = s.get_memory("a1")
                self.assertEqual(mem["trust"], 3)
                self.assertEqual(mem["quote"], "我住在北京")
                s.add_memory("fact", "我搬到了上海")
                self.assertIn("上海", s.recall("我住在哪里")[0]["content"])

    # -- 1.3.1: natural time phrasing must still supersede --------------

    def test_time_adverb_between_self_and_verb_supersedes(self):
        for phrase in ("我上周搬到北京", "我上个月搬到北京",
                       "我最近搬到北京", "我刚刚搬到北京",
                       "我去年搬到北京", "上周我搬到北京",
                       "最近我搬到北京", "上个月我搬到北京"):
            with self.subTest(phrase=phrase), \
                    LiteMemoryStore(":memory:") as s:
                old = s.add_memory("fact", "我住在武汉")
                new = s.add_memory("fact", phrase)
                self.assertEqual(s.get_memory(old)["superseded_by"], new)
                self.assertEqual(
                    [h["id"] for h in s.recall("我住在哪里")], [new])
                self.assertEqual(s.current_state()["home_city"], "北京")

    def test_subjectless_continuation_after_first_person_supersedes(self):
        with LiteMemoryStore(":memory:") as s:
            old = s.add_memory("fact", "我住在武汉")
            new = s.add_memory("fact", "我搬家了，现在住在北京")
            self.assertEqual(s.get_memory(old)["superseded_by"], new)
            self.assertEqual([h["id"] for h in s.recall("我住在哪里")],
                             [new])
            self.assertEqual(s.current_state()["home_city"], "北京")
        # A message that starts with the time word and has no subject.
        with LiteMemoryStore(":memory:") as s:
            old = s.add_memory("fact", "我住在武汉")
            new = s.add_memory("fact", "现在住在北京")
            self.assertEqual(s.get_memory(old)["superseded_by"], new)
            self.assertEqual(s.current_state()["home_city"], "北京")

    def test_implied_self_does_not_apply_to_someone_else(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我住在武汉")
            s.add_memory("fact", "我朋友搬家了，现在住在广州")
            s.add_memory("fact", "我朋友上周搬到北京")
            self.assertEqual(s.stats()["superseded_memories"], 0)
            self.assertEqual(s.current_state()["home_city"], "武汉")
        # "他上周搬到…" is still a pronoun subject, not me.
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我住在武汉")
            s.add_memory("fact", "他上周搬到北京")
            self.assertEqual(s.stats()["superseded_memories"], 0)

    def test_time_phrasing_also_works_for_employer(self):
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("fact", "我在星辰科技工作")
            s.add_memory("fact", "我上周入职了腾讯")
            self.assertEqual(s.current_state()["employer"], "腾讯")
            self.assertEqual(s.stats()["superseded_memories"], 1)


if __name__ == "__main__":
    unittest.main()
