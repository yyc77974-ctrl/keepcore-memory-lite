# Security Policy / 安全政策

## Reporting a vulnerability / 报告漏洞

Please report security issues privately by email to
**yyc77974@gmail.com** instead of opening a public issue.
Include a description, affected version, and a minimal reproduction
using fictional data. We aim to acknowledge reports within a few days.

安全问题请私下发邮件至 **yyc77974@gmail.com**，不要开公开 issue。
请附描述、受影响版本和虚构数据的最小复现。我们会尽量在数日内确认。

## Supported versions / 支持版本

| Version | Supported |
|---|---|
| 1.1.x (Lite) | ✅ |
| < 1.1 | ❌ |

## Notes / 说明

Lite stores data in a local SQLite file and makes no network calls by
default. Treat the database file as sensitive: anyone with file access
can read the memories in it.
精简版数据存于本地 SQLite 文件，默认不联网。请把数据库文件视为
敏感文件：能访问该文件的人即可读其中记忆。
