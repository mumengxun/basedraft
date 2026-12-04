# Changelog

All notable changes to BaseDraft are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- The repository now documents itself in English. A root README, a rewritten usage manual and the issue templates are in English throughout.
- Directory layout renamed: `02-产品` is now `app`, `00-开始使用` is now `getting-started`, and the Windows launchers are `start-windows.bat` and `stop-windows.bat`.
- The console banner and the command-line help are in English.

### Removed

- `README.zh-CN.md`; the project keeps one documentation language.
- The internal Chinese planning papers (market research, product brief, technical plan, delivery report) are no longer published in the repository.

## [0.1.0] - 2026-12-03

First public release.

### Added

- Local-first context vault with 8 entry kinds, sensitivity levels, expiry, versions and Markdown import.
- Context compiler: 6 purposes, 5 target formats, 7 token budgets, project isolation and per-item exclusion reasons.
- Deliverable review engine with 36 built-in rules, four severity levels, line-level evidence, fix suggestions, merged findings (`×N`) and a generated semantic-review prompt.
- Skill library with export to standard `SKILL.md`, plain prompt and JSON.
- Work ledger with minutes saved, money equivalent, rework rate and ROI by tool/skill.
- Handoff packs with eight sections, frozen at generation time.
- MCP server (stdio JSON-RPC 2.0) with five tools: `search_context`, `get_context_pack`, `list_skills`, `get_skill`, `check_deliverable`.
- Cross-platform launchers: `start.py`, `start.sh`, `start.command`, Windows batch files.
- JSON backup/restore, custom rules, rule toggles and configurable hourly rate.
- Host/Origin allowlist, path traversal protection, 12 MB request limit and security headers.

### Security

- The HTTP service binds to `127.0.0.1` only and rejects non-loopback `Host`/`Origin` values.
- No telemetry, analytics or outbound network calls.
