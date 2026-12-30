"""Minimal CLI: demo / add / recall / list / stats / delete / export / import /
timeline / state / emotion."""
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
    r.add_argument("--limit", type=int, default=5)
    lst = sub.add_parser("list"); lst.add_argument("--layer", default=None)
    sub.add_parser("stats")
    d = sub.add_parser("delete"); d.add_argument("memory_id")
    e = sub.add_parser("export"); e.add_argument("path")
    i = sub.add_parser("import"); i.add_argument("path")
    t = sub.add_parser("timeline"); t.add_argument("--export", default=None)
    sub.add_parser("state")
    em = sub.add_parser("emotion"); em.add_argument("emotion")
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
            for h in s.recall(args.query, limit=args.limit):
                print(f"[{h['layer']}] {h['score']:.3f} {h['content']}")
        elif args.cmd == "list":
            for m in s.list_memories(layer=args.layer):
                print(f"{m['id']} [{m['layer']}] {m['content']}")
        elif args.cmd == "stats":
            print(s.stats())
        elif args.cmd == "delete":
            print("deleted" if s.delete_memory(args.memory_id) else "not found")
        elif args.cmd == "export":
            print(f"exported {s.export_json(args.path)} memories to {args.path}")
        elif args.cmd == "import":
            print(f"imported {s.import_json(args.path)} memories from {args.path}")
        elif args.cmd == "timeline":
            if args.export:
                print(f"exported {s.export_timeline_markdown(args.export)} "
                      f"memories to {args.export}")
            else:
                for group in s.timeline():
                    print(group["date"])
                    for m in group["items"]:
                        print(f"  [{m['layer']}] {m['content']}")
        elif args.cmd == "state":
            print(s.current_state())
        elif args.cmd == "emotion":
            for m in s.recall_by_emotion(args.emotion):
                print(f"[{m['layer']}] {m['content']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
