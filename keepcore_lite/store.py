"""Basic layered memory store with bilingual lexical recall (Lite edition).

Deliberately small: add / recall / list / delete / stats / export / import,
plus basic emotion tags, a timeline export, and read-only derived state
slots (home city / employer). No trust grading, no verbatim provenance,
no automatic state tracking with undo, no vectors, no live UI.
"""
from __future__ import annotations

import json
import math
import re
import sqlite3
import threading
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

LAYERS = ("fact", "episode", "method", "preference")

# Small built-in synonym table so paraphrases still match (Lite subset).
_SYNONYMS = {
    "喜欢": ["爱", "偏好", "prefer", "like", "love"],
    "住": ["居住", "搬", "搬到", "live", "lives", "home"],
    "住在": ["搬到", "搬", "居住"],
    "搬": ["住", "住在"],
    "搬到": ["住在", "住"],
    "忌口": ["过敏"],
    "过敏": ["忌口"],
    "工作": ["上班", "职业", "work", "job"],
    "名字": ["叫", "name", "called"],
    "prefer": ["like", "love", "喜欢"],
    "live": ["lives", "home", "住"],
    "work": ["job", "工作"],
}
_STOP = set("的了是我们在有和就都不人这一个上也到说要去你会着没有看好自己他她它吗呢吧啊我你") | set(
    "the a an is are was were i you he she it we they my your his her "
    "what where when who how do does did to of in on at for and or".split())
# Function-word / question phrases: never evidence on their own, even
# though some characters are not single-char stopwords (e.g. 我的/多少).
_STOP_PHRASES = {
    "我的", "你的", "他的", "她的", "它的", "我们", "你们", "他们", "她们",
    "什么", "多少", "哪里", "哪儿", "怎么", "怎样", "为什么", "是不是",
    "有没有", "可以", "请问", "告诉", "知道", "这个", "那个", "这些", "那些",
}
# Words signalling a newer state; a matching newer statement outranks
# an older one on the same topic.
_UPDATE_MARKERS = ("搬到", "搬去", "现在", "已经", "改成", "换成", "不再",
                   "不吃", "不喝", "不用", "辞职", "入职", "上个月", "最近")
_WORD = re.compile(r"[a-z0-9]+")
_CJK = re.compile(r"[\u4e00-\u9fff]")
# Other-person subjects whose facts must not answer a first-person
# question ("我朋友搬到广州" is not where *I* live; "妈妈的生日"
# is not *my* birthday).
_OTHER_PERSONS = ("朋友|妈妈|爸爸|母亲|父亲|哥哥|姐姐|弟弟|妹妹|"
                  "同事|老板|老师|同学|邻居|室友|房东|客户|他|她")
_SELF_RESIDENCE = re.compile(
    r"(?:^|[，。；、\s])(?:上个月|上周|最近|刚|现在|目前|已经)?我"
    r"(?:上个月|上周|最近|刚|现在|目前|已经|从[^，。；]*?)?"
    r"(?:住在|搬到|搬去|搬家到|居住在|住)")
_OTHER_RESIDENCE = re.compile(
    rf"(?:{_OTHER_PERSONS})[^，。；]{{0,6}}?(?:住在|搬到|搬去|搬家到|居住)")
# Intended / hypothetical / negated moves are not a current address:
# "我想以后搬到深圳" / "我不打算搬到深圳" must not outrank "我住在北京".
_HYPOTHETICAL_MOVE = re.compile(
    r"(?:想|打算|计划|希望|准备|以后|将来|不打算|不想|不会|不搬|没搬|要是|如果|假如|差点|险些|就好了|听说|据说)"
    r"[^，。；]{0,8}?(?:搬到|搬去|搬家|住到|搬)")
_CURRENT_RESIDENCE = re.compile(r"(?:现在|目前)(?:住在|住|居住在)")

