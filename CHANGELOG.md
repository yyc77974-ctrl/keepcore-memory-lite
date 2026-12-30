# Changelog / 更新日志

All notable changes to Keepcore Memory Lite are documented here.
本文件记录精简版的重要变更。Format follows Keep a Changelog;
versioning follows SemVer. 格式遵循 Keep a Changelog，版本遵循 SemVer。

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
