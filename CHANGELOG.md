# Changelog / 更新日志

All notable changes to Keepcore Memory Lite are documented here.
本文件记录精简版的重要变更。Format follows Keep a Changelog;
versioning follows SemVer. 格式遵循 Keep a Changelog，版本遵循 SemVer。

## [1.3.2] - 2027-01-02

### Changed / 文档同步
- README now reports the current extension's public 20-question card
  instead of the old 19/20 test: v1.8.1 real SillyTavern 17/20, and
  v1.8.5 offline injection replay 20/20 (no filler, no LLM; not a new
  real SillyTavern run). The bundled `sillytavern-extension/` mirror is
  synced with extension 1.8.5: per-chat default for new installs,
  settings memory list, residual facts after a multi-fact correction,
  follow-up recall, tests and the pressure-test doc.
- README 改掉旧的 19/20 说法，统一成公开 20 题卡口径：v1.8.1 真酒馆
  17/20，v1.8.5 离线注入复算 20/20（不含闲聊、不接大模型，不是新的真
  酒馆实测）。`sillytavern-extension/` 镜像同步到扩展 1.8.5。

## [1.3.1] - 2027-01-02

### Fixed / 修复
- Correction superseding now recognises common time phrasing: a time
  adverb between "我" and the verb ("我上周搬到北京", "我最近入职腾讯")
  no longer becomes part of the subject, and a subjectless continuation
  after a first-person clause ("我搬家了，现在住在北京") counts as the
  speaker. Other people's statements ("我朋友…") still never supersede
  yours. `current_state()` uses the same slot logic, so it returns the
  new city for these sentences too. 46 tests.
- 改口压旧现在识别常见时间语序："我上周搬到北京""我最近入职腾讯"里的
  时间词不再被当成主语；第一人称分句之后的无主语续句（"我搬家了，
  现在住在北京"）按本人处理。他人的陈述（"我朋友…"）仍不会压掉你的
  事实。`current_state()` 复用同一套槽位逻辑，这些句子也能返回新城市。

## [1.3.0] - 2027-01-01

### Added / 新增
- Correction superseding (改口压旧): a newer single-valued statement
  (residence / employer / name, explicit subject only) retires the
  older one — kept for history, excluded from recall; moving back
  re-retires the current value. Pronoun subjects, other people's
  facts, hypothetical/hearsay statements, and multi-valued likes
  never auto-supersede. Explicit `supersede()` + `correction_history()`.
- Basic provenance (原话溯源): `source` / `speaker` / verbatim
  `quote` stored per memory, returned by recall/list, kept through
  export/import; `provenance(id)` lookup.
- Simple trust grading (信任分级简版): trust 0-3 (external /
  imported-inferred / assistant / user), `recall(min_trust=...)`,
  low-trust statements cannot supersede higher-trust ones, imported
  trust capped at 1 unless `preserve_trust=True`. 42 tests.

## [1.2.1] - 2026-12-30

### Fixed / 修复
- `tag_emotion()`: English keywords now match on word boundaries
  ("cry" in "cryptocurrency" / "love" in "glove" no longer
  false-tag) and negation lookback widened to 18 characters
  ("not very happy" / "never sad" / "no longer love" correctly
  suppressed), synced from the full edition. 31 tests.

## [1.2.0] - 2026-12-30

### Added / 新增
- Basic emotion tags: 8 categories (joy/sadness/anger/fear/calm/
  surprise/affection/gratitude), bilingual keyword lexicon with
  negation handling ("不开心" / "not happy" do not tag joy),
  auto-tagged on write, `recall_by_emotion()`, exported
  `tag_emotion()`, emotion counts in `stats()`. 基础情绪标记。
- Timeline: `timeline()` groups memories by day (optional
  since/until), `export_timeline_markdown()` writes a readable
  Markdown diary. 时间线与 Markdown 导出。
- Basic state slots: `current_state()` derives current
  `home_city` / `employer` from your own latest statements,
  ignoring other people's facts and intended/hypothetical
  changes. 基础状态槽位（只读派生）。
- CLI gains `timeline` / `state` / `emotion`. Pre-1.2.0
  databases migrate automatically (emotions column + backfill).
  30 tests. 回归测试增至 30 个。

