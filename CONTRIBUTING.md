# Contributing / 贡献指南

Thanks for your interest in Keepcore Memory Lite!
感谢你对 Keepcore Memory Lite 的兴趣！

## Scope / 范围

This repository contains only the **Lite edition** (MIT). The full edition
of Keepcore Memory is a separate commercial work and is not part of this
repository; please don't submit full-edition code or request its features
as Lite bugs. 本仓库仅包含精简版（MIT）；完整版为独立商业作品，
不在本仓库范围内。

## Development / 开发

- Python 3.10+, zero runtime dependencies — please keep it that way.
- Run tests: `python -m unittest discover -s tests -v`
- Run the demo: `python examples/quickstart.py`
- 保持零运行时依赖；提交前请跑通全部测试。

## Pull requests / 提交 PR

1. Fork, branch, make a focused change with tests.
2. Keep public API (`LiteMemoryStore`) backward compatible, or explain why not.
3. Use fictional data in tests and examples — never real personal data.
4. By submitting a contribution, you agree it is licensed under the MIT
   License of this repository.
   提交贡献即表示你同意该贡献按本仓库的 MIT 许可证授权。

## Issues / 提问题

Include Python version, OS, a minimal reproduction with fictional data,
and expected vs. actual behavior. 请附 Python 版本、操作系统、
虚构数据的最小复现、预期与实际结果。
