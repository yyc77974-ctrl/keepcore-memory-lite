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
    store.export_json("backup.json")
    store.import_json("backup.json")
```

| Method | Notes |
|---|---|
| `LiteMemoryStore(path="keepcore_lite.db")` | One SQLite file; `":memory:"` for ephemeral. Thread-safe to share one instance; file stores use WAL + busy timeout. |
| `add_memory(layer, content, importance=0.5) -> str` | `layer` ∈ `fact`/`episode`/`method`/`preference`; `content` non-empty string; `importance` a number in [0, 1]. Invalid values raise `TypeError`/`ValueError`. Returns the memory id. |
| `add(content, layer="fact", **kw) -> str` | Convenience alias. |
| `recall(query, limit=5) -> list[dict]` | Bilingual lexical recall; tries to return `[]` when nothing clearly matches (lexical gate, not a guarantee). Each hit: `id`, `layer`, `content`, `importance`, `score`, `created_at`. |
| `list_memories(layer=None, limit=100) -> list[dict]` | Newest first; optional layer filter (validated). |
| `stats() -> dict` | `{"total_memories": int, "layers": {layer: count}}`. |
| `delete_memory(memory_id) -> bool` | Basic row delete; `True` if a row was removed. |
| `export_json(path) -> int` | Writes all memories as JSON; returns count. |
| `import_json(path) -> int` | Imports `export_json` format atomically: every row is validated first, and if any row is invalid nothing is written. |
| `close()` | Idempotent; also via `with`. Using a closed store raises `ValueError`. |

CLI: `python -m keepcore_lite demo|add|recall|list|stats|delete|export|import`
(or `keepcore-lite ...` after `pip install .`).

## Upgrading Lite → Full / 从精简版升级到完整版

One-step import: export from Lite with `export_json()`, then import
the JSON file directly into the full edition (its `import_json` /
CLI `import` accepts the Lite export list; layers
`preference`/`fact` -> `profile`, `episode`/`method` unchanged, ids
and timestamps preserved). Do not open a Lite `.db` file with the
full edition. Old Lite rows carry no trust/provenance metadata; the
full edition caps imported rows at low trust by default (use its
preserve-trust option for your own Lite data), so review them before
treating them as trusted.

一键升级：先在精简版 `export_json()` 导出 JSON，再用完整版
`import_json` / CLI `import` 直接导入该文件（自动识别精简版导出
列表，层名 preference/fact→profile、episode/method 不变，保留
id 与时间）。不要用完整版直接打开精简版的 .db 文件。旧数据没有
信任/溯源元数据，完整版默认把导入行压在低信任（自己的数据可用
其 preserve-trust 选项），复查后再纳入可信召回。
