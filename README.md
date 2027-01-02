# Keepcore Memory Lite

**Corrections retire old facts. Every memory keeps its source. Nobody gets mixed up.**
Free, open-source memory for long-running AI agents: correction-supersede,
speaker provenance, no cross-person leaks, empty instead of guessing.
Zero runtime dependencies · one SQLite file · offline by default · bilingual lexical recall.

**会改口、说得清出处、不串人 —— 给长期运行 AI Agent 的免费开源记忆库。**
改口后旧值退休、原话/说话人溯源、不把别人的事实串成你的、没匹配不硬凑。
零运行时依赖 · 单个 SQLite 文件 · 默认离线 · 中英双语词法召回。

![Demo: python -m keepcore_lite demo — Chinese, English and mixed questions each recall the right memory](docs/demo.gif)

> 🎭 **玩 SillyTavern？有免费酒馆扩展**：会改口、说得清出处、不串人，数据全在浏览器本地。v1.8.5 真酒馆 200 轮量级压测 20/20（v1.8.1 为 17/20），题目公开可复跑。→ [3 步安装](#sillytavern-extension--酒馆扩展)
> 🎭 **Play SillyTavern? Free extension available** — corrections retire, provenance kept, no cross-person leaks, all local. v1.8.5 scored 20/20 on a public 200-round pressure test in a real SillyTavern (v1.8.1: 17/20). → [3-step install](#sillytavern-extension--酒馆扩展)

## ▶ 30 秒跑通 / Run it in 30 seconds

No account, no API key, nothing to configure — Python 3.10+ is all you need:

```bash
git clone https://github.com/yyc77974-ctrl/keepcore-memory-lite
cd keepcore-memory-lite
python -m keepcore_lite demo
```

不用注册、不用 API key、不用配任何东西，有 Python 3.10+ 就行，克隆下来一条命令看 Demo。

**What the demo shows / Demo 里看什么：** it writes three fictional
memories into an in-memory store (nothing touches your disk), then asks
in Chinese, English, and mixed Chinese-English — each question recalls
the right memory. That's the whole idea in miniature: write memories
down, ask later, get the right one back instead of a confident guess.
Demo 用内存库写入三条虚构记忆（不落盘），再用中文、英文、中英混合各问一句，
每句都召回对的那条——这就是这个库的全部想法：把记忆写下来，之后问，
拿回对的那条，而不是一本正经地猜。

Want it as a library? One line, no clone needed / 想当库用，一行装好不用先克隆：

```bash
pip install git+https://github.com/yyc77974-ctrl/keepcore-memory-lite
```

then `from keepcore_lite import LiteMemoryStore` — copy-paste example right below. / 然后照下面代码抄即可。

## Quickstart / 快速开始

```python
from keepcore_lite import LiteMemoryStore

with LiteMemoryStore("memory.db") as store:
    store.add_memory("preference", "我喜欢早上喝茉莉花茶。")
    store.add_memory("fact", "Mina lives in Wuhan and works as a designer.")
    print(store.recall("我喜欢喝什么茶？")[0]["content"])
    print(store.recall("Where does Mina live?")[0]["content"])
    print(store.recall("quantum chromodynamics lattice"))
```

Expected output / 预期输出：

```text
我喜欢早上喝茉莉花茶。
Mina lives in Wuhan and works as a designer.
[]
```

When nothing clearly matches it tries to return `[]` rather than force a hit — a lexical gate, not an absolute guarantee. / 无明显匹配时尽量返回空列表而非硬凑命中；这是词法门控，不是绝对保证。

Install / 安装：`pip install git+https://github.com/yyc77974-ctrl/keepcore-memory-lite` (or clone and run from source, no install needed). API reference & Lite→Full upgrade guide: `docs/API.md`; more examples in `examples/`.
CLI: `python -m keepcore_lite demo` · `add` / `recall` / `list` / `stats` / `delete` / `export` / `import` / `timeline` / `state` / `emotion`
Requires Python 3.10+. No dependencies to install. / 需 Python 3.10+，无需安装任何依赖。

## SillyTavern extension / 酒馆扩展

Play SillyTavern and your character keeps forgetting — or worse,
confidently misremembering? There's a free **Keepcore Memory
extension for SillyTavern** ([`keepcore-sillytavern`](https://github.com/yyc77974-ctrl/keepcore-sillytavern), source mirror in [`sillytavern-extension/`](sillytavern-extension/)):
chat is stored automatically, isolated per chat for new installs (existing
installs keep the older per-character sharing until switched), and relevant
memories are injected before generation. Newer statements outrank
older ones ("moved to Shenzhen" beats the old "live in Beijing"),
another person's facts don't leak into first-person answers (your
friend living in Guangzhou won't become *you* living in Guangzhou),
and when nothing clearly matches, nothing is injected instead of
forcing a hit. Everything stays in your browser's IndexedDB — no
server, no API key.

**Install in 3 steps / 3 步安装：**

1. In SillyTavern, open **Extensions → Install extension** and paste `https://github.com/yyc77974-ctrl/keepcore-sillytavern` — free local mode is the default, no server or purchase needed. / 在酒馆里打开 **扩展 → 安装扩展**，粘贴 `https://github.com/yyc77974-ctrl/keepcore-sillytavern`，默认就是免费本地模式，不用服务器不用购买。
2. Restart / reload SillyTavern. / 重启或刷新 SillyTavern。
3. Open the extensions panel and check the **Keepcore Memory** drawer is enabled — then just chat. / 打开扩展面板，确认 **Keepcore Memory** 已启用，然后正常聊天即可。

Full details in [`sillytavern-extension/README.md`](sillytavern-extension/README.md).

Test results, written exactly as measured: in a real SillyTavern 1.20.2
install with the built-in Seraphina character, over 200 rounds of
fictional chat, **v1.8.1 scored 17/20** by injection-level grading
(reading the memory text actually injected before generation, no LLM
judge). **v1.8.5 re-ran the same public 20-question card in a real
SillyTavern and scored 20/20** (the offline injection replay of the
same card also scores 20/20).
The correction, cross-person and no-match-gate cases above are all
covered. A separate 3,000-round simulated run checked recall at scale
(recall latency grows with store size — about 0.3s per generation at
~6,000 stored messages, on top of normal generation time).

玩 SillyTavern 的朋友应该懂：聊久了角色记错、串话、把朋友的事安到你头上，血压直接上来。
仓库里附了免费的 **Keepcore Memory 酒馆扩展**（[`sillytavern-extension/`](sillytavern-extension/)）：
聊天自动存、新安装默认仅当前对话隔离、生成前把相关记忆注入；新话压旧话（搬到深圳就不再答北京），
朋友的住址不会串成你的住址，没明显匹配时就不注入、不硬凑。数据全在浏览器本地，不用服务器不用 API key。安装就上面 3 步：粘网址 → 刷新 → 扩展面板确认启用。

实测口径如实写：真 SillyTavern 1.20.2 + 自带角色 Seraphina，虚构剧情聊 200 轮，
v1.8.1 按注入判定（读生成前实际注入的记忆文本，不接大模型）答对 **17/20**。
**v1.8.5 在真酒馆重跑同一张公开的 20 题卡，答对 20/20**（离线注入复算亦 20/20）。改口、不串人、无关问题不硬凑都验证过。
另外跑过 3000 轮模拟看大规模召回（存到约 6000 条时每轮生成前多等约 0.3 秒，这个短板也写明）。

## What's included / 精简版包含

- Layered storage (`fact` / `episode` / `method` / `preference`) in one SQLite file
- Bilingual lexical recall with a small synonym table; tries to return empty rather than force a hit (not guaranteed)
- Basic list / stats / delete, JSON export & import, minimal CLI
- **Basic emotion tags** (8 categories, bilingual, negation-aware), auto-tagged on write, `recall_by_emotion()`
- **Timeline**: memories grouped by day, exportable as a Markdown diary
- **Basic state slots**: `current_state()` derives your current home city / employer from your own latest statements
- **Correction superseding**: changing your address/employer/name retires the old value (kept as history, out of recall); explicit `supersede()` for anything else
- **Basic provenance**: source / speaker / verbatim quote per memory
- **Simple trust grading** (0-3): `recall(min_trust=...)`; low-trust claims can't supersede or enter trusted recall
- 分层存储、中英双语词法召回、基础增删查、JSON 导入导出、极简命令行
- 改口压旧（搬家/换工作/改名自动退休旧值、保留历史）、原话溯源（来源/说话人/原话）、信任分级简版（0-3 级）
- 基础情绪标记（8 类、中英双语、否定处理）、按天分组的时间线与 Markdown 导出、基础状态槽位（当前住址/雇主只读派生）

Lite recall scans all memories in memory to score them, which suits
small local stores (hundreds to a few thousand entries); indexed
retrieval at larger scale is a full-edition feature. `import_json` validates every row first and imports atomically
(all rows or none). One store instance is thread-safe to share;
file-backed stores use WAL + busy timeout.
精简版召回为全量内存扫描打分，适合小规模本地试用（几百到几千条）；
大规模索引检索是完整版功能。`import_json` 全行校验、原子导入
（要么全进、要么全不进）；单实例线程安全，文件库用 WAL。

## Lite vs. Full / 精简版与完整版区别

Lite is the free taste. The full edition, **Keepcore Memory 1.7.7**
(1,280 tests) goes further than this edition's basic trust layer:

| Capability | Lite (free) | Full 1.7.7 |
|---|---|---|
| Layered storage + bilingual lexical recall | ✅ | ✅ |
| Trust grading (low-trust claims can't enter trusted recall) | basic 0–3 | ✅ T0–T4 |
| Verbatim originals + speaker/source provenance | basic | ✅ full |
| State tracking | basic: `current_state()` read-only home city / employer | ✅ six slots, auto-update with history & undo |
| Thorough deletion (purges indexes & provenance, not just the row) | basic delete | ✅ |
| Correction history (supersede, never silently overwrite) | basic: residence/employer/name auto + explicit `supersede()` | ✅ full |
| Optional hybrid vector recall (RRF, bring your own model) | — | ✅ |
| Evidence gate: no-answer suppression (tries to return empty instead of forcing a hit) | basic gate, not guaranteed | ✅ |
| Attribution filtering (other people's facts don't leak into your answer) | basic gate | ✅ full |
| Polarity / recency handling ("I don't eat X now" beats the old "I eat X") | basic recency + update markers | ✅ full |
| BM25 lexical scoring + indexed candidates (10k memories, ~0.2s-class median recall) | — | ✅ |
| Temporal recall (since/until windows, Chinese relative time) | — | ✅ |
| Emotion tags | basic 8-category tags + recall by emotion | ✅ valence/arousal/intensity + emotion-aware recall |
| Timeline | day-grouped list + Markdown export | ✅ visual timeline in live UI |
| SM-2 retention, skill evidence gate, graph linking | — | ✅ |
| Visual UI: memory timeline, relation graph, search provenance, trust/emotion/forgetting curves, 5s live refresh (local, read-only by default) | — | ✅ |
| MCP server (15 tools), full CLI (18 commands), backup/restore | minimal CLI | ✅ |

Full edition on public benchmarks (retrieval track, no LLM judge, default lexical): LongMemEval-S cleaned 500 questions recall_all@5 0.789 / @10 0.868, knowledge-update @5 0.931; MemoryAgentBench single-hop conflict resolution evidence-surfacing top5 0.99-1.00 (not the official reader score). With optional vector recall enabled (bge-m3, `min_similarity=0.60`), a self-built 500-memory stress test measured Hit@1 0.800 / Hit@3 0.960 — self-built set, not a public benchmark. / 完整版公开基准（检索轨、无 LLM 裁判、默认词法）：LongMemEval-S cleaned 500 题 recall_all@5 0.789 / @10 0.868、知识更新 @5 0.931；MemoryAgentBench 单跳冲突消解证据浮现 top5 0.99-1.00（非官方 reader 分数）。开启可选向量检索后（bge-m3，`min_similarity=0.60`），自建 500 条记忆压测 Hit@1 0.800 / Hit@3 0.960——自建口径，非公开基准。
<sub>完整版 Keepcore Memory 1.7.7：USD 4.99 一次性买断 / Full edition USD 4.99 one-time purchase — [购买链接 / buy here](https://pancake.waffo.ai/store/keepcore-memory-j28ngask/product/PROD_1fIROTsponW8K65jVVIYYd?type=onetime&currency=USD)</sub>

One humble note: state tracking covers six slots (home city, employer, school, job title, relationship, pet) and is off by default; optional vector recall was measured on small
embedding models (a floor, not a ceiling); macOS not yet verified on real
hardware. / 谦虚一句：状态追踪六槽位默认关；向量为小模型实测（下限）；
macOS 未实机验证。

## Development / 开发

```bash
python -m unittest discover -s tests -v
python examples/quickstart.py
python -m keepcore_lite demo
```

Contributions welcome — see `CONTRIBUTING.md`. Security reports: see
`SECURITY.md`. 欢迎贡献，见 `CONTRIBUTING.md`；安全问题见 `SECURITY.md`。

## License / 许可证

Lite edition: **MIT** (see `LICENSE`). The full edition is sold under a
separate commercial license; this MIT grant covers only the Lite code in
this repository and does not extend to the full edition.
精简版采用 MIT 许可证；完整版为独立商业授权，本仓库的 MIT 授权仅覆盖
精简版代码，不延伸至完整版。
