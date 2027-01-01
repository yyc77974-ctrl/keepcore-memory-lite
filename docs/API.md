# API reference / API 文档

## Install / 安装

```bash
pip install .            # from a source checkout / 源码目录安装
pip install keepcore_memory_lite-*.whl   # or a built wheel / 或安装 wheel
```

No runtime dependencies; Python 3.10+. You can also run from source
without installing (the examples do this). 零运行时依赖；也可不安装、
直接源码运行（示例即如此）。

## LiteMemoryStore

```python
from keepcore_lite import LiteMemoryStore, LAYERS

with LiteMemoryStore("memory.db") as store:   # or ":memory:"
    mid = store.add_memory("preference", "我喜欢早上喝茉莉花茶。", importance=0.8)
    hits = store.recall("我喜欢喝什么茶？", limit=5)
    rows = store.list_memories(layer="preference", limit=100)
    info = store.stats()
    store.delete_memory(mid)
    store.recall_by_emotion("joy")          # basic emotion tags
    store.timeline()                        # grouped by day
    store.export_timeline_markdown("diary.md")
    store.current_state()                   # {"home_city": ..., "employer": ...}
    store.export_json("backup.json")
    store.import_json("backup.json")
    store.supersede(mid, "我搬到了上海")   # explicit correction
    store.correction_history(mid)          # oldest -> current
    store.provenance(mid)                  # source/speaker/quote/trust
```

| Method | Notes |
|---|---|
| `LiteMemoryStore(path="keepcore_lite.db")` | One SQLite file; `":memory:"` for ephemeral. Thread-safe to share one instance; file stores use WAL + busy timeout. |
| `add_memory(layer, content, importance=0.5, trust=3, source='user', speaker=None, quote=None) -> str` | `layer` ∈ `fact`/`episode`/`method`/`preference`; `trust` 0-3 (0 external, 1 imported/inferred, 2 assistant, 3 user); `quote` is the verbatim original (defaults to content). A newer residence/employer/name statement for an explicit subject supersedes the older value. Returns the memory id. |
| `add(content, layer="fact", **kw) -> str` | Convenience alias. |
| `recall(query, limit=5, min_trust=0, include_superseded=False) -> list[dict]` | Bilingual lexical recall; tries to return `[]` when nothing clearly matches (lexical gate, not a guarantee). Superseded memories excluded by default. Each hit also carries `trust`, `source`, `speaker`, `quote`, `superseded_by`. |
| `list_memories(layer=None, limit=100, min_trust=0, include_superseded=False) -> list[dict]` | Newest first; optional layer/trust filters. |
| `supersede(memory_id, content, layer=None, **kw) -> str` | Explicit correction: store new version, retire the old (history kept). Returns new id. |
| `correction_history(memory_id) -> list[dict]` | Full correction chain, oldest first. |
| `provenance(memory_id) -> dict \| None` | Source, speaker, verbatim quote, trust, timestamp, superseded_by. |
| `stats() -> dict` | Active counts: `total_memories`, `layers`, `emotions`, `trust`, plus `superseded_memories` / `stored_memories`. |
| `delete_memory(memory_id) -> bool` | Basic row delete; `True` if a row was removed. |
| `export_json(path) -> int` | Writes all memories as JSON; returns count. |
| `import_json(path, preserve_trust=False) -> int` | Imports `export_json` format atomically (provenance + correction history preserved); imported trust capped at 1 unless `preserve_trust` (your own export). |
| `recall_by_emotion(emotion, limit=20) -> list[dict]` | Newest memories with a basic emotion tag (`joy`/`sadness`/`anger`/`fear`/`calm`/`surprise`/`affection`/`gratitude`, auto-tagged on write, negation-aware). Module-level `tag_emotion(text)` is also exported. |
| `timeline(limit=200, since=None, until=None) -> list[dict]` | Memories grouped by day, newest first: `[{"date": ..., "items": [...]}]`; inclusive ISO date bounds. |
| `export_timeline_markdown(path) -> int` | Writes the timeline as a Markdown diary; returns count. |
| `current_state() -> dict` | Basic read-only slots `home_city` / `employer` derived from your own latest statements (other people's facts and intended moves ignored). Automatic six-slot tracking with history/undo is full-edition. |
| `close()` | Idempotent; also via `with`. Using a closed store raises `ValueError`. |

CLI: `python -m keepcore_lite demo|add|recall|list|stats|delete|export|import|timeline|state|emotion|supersede|history` (add/recall/list accept trust & provenance flags)
(or `keepcore-lite ...` after `pip install .`).

## Upgrading Lite → Full / 从精简版升级到完整版

One-step import: export from Lite with `export_json()`, then import
the JSON file directly into the full edition (its `import_json` /
CLI `import` accepts the Lite export list; layers
`preference`/`fact` -> `profile`, `episode`/`method` unchanged, ids
and timestamps preserved). Do not open a Lite `.db` file with the
full edition. Pre-1.3.0 Lite rows carry no trust/provenance metadata; the
full edition caps imported rows at low trust by default (use its
preserve-trust option for your own Lite data), so review them before
treating them as trusted.

一键升级：先在精简版 `export_json()` 导出 JSON，再用完整版
`import_json` / CLI `import` 直接导入该文件（自动识别精简版导出
列表，层名 preference/fact→profile、episode/method 不变，保留
id 与时间）。不要用完整版直接打开精简版的 .db 文件。1.3.0 之前的旧数据没有
信任/溯源元数据，完整版默认把导入行压在低信任（自己的数据可用
其 preserve-trust 选项），复查后再纳入可信召回。