## [1.1.4] - 2026-12-30

### Fixed / 修复
- Hearsay / hypothetical / near-miss moves （听说房东搬到深圳了 /
  我要是搬到深圳就好了 / 我差点搬到深圳） no longer outrank my own
  current address （我住在北京）.
- docs/API.md: CLI list completed (delete/export/import) and the
  Lite -> Full upgrade section updated to the one-step JSON import.

## [1.1.3] - 2026-12-30

### Fixed / 修复
- Basic attribution gate: another person's move （我朋友搬到广州） or a
  merely intended/negated move （我想以后搬到深圳 / 我不打算搬到深圳）
  no longer outranks my own current address （我住在北京）; asking
  about the friend or the intention still recalls them. 归属门控：
  他人搬家与意向/否定搬家不压过本人住址。
- "妈妈的生日" no longer answers "我的生日是什么时候" (returns `[]`
  when only mom's birthday is stored). 妈妈生日不答我的生日。
- Wording softened: empty-on-no-match is a lexical gate that *tries*
  to return empty, not an absolute guarantee. 文案改弱承诺。
- Full-edition test count synced to 1,124 in README. 完整版测试数
  同步 1,124。24 tests. 回归测试增至 24 个。

## [1.1.2] - 2026-12-30

### Fixed / 修复
- Recall evidence gate: function/question phrases （我的/多少/什么…)
  are never evidence, so no-answer questions return `[]` instead of
  an irrelevant hit; a single content character query （猫） now
  recalls, while one shared character in a longer question does not.
  召回证据门：功能词不算匹配、无答案返回空、单字可召回。
- Newer statements outrank older ones on the same topic (recency +
  update markers 搬到/现在/不再）; small synonym additions
  （忌口↔过敏、住↔搬到）. 新句优先排序与同义扩充。
- Export/import round-trip preserves `id`, `created_at`, and order;
  duplicate ids fail atomically. 导出导入保留 ID/时间/顺序。
- `PRAGMA secure_delete=ON` + WAL checkpoint on delete, so deleted
  text does not linger in the database file. 删除清零。
- CLI gains `delete` / `export` / `import`. CLI 补删除与导入导出。
- 21 tests. 回归测试增至 21 个。

## [1.1.1] - 2026-12-30

### Fixed / 修复
- Thread-safe shared instance (lock + `check_same_thread=False`),
  WAL + busy timeout for file stores, transactional writes, and
  atomic validated `import_json` (all rows or none).
  单实例线程安全、WAL、事务写入、原子校验导入。
- Parameter validation: importance range/finiteness, limit, query,
  layer and id types now raise clear `TypeError`/`ValueError`.
  参数校验补齐。
- Chinese recall test set and concurrency/validation regression
  tests (15 tests). 中文召回测试集与并发/校验回归测试。
- `docs/API.md` (install, API reference, Lite→Full upgrade guide)
  and `examples/api_example.py`. API 文档与升级说明。

## [1.1.0] - 2026-12-30

### Changed / 变更
- Documentation updated to the full edition 1.1.0 comparison
  (1,118 tests; evidence gate: no-answer suppression, attribution
  filtering, polarity/recency handling are full-edition features).
  文档更新至完整版 1.1.0 对照口径。
- Added open-source project files: CONTRIBUTING, CODE_OF_CONDUCT,
  SECURITY, CHANGELOG, .gitignore, issue/PR templates.
  补齐开源项目文件。

### Fixed / 修复
- Chinese stopword handling and single-character recall gate
  (regression tests added): stopword-only or single-character
  queries now return empty instead of irrelevant hits.
  中文停用词与单字命中门槛修复并加回归测试。

## [1.0.0] - 2026-12-30

### Added / 新增
- Initial Lite release: layered storage (`fact` / `episode` /
  `method` / `preference`) in one SQLite file, bilingual
  (English/Chinese) lexical recall, empty-on-no-match, basic
  list/stats/delete, JSON export & import, minimal CLI.
  首发：四层存储、单 SQLite、中英双语词法召回、无匹配返回空、
  基础增删查、JSON 导入导出、极简 CLI。
- MIT license covering the Lite code only; the full edition is a
  separate commercial work. MIT 仅覆盖精简版代码。