# Basic emotion tagging (Lite subset): 8 categories, bilingual keyword
# lexicon. The full edition adds valence/arousal/intensity scoring and
# emotion-aware recall weighting.
EMOTIONS = {
    "joy": ("开心", "高兴", "快乐", "幸福", "兴奋", "happy", "joy",
            "glad", "excited", "delighted"),
    "sadness": ("难过", "伤心", "悲伤", "哭", "失落", "sad", "unhappy",
                "depressed", "cry"),
    "anger": ("生气", "愤怒", "恼火", "讨厌", "angry", "mad", "furious",
              "annoyed"),
    "fear": ("害怕", "恐惧", "担心", "焦虑", "紧张", "afraid", "scared",
             "anxious", "worried", "nervous"),
    "calm": ("平静", "安心", "放松", "calm", "relaxed", "peaceful"),
    "surprise": ("惊讶", "吃惊", "没想到", "surprised", "amazed",
                 "shocked"),
    "affection": ("喜欢", "爱", "想念", "亲爱", "love", "miss you",
                  "adore"),
    "gratitude": ("谢谢", "感谢", "感激", "thank", "grateful",
                  "appreciate"),
}
_NEGATION = ("不", "没", "别", "not ", "never ", "no longer ")
_ASCII_WORD = re.compile(r"^[a-z0-9 ]+$")
_EN_NEG_RE = re.compile(
    r"(?:\b(?:not|never|no\s+longer|don't|doesn't|didn't|isn't|aren't|"
    r"wasn't|weren't|won't|can't)\s+(?:\w+\s+){0,1})$", re.IGNORECASE)
_LOOKBACK_CHARS = 18


def _emotion_patterns():
    compiled = {}
    for emotion, words in EMOTIONS.items():
        items = []
        for word in words:
            if _ASCII_WORD.match(word):
                # Word boundaries: "cry" in "cryptocurrency" and
                # "love" in "glove" must not trigger false tags.
                pat = re.compile(r"\b" + re.escape(word) + r"\b",
                                 re.IGNORECASE)
            else:
                pat = re.compile(re.escape(word))
            items.append((word, pat))
        compiled[emotion] = items
    return compiled


_EMOTION_PATTERNS = _emotion_patterns()


