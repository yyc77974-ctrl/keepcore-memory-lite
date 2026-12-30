"""Basic layered memory store with bilingual lexical recall (Lite edition).

Deliberately small: add / recall / list / delete / stats / export / import.
No trust grading, no verbatim provenance, no state tracking, no vectors.
"""
from __future__ import annotations

import json
import math
import re
import sqlite3
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

LAYERS = ("fact", "episode", "method", "preference")

# Small built-in synonym table so paraphrases still match (Lite subset).
_SYNONYMS = {
    "喜欢": ["爱", "偏好", "prefer", "like", "love"],
    "住": ["居住", "live", "lives", "home"],
    "工作": ["上班", "职业", "work", "job"],
    "名字": ["叫", "name", "called"],
    "prefer": ["like", "love", "喜欢"],
    "live": ["lives", "home", "住"],
    "work": ["job", "工作"],
}
_STOP = set("的了是我们在有和就都不人这一个上也到说要去你会着没有看好自己他她它吗呢吧啊") | set(
    "the a an is are was were i you he she it we they my your his her "
    "what where when who how do does did to of in on at for and or".split())
_WORD = re.compile(r"[a-z0-9]+")
_CJK = re.compile(r"[\u4e00-\u9fff]")


def _tokens(text: str) -> list[str]:
    text = text.lower()
    toks = [t for t in _WORD.findall(text) if t not in _STOP and len(t) > 1]
    cjk = _CJK.findall(text)
    toks += [c for c in cjk if c not in _STOP]
    toks += ["".join(cjk[i:i + 2]) for i in range(len(cjk) - 1)]
    return toks


def _is_strong(tok: str) -> bool:
    """A hit is strong evidence only if it is a multi-character token
    containing at least one non-stopword character. A pure-stopword
    CJK bigram (e.g. \u6211\u4eec / \u662f\u7684) is not evidence."""
    return len(tok) > 1 and any(c not in _STOP for c in tok)


def _expand(tokens: list[str]) -> Counter:
    out = Counter()
    for t in tokens:
        out[t] += 1.0
        for syn in _SYNONYMS.get(t, []):
            out[syn] += 0.6
    return out


class LiteMemoryStore:
    """One SQLite file. `path=':memory:'` for ephemeral use."""

    def __init__(self, path: str | Path = "keepcore_lite.db"):
        self._conn = sqlite3.connect(str(path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS memories ("
            " id TEXT PRIMARY KEY, layer TEXT NOT NULL, content TEXT NOT NULL,"
            " importance REAL NOT NULL DEFAULT 0.5, created_at TEXT NOT NULL)")
        self._conn.commit()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self._conn.close()

    # -- write ---------------------------------------------------------
    def add_memory(self, layer: str, content: str, importance: float = 0.5) -> str:
        if layer not in LAYERS:
            raise ValueError(f"layer must be one of {LAYERS}")
        content = (content or "").strip()
        if not content:
            raise ValueError("content must be non-empty")
        mid = uuid.uuid4().hex[:16]
        self._conn.execute(
            "INSERT INTO memories VALUES (?,?,?,?,?)",
            (mid, layer, content, float(importance),
             datetime.now(timezone.utc).isoformat()))
        self._conn.commit()
        return mid

    def add(self, content: str, layer: str = "fact", **kw) -> str:
        return self.add_memory(layer, content, **kw)

    # -- read ----------------------------------------------------------
    def recall(self, query: str, limit: int = 5) -> list[dict]:
        """Lexical recall. Returns [] when nothing matches (no guessing).

        Lite scans all memories in memory to score them; that is fine
        for small local stores (hundreds to a few thousand entries).
        Indexed retrieval at larger scale is a full-edition feature.
        """
        q = _expand(_tokens(query))
        if not q:
            return []
        rows = self._conn.execute("SELECT * FROM memories").fetchall()
        docs = [(r, Counter(_tokens(r["content"]))) for r in rows]
        df = Counter()
        for _, d in docs:
            df.update(set(d))
        n = max(len(docs), 1)
        scored = []
        for row, doc in docs:
            score = 0.0
            for tok, qw in q.items():
                if tok in doc:
                    idf = math.log(1 + n / (1 + df[tok]))
                    score += qw * idf * (1 + math.log(doc[tok]))
            # Require at least one strong hit: an English word or a CJK
            # bigram containing a non-stopword character. A lone CJK
            # character or a pure-stopword bigram is not evidence.
            strong = any(_is_strong(tok) for tok in q if tok in doc)
            if score > 0 and strong:
                scored.append((score * (0.7 + 0.6 * row["importance"]), row))
        scored.sort(key=lambda x: -x[0])
        return [{"id": r["id"], "layer": r["layer"], "content": r["content"],
                 "importance": r["importance"], "score": round(s, 3),
                 "created_at": r["created_at"]} for s, r in scored[:limit]]

    def list_memories(self, layer: str | None = None, limit: int = 100) -> list[dict]:
        if layer:
            rows = self._conn.execute(
                "SELECT * FROM memories WHERE layer=? ORDER BY created_at DESC LIMIT ?",
                (layer, limit)).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM memories ORDER BY created_at DESC LIMIT ?",
                (limit,)).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict:
        rows = self._conn.execute(
            "SELECT layer, COUNT(*) c FROM memories GROUP BY layer").fetchall()
        layers = {r["layer"]: r["c"] for r in rows}
        return {"total_memories": sum(layers.values()), "layers": layers}

    # -- delete / portability ------------------------------------------
    def delete_memory(self, memory_id: str) -> bool:
        """Basic row delete. (Thorough purge across indexes/provenance is
        a full-edition feature.)"""
        cur = self._conn.execute("DELETE FROM memories WHERE id=?", (memory_id,))
        self._conn.commit()
        return cur.rowcount > 0

    def export_json(self, path: str | Path) -> int:
        rows = self.list_memories(limit=1_000_000)
        Path(path).write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                              encoding="utf-8")
        return len(rows)

    def import_json(self, path: str | Path) -> int:
        """Import rows previously written by export_json().

        Only that format is guaranteed: a JSON list of objects with a
        required "content" field and optional "layer" / "importance".
        Other shapes are not validated and may raise.
        """
        rows = json.loads(Path(path).read_text(encoding="utf-8"))
        count = 0
        for r in rows:
            self.add_memory(r.get("layer", "fact"), r["content"],
                            r.get("importance", 0.5))
            count += 1
        return count


MemoryStore = LiteMemoryStore
