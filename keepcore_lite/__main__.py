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
    a.add_argument("--trust", type=int, default=3)
    a.add_argument("--source", default="user")
    a.add_argument("--speaker", default=None)
    a.add_argument("--quote", default=None)
    r = sub.add_parser("recall"); r.add_argument("query")
    r.add_argument("--limit", type=int, default=5)
    r.add_argument("--min-trust", type=int, default=0)
    r.add_argument("--include-superseded", action="store_true")
    lst = sub.add_parser("list"); lst.add_argument("--layer", default=None)
    lst.add_argument("--min-trust", type=int, default=0)
    lst.add_argument("--include-superseded", action="store_true")
    sup = sub.add_parser("supersede"); sup.add_argument("memory_id")
    sup.add_argument("content")
    hist = sub.add_parser("history"); hist.add_argument("memory_id")
    sub.add_parser("stats")
    d = sub.add_parser("delete"); d.add_argument("memory_id")
    e = sub.add_parser("export"); e.add_argument("path")
    i = sub.add_parser("import"); i.add_argument("path")
    i.add_argument("--preserve-trust", action="store_true")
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
            print(s.add_memory(args.layer, args.content, trust=args.trust,
                               source=args.source, speaker=args.speaker,
                               quote=args.quote))
        elif args.cmd == "recall":
            for h in s.recall(args.query, limit=args.limit,
                              min_trust=args.min_trust,
                              include_superseded=args.include_superseded):
                print(f"[{h['layer']}] trust={h['trust']} "
                      f"{h['score']:.3f} {h['content']}")
        elif args.cmd == "list":
            for m in s.list_memories(
                    layer=args.layer, min_trust=args.min_trust,
                    include_superseded=args.include_superseded):
                print(f"{m['id']} [{m['layer']}] trust={m['trust']} "
                      f"{m['content']}")
        elif args.cmd == "supersede":
            print(s.supersede(args.memory_id, args.content))
        elif args.cmd == "history":
            for m in s.correction_history(args.memory_id):
                mark = " (superseded)" if m["superseded_by"] else ""
                print(f"{m['id']} [{m['layer']}]{mark} {m['content']}"
                      f"  quote: {m['quote']}")
        elif args.cmd == "stats":
            print(s.stats())
        elif args.cmd == "delete":
            print("deleted" if s.delete_memory(args.memory_id) else "not found")
        elif args.cmd == "export":
            print(f"exported {s.export_json(args.path)} memories to {args.path}")
        elif args.cmd == "import":
            print(f"imported {s.import_json(args.path, preserve_trust=args.preserve_trust)} memories from {args.path}")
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