def tag_emotion(text: str) -> list[str]:
    """Return basic emotion tags for *text* (possibly empty).

    Keyword-based and bilingual; a negated keyword ("不开心",
    "not very happy", "never sad", "no longer love") does not count.
    English keywords match on word boundaries only.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    low = text.lower()
    tags = []
    for emotion, items in _EMOTION_PATTERNS.items():
        hit = False
        for word, pat in items:
            is_ascii = bool(_ASCII_WORD.match(word))
            for m in pat.finditer(low):
                window = low[max(0, m.start() - _LOOKBACK_CHARS):m.start()]
                # Chinese negators count only directly before the
                # keyword ("不开心", not "特别开心"); English ones
                # may sit further back ("not very happy").
                zh_tail = window[-4:]
                negated = ((zh_tail[-1:] in ("不", "没", "别")
                            and not zh_tail.endswith("特别"))
                           or (is_ascii and bool(_EN_NEG_RE.search(window))))
                if not negated:
                    hit = True
                    break
            if hit:
                break
        if hit:
            tags.append(emotion)
    return tags


def _attribution_blocked(query: str, content: str) -> bool:
    """Basic attribution gate (Lite subset of the full edition's).

    Blocks another person's fact, or a merely intended/negated move,
    from answering a first-person current-state question. Questions
    that ask about that person ("我朋友住在哪里", "妈妈生日") or
    about the intention itself ("我打算搬到哪里") are not blocked.
    """
    q = query.lower()
    c = content.lower()
    # Possessive attribute: "我的生日" vs "妈妈的生日".
    m = re.search(r"我的([\u4e00-\u9fff]{2,4})", query)
    if m:
        noun = m.group(1)
        for cand in (noun, noun[:2]):
            if (re.search(rf"(?:{_OTHER_PERSONS})的?{cand}", content)
                    and f"我的{cand}" not in content
                    and f"我{cand}" not in content):
                return True
    if "my birthday" in q and "birthday" in c and "my birthday" not in c:
        if any(p in c for p in ("mom", "mother", "dad", "father",
                                 "friend", "his", "her")):
            return True
    # Residence: first-person question not naming another person.
    asks_other = bool(re.search(rf"(?:{_OTHER_PERSONS})", query))
    if "我" in query and any(w in query for w in ("住", "搬")) \
            and not asks_other:
        if _OTHER_RESIDENCE.search(content) \
                and not _SELF_RESIDENCE.search(content):
            return True
        if re.search(r"(?:听说|据说)[^，。；]*(?:搬到|搬去|搬家|住在)", content) \
                and not any(w in query for w in ("听说", "据说")):
            return True
        intention_query = any(w in query for w in
                              ("想", "打算", "计划", "以后", "希望"))
        if _HYPOTHETICAL_MOVE.search(content) and not intention_query \
                and not _CURRENT_RESIDENCE.search(content):
            return True
    if re.search(r"where do i live", q):
        if re.search(r"\b(friend|mom|mother|dad|father|he|she)\b[^.]*"
                     r"\b(lives|moved|moving)\b", c) \
                and not re.search(r"\bi (live|moved)\b", c):
            return True
        if re.search(r"\b(want|plan|planning|hope|won't|will not|"
                     r"don't plan)\b[^.]*\bmove\b", c) \
                and "plan" not in q and "want" not in q:
            return True
    return False


def _tokens(text: str) -> list[str]:
    text = text.lower()
    toks = [t for t in _WORD.findall(text) if t not in _STOP and len(t) > 1]
    cjk = _CJK.findall(text)
    toks += [c for c in cjk if c not in _STOP]
    for i in range(len(cjk) - 1):
        bigram = "".join(cjk[i:i + 2])
        # Drop pure-stopword and function/question bigrams (我的/我们/多少)
        # so they can never be the reason a memory is returned.
        if bigram in _STOP_PHRASES:
            continue
        if all(c in _STOP for c in bigram):
            continue
        toks.append(bigram)
    return toks


def _is_strong(tok: str) -> bool:
    """Strong evidence: a multi-character token with a non-stopword
    character, excluding function/question phrases."""
    return (len(tok) > 1 and tok not in _STOP_PHRASES
            and any(c not in _STOP for c in tok))


def _expand(tokens: list[str]) -> Counter:
    out = Counter()
    for t in tokens:
        out[t] += 1.0
        for syn in _SYNONYMS.get(t, []):
            out[syn] += 0.6
    return out


def _validate_layer(layer):
    if not isinstance(layer, str) or layer not in LAYERS:
        raise ValueError(f"layer must be one of {LAYERS}")
    return layer


def _validate_content(content):
    if not isinstance(content, str):
        raise TypeError("content must be a string")
    content = content.strip()
    if not content:
        raise ValueError("content must be non-empty")
    return content


def _validate_importance(importance):
    if isinstance(importance, bool) or not isinstance(importance, (int, float)):
        raise TypeError("importance must be a number between 0 and 1")
    value = float(importance)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError("importance must be between 0 and 1")
    return value


def _validate_limit(limit):
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise TypeError("limit must be a positive integer")
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    return limit


class LiteMemoryStore:
    """One SQLite file. `path=':memory:'` for ephemeral use.

    A single instance is safe to share between threads (operations are
    serialized with a lock). File-backed stores use WAL mode and a busy
    timeout so separate processes/instances can read while one writes.
    """

    def __init__(self, path: str | Path = "keepcore_lite.db"):
        if not isinstance(path, (str, Path)) or not str(path):
            raise TypeError("path must be a non-empty string or Path")
        self._lock = threading.RLock()
        self._closed = False
        self._conn = sqlite3.connect(str(path), timeout=5.0,
                                     check_same_thread=False)
        self._path = str(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA busy_timeout = 5000")
        # Overwrite freed pages with zeros so deleted text does not
        # linger in the database file.
        self._conn.execute("PRAGMA secure_delete = ON")
        if str(path) != ":memory:":
            self._conn.execute("PRAGMA journal_mode = WAL")
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS memories ("
            " id TEXT PRIMARY KEY, layer TEXT NOT NULL, content TEXT NOT NULL,"
            " importance REAL NOT NULL DEFAULT 0.5, created_at TEXT NOT NULL,"
            " emotions TEXT NOT NULL DEFAULT '[]')")
        # Migrate pre-1.2.0 databases: add the emotions column and
        # backfill tags for existing rows.
        cols = {r[1] for r in self._conn.execute(
            "PRAGMA table_info(memories)").fetchall()}
        if "emotions" not in cols:
            self._conn.execute(
                "ALTER TABLE memories ADD COLUMN emotions"
                " TEXT NOT NULL DEFAULT '[]'")
            for row in self._conn.execute(
                    "SELECT id, content FROM memories").fetchall():
                self._conn.execute(
                    "UPDATE memories SET emotions=? WHERE id=?",
                    (json.dumps(tag_emotion(row["content"])), row["id"]))
        self._conn.commit()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()

    def _check_open(self):
        if self._closed:
            raise ValueError("store is closed")

    # -- write ---------------------------------------------------------
    def add_memory(self, layer: str, content: str, importance: float = 0.5) -> str:
        layer = _validate_layer(layer)
        content = _validate_content(content)
        importance = _validate_importance(importance)
        mid = uuid.uuid4().hex[:16]
        with self._lock:
            self._check_open()
            with self._conn:  # transaction: commit or roll back as a unit
                self._conn.execute(
                    "INSERT INTO memories VALUES (?,?,?,?,?,?)",
                    (mid, layer, content, importance,
                     datetime.now(timezone.utc).isoformat(),
                     json.dumps(tag_emotion(content))))
        return mid

    def add(self, content: str, layer: str = "fact", **kw) -> str:
        return self.add_memory(layer, content, **kw)

    # -- read ----------------------------------------------------------
    def recall(self, query: str, limit: int = 5) -> list[dict]:
        """Lexical recall. Tries to return [] when nothing clearly
        matches (a lexical gate, not an absolute guarantee).

        Lite scans all memories in memory to score them; that is fine
        for small local stores (hundreds to a few thousand entries).
        Indexed retrieval at larger scale is a full-edition feature.
        """
        if not isinstance(query, str):
            raise TypeError("query must be a string")
        limit = _validate_limit(limit)
        q = _expand(_tokens(query))
        if not q:
            return []
        with self._lock:
            self._check_open()
            rows = self._conn.execute(
                "SELECT rowid AS _seq, * FROM memories "
                "ORDER BY created_at, rowid").fetchall()
        docs = [(r, Counter(_tokens(r["content"]))) for r in rows]
        df = Counter()
        for _, d in docs:
            df.update(set(d))
        n = max(len(docs), 1)
        # Evidence gate: a hit needs a strong token, or a single
        # content character covering (nearly) the whole query
        # (e.g. query "猫"). One shared character inside a longer
        # question ("今天天气怎么样" vs "昨天…") is not evidence.
        q_meaningful = {t for t in _tokens(query)}
        scored = []
        for idx, (row, doc) in enumerate(docs):
            if _attribution_blocked(query, row["content"]):
                continue
            score = 0.0
            matched = set()
            for tok, qw in q.items():
                if tok in doc:
                    matched.add(tok)
                    idf = math.log(1 + n / (1 + df[tok]))
                    score += qw * idf * (1 + math.log(doc[tok]))
            if score <= 0:
                continue
            strong = any(_is_strong(tok) for tok in matched)
            coverage = (len(matched & q_meaningful) / len(q_meaningful)
                        if q_meaningful else 0.0)
            single_char_ok = (len(q_meaningful) <= 2 and coverage >= 0.5
                              and any(len(t) == 1 and t not in _STOP
                                      for t in matched))
            if not (strong or single_char_ok):
                continue
            if not strong and coverage < 0.5:
                continue
            # Recency: newer statements outrank older ones on the
            # same topic; update markers ("搬到/现在/不再") boost more.
            recency = idx / max(len(docs) - 1, 1) if len(docs) > 1 else 1.0
            factor = (0.7 + 0.6 * row["importance"]) * (0.8 + 0.45 * recency)
            if any(m in row["content"] for m in _UPDATE_MARKERS):
                factor *= 1.35
            scored.append((score * factor, row))
        scored.sort(key=lambda x: (-x[0], -x[1]["_seq"]))
        return [{"id": r["id"], "layer": r["layer"], "content": r["content"],
                 "importance": r["importance"], "score": round(s, 3),
                 "emotions": json.loads(r["emotions"]),
                 "created_at": r["created_at"]} for s, r in scored[:limit]]

    def list_memories(self, layer: str | None = None, limit: int = 100) -> list[dict]:
        if layer is not None:
            layer = _validate_layer(layer)
        limit = _validate_limit(limit)
        with self._lock:
            self._check_open()
            if layer:
                rows = self._conn.execute(
                    "SELECT * FROM memories WHERE layer=? ORDER BY created_at DESC LIMIT ?",
                    (layer, limit)).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM memories ORDER BY created_at DESC LIMIT ?",
                    (limit,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["emotions"] = json.loads(d["emotions"])
            out.append(d)
        return out

    def recall_by_emotion(self, emotion: str, limit: int = 20) -> list[dict]:
        """Newest memories carrying a basic emotion tag."""
        if emotion not in EMOTIONS:
            raise ValueError(f"emotion must be one of {tuple(EMOTIONS)}")
        limit = _validate_limit(limit)
        with self._lock:
            self._check_open()
            rows = self._conn.execute(
                "SELECT * FROM memories ORDER BY created_at DESC, rowid DESC"
            ).fetchall()
        out = []
        for r in rows:
            tags = json.loads(r["emotions"])
            if emotion in tags:
                d = dict(r)
                d["emotions"] = tags
                out.append(d)
                if len(out) >= limit:
                    break
        return out

    def timeline(self, limit: int = 200, since: str | None = None,
                 until: str | None = None) -> list[dict]:
        """Memories grouped by day, newest day first.

        ``since``/``until`` are inclusive ISO date/datetime strings.
        Returns ``[{"date": "YYYY-MM-DD", "items": [...]}, ...]``.
        """
        limit = _validate_limit(limit)
        for name, value in (("since", since), ("until", until)):
            if value is not None and not isinstance(value, str):
                raise TypeError(f"{name} must be an ISO date string")
        with self._lock:
            self._check_open()
            rows = self._conn.execute(
                "SELECT * FROM memories ORDER BY created_at DESC, rowid DESC"
            ).fetchall()
        groups: dict[str, list[dict]] = {}
        count = 0
        for r in rows:
            day = r["created_at"][:10]
            if since and day < since[:10]:
                continue
            if until and day > until[:10]:
                continue
            d = dict(r)
            d["emotions"] = json.loads(d["emotions"])
            groups.setdefault(day, []).append(d)
            count += 1
            if count >= limit:
                break
        return [{"date": day, "items": items}
                for day, items in groups.items()]

    def export_timeline_markdown(self, path: str | Path) -> int:
        """Write the timeline as a readable Markdown diary; returns
        the number of memories written."""
        if not isinstance(path, (str, Path)) or not str(path):
            raise TypeError("path must be a non-empty string or Path")
        groups = self.timeline(limit=100000)
        lines = ["# Memory timeline / 记忆时间线", ""]
        total = 0
        for group in groups:
            lines.append(f"## {group['date']}")
            lines.append("")
            for item in group["items"]:
                tags = (f" [{', '.join(item['emotions'])}]"
                        if item["emotions"] else "")
                lines.append(f"- ({item['layer']}){tags} {item['content']}")
                total += 1
            lines.append("")
        Path(path).write_text("\n".join(lines), encoding="utf-8")
        return total

    def current_state(self) -> dict:
        """Basic read-only state slots derived from your own latest
        statements: ``home_city`` and ``employer`` (None if unknown).

        Derived on the fly from stored memories — other people's
        facts and merely intended/hypothetical changes are ignored.
        Automatic tracking with history/undo across six slots is a
        full-edition feature.
        """
        with self._lock:
            self._check_open()
            rows = self._conn.execute(
                "SELECT content FROM memories"
                " ORDER BY created_at, rowid").fetchall()
        state: dict[str, str | None] = {"home_city": None,
                                        "employer": None}
        city_res = (
            re.compile(r"我(?:上个月|上周|最近|刚|现在|目前|已经)?"
                       r"(?:住在|搬到|搬去|搬家到|居住在)"
                       r"([^\s，。；、]{2,12})"),
            re.compile(r"\bI (?:live in|moved to) ([A-Z][A-Za-z ]{1,30})"),
        )
        employer_res = (
            re.compile(r"我(?:上个月|上周|最近|刚|现在|目前|已经)?"
                       r"(?:入职了?|加入了?|在)([^\s，。；、]{2,20}?)"
                       r"(?:工作|上班|任职)"),
            re.compile(r"我(?:上个月|上周|最近|刚|现在|目前|已经)?"
                       r"(?:入职了?|加入了)([^\s，。；、]{2,20})"),
            re.compile(r"\bI (?:work at|joined) ([A-Z][A-Za-z0-9 &]{1,30})"),
        )
        for row in rows:
            content = row["content"]
            if _HYPOTHETICAL_MOVE.search(content):
                continue
            for pattern in city_res:
                m = pattern.search(content)
                if m and not _OTHER_RESIDENCE.search(content):
                    value = m.group(1).strip(" 了。.")
                    if value:
                        state["home_city"] = value
                    break
            if re.search(r"(?:想|打算|计划|希望|要是|如果|假如|差点)"
                         r"[^，。；]{0,8}?(?:入职|加入|去.*工作)", content):
                continue
            for pattern in employer_res:
                m = pattern.search(content)
                if m:
                    value = m.group(1).strip(" 了。.")
                    if value and value not in ("家", "这里", "那里"):
                        state["employer"] = value
                    break
        return state

    def stats(self) -> dict:
        with self._lock:
            self._check_open()
            rows = self._conn.execute(
                "SELECT layer, COUNT(*) c FROM memories GROUP BY layer").fetchall()
            emotion_rows = self._conn.execute(
                "SELECT emotions FROM memories").fetchall()
        layers = {r["layer"]: r["c"] for r in rows}
        emotions = Counter()
        for r in emotion_rows:
            emotions.update(json.loads(r["emotions"]))
        return {"total_memories": sum(layers.values()), "layers": layers,
                "emotions": dict(emotions)}

    # -- delete / portability ------------------------------------------
    def delete_memory(self, memory_id: str) -> bool:
        """Basic row delete. (Thorough purge across indexes/provenance is
        a full-edition feature.)"""
        if not isinstance(memory_id, str) or not memory_id.strip():
            raise ValueError("memory_id must be a non-empty string")
        with self._lock:
            self._check_open()
            with self._conn:
                cur = self._conn.execute(
                    "DELETE FROM memories WHERE id=?", (memory_id,))
            deleted = cur.rowcount > 0
            if deleted and self._path != ":memory:":
                # Flush the WAL so zeroed pages reach the main file
                # and no copy of the deleted text remains on disk.
                self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            return deleted

    def export_json(self, path: str | Path) -> int:
        if not isinstance(path, (str, Path)) or not str(path):
            raise TypeError("path must be a non-empty string or Path")
        with self._lock:
            self._check_open()
            rows = []
            for r in self._conn.execute(
                    "SELECT id, layer, content, importance, created_at,"
                    " emotions FROM memories"
                    " ORDER BY created_at, rowid").fetchall():
                d = dict(r)
                d["emotions"] = json.loads(d["emotions"])
                rows.append(d)
        Path(path).write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                              encoding="utf-8")
        return len(rows)

    def import_json(self, path: str | Path) -> int:
        """Import rows previously written by export_json(), atomically.

        The file must be a JSON list of objects with a required
        "content" field and optional "layer" / "importance" / "id" /
        "created_at". Exported id and created_at are preserved (and
        file order is kept), so a round-trip does not lose identity,
        timestamps, or old/new ordering. Every row is validated
        before anything is written; if any row is invalid or an id
        duplicates an existing/file row, nothing is imported.
        """
        if not isinstance(path, (str, Path)) or not str(path):
            raise TypeError("path must be a non-empty string or Path")
        rows = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(rows, list):
            raise ValueError("import file must contain a JSON list")
        prepared = []
        seen_ids = set()
        for r in rows:
            if not isinstance(r, dict) or "content" not in r:
                raise ValueError("each imported row must be an object with 'content'")
            mid = r.get("id") or uuid.uuid4().hex[:16]
            if not isinstance(mid, str) or not mid.strip():
                raise ValueError("imported 'id' must be a non-empty string")
            if mid in seen_ids:
                raise ValueError(f"duplicate id in import file: {mid}")
            seen_ids.add(mid)
            created = r.get("created_at") or datetime.now(timezone.utc).isoformat()
            if not isinstance(created, str):
                raise ValueError("imported 'created_at' must be an ISO string")
            try:
                datetime.fromisoformat(created.replace("Z", "+00:00"))
            except ValueError:
                raise ValueError(
                    "imported 'created_at' must be an ISO timestamp") from None
            content = _validate_content(r["content"])
            emotions = r.get("emotions")
            if emotions is None:
                emotions = tag_emotion(content)
            elif (not isinstance(emotions, list)
                    or any(e not in EMOTIONS for e in emotions)):
                raise ValueError(
                    f"imported 'emotions' must be a list drawn from "
                    f"{tuple(EMOTIONS)}")
            prepared.append((mid,
                             _validate_layer(r.get("layer", "fact")),
                             content,
                             _validate_importance(r.get("importance", 0.5)),
                             created,
                             json.dumps(emotions)))
        with self._lock:
            self._check_open()
            existing = {r[0] for r in self._conn.execute(
                "SELECT id FROM memories").fetchall()}
            dup = seen_ids & existing
            if dup:
                raise ValueError(f"id already exists, nothing imported: {sorted(dup)}")
            with self._conn:  # all rows or none, in file order
                self._conn.executemany(
                    "INSERT INTO memories VALUES (?,?,?,?,?,?)", prepared)
        return len(prepared)


MemoryStore = LiteMemoryStore
