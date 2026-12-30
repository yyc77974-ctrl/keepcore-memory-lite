"""Minimal CLI: demo / add / recall / list / stats."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from keepcore_lite import LiteMemoryStore  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(prog="keepcore-lite")
    p.add_argument("--db", default="keepcore_lite.db")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    a = sub.add_parser("add"); a.add_argument("content")
    a.add_argument("--layer", default="fact")
    r = sub.add_parser("recall"); r.add_argument("query")
    sub.add_parser("list"); sub.add_parser("stats")
    args = p.parse_args(argv)

    if args.cmd == "demo":
        with LiteMemoryStore(":memory:") as s:
            s.add_memory("preference", "我喜欢早上喝茉莉花茶。")
            s.add_memory("preference", "I prefer jasmine tea in the morning.")
            s.add_memory("fact", "Mina lives in Wuhan and works as a designer.")
            for q in ("我喜欢喝什么茶？", "What tea do I prefer?", "Mina 住在哪里？"):
                hits = s.recall(q, limit=2)
                print(q, "->", hits[0]["content"] if hits else "(no match)")
        return 0

    with LiteMemoryStore(args.db) as s:
        if args.cmd == "add":
            print(s.add_memory(args.layer, args.content))
        elif args.cmd == "recall":
            for h in s.recall(args.query):
                print(f"[{h['layer']}] {h['score']:.3f} {h['content']}")
        elif args.cmd == "list":
            for m in s.list_memories():
                print(f"[{m['layer']}] {m['content']}")
        elif args.cmd == "stats":
            print(s.stats())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
