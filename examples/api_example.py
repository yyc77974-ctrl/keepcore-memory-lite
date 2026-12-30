#!/usr/bin/env python3
"""API example: validation, stats, export/import (all data fictional)."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from keepcore_lite import LiteMemoryStore  # noqa: E402

with LiteMemoryStore(":memory:") as store:
    store.add_memory("preference", "我喜欢早上喝茉莉花茶。", importance=0.8)
    store.add_memory("fact", "Mina lives in Wuhan.")
    print(store.recall("我喜欢喝什么茶？")[0]["content"])
    print(store.stats())
    try:
        store.add_memory("fact", "bad", importance=2)
    except ValueError as e:
        print("rejected:", e)
    with tempfile.TemporaryDirectory() as d:
        backup = Path(d) / "backup.json"
        print("exported", store.export_json(backup))
        with LiteMemoryStore(":memory:") as restored:
            print("imported", restored.import_json(backup))
print("OK")
