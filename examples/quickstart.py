#!/usr/bin/env python3
"""Keepcore Memory Lite quickstart (all data fictional)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from keepcore_lite import LiteMemoryStore  # noqa: E402

with LiteMemoryStore(":memory:") as store:
    store.add_memory("preference", "我喜欢早上喝茉莉花茶。")
    store.add_memory("preference", "I prefer jasmine tea in the morning.")
    store.add_memory("fact", "Mina lives in Wuhan and works as a designer.")
    for q in ("我喜欢喝什么茶？", "What tea do I prefer?", "Mina 住在哪里？"):
        hits = store.recall(q, limit=2)
        print(q, "->", hits[0]["content"] if hits else "(no match)")
print("OK")
