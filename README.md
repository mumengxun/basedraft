# BaseDraft

**The context and delivery governance layer for people who work with AI.**

> Switch AI tools ten times — it still remembers you. Ten AI drafts — you dare to sign every one.

BaseDraft is a local-first desktop workbench. It does **not** generate content. It does two jobs that every AI-heavy workflow is missing:

1. **Compile context.** Turn the background in your head — who you are, what the company does, project facts, decisions, terminology — into one portable brief that Claude, ChatGPT, Doubao, Cursor or any other model can consume.
2. **Review deliverables.** Check what the AI hands back against your own rules, point to the exact line, explain why it is wrong, and suggest a fix — before you sign off.

No account. No cloud. No telemetry. No third-party dependencies.

![Dashboard](docs/screenshots/dashboard.png)

## Why this exists

AI tools are everywhere. The bottleneck moved: it is no longer "can the model write?" but "does it know enough about my work, and can I trust what it returns?"

Most people solve this with longer prompts and manual copy-paste. BaseDraft turns that into a system:

- context lives in a structured, versioned vault;
- every task gets a budgeted brief, compiled for the target model;
- every deliverable gets a rule-based review with line numbers and fixes;
- every saved method becomes a reusable skill card;
- every handoff becomes a document that does not lose the "why".

## What is inside

| Module | What it does |
|---|---|
| **Dashboard** | What changed, what is stale, what to do next |
| **Context vault** | 8 kinds of entries, sensitivity levels, expiry, versions, Markdown import |
| **Context compiler** | 6 purposes × 5 targets × 7 budgets, project isolation, token budget, explains what was left out and why |
| **Deliverable review** | 36 built-in rules, blocker/major/minor/info, line-level evidence, fix suggestions, review prompt for semantic checks |
| **Skill library** | Turn a method into a skill card; export a standard `SKILL.md` for Claude Code / Codex / Cursor |
| **Work ledger** | Minutes saved, money equivalent, rework rate, ROI by tool and by skill |
| **Handoff pack** | Eight-section Markdown, generated once and frozen as a snapshot |
| **Settings** | Rule toggles, custom rules, JSON backup/restore, MCP setup |

### Context compiler

![Compiler](docs/screenshots/compiler.png)

Pick a purpose, a target model, a token budget and a project. BaseDraft scores entries, filters by sensitivity and scope, packs them into the budget, and lists every excluded item with a reason. Choosing one client hard-excludes other clients' material — no more "the proposal mentions the wrong customer".

### Deliverable review

![Review](docs/screenshots/review.png)

The review engine checks placeholder leftovers, advertising-law risks, private contact details, number conflicts against your fact base, unsourced claims, terminology drift, AI-sounding filler, structure, punctuation, duplication and empty phrases. Findings are merged by rule + line (`×N`), scored, and come with a fix. Semantic judgement is not faked: BaseDraft generates a **review prompt** you can paste into any model.

### Skills and handoff

![Handoff](docs/screenshots/handoff.png)

Skill cards export to the open `SKILL.md` format. Handoff packs freeze at generation time, so history does not change when the vault changes.

### MCP server

BaseDraft ships a standalone MCP server (stdio JSON-RPC 2.0) with five tools:

| Tool | Purpose |
|---|---|
| `search_context` | Search the context vault |
| `get_context_pack` | Get a compiled brief for a purpose/target/budget |
| `list_skills` | List skill cards |
| `get_skill` | Read one skill card |
| `check_deliverable` | Run the review engine and return a sign-off report |

It reads the same SQLite file directly, so it works even when the web UI is not running.

## Quick start

Requirements: **Python 3.10+** on Windows, macOS or Linux. No `pip install` needed.

```bash
git clone https://github.com/helloOmer/basedraft.git
cd basedraft
python start.py
```

The browser opens `http://127.0.0.1:8770/`. Close the terminal window to stop, or run the stop script.

- Windows: double-click `00-开始使用/启动底稿.bat`
- macOS: double-click `start.command`
- Linux/macOS terminal: `./start.sh`

The first launch creates `02-产品/data/base.db` and seeds three fictional demo clients (30 context entries, 8 skill cards, 36 rules, sample deliverables and ledger rows). Everything can be edited or deleted.

## MCP setup

Open **Settings → MCP**, copy the generated JSON into your client's MCP config, restart the client. The settings page writes the absolute path of the Python interpreter that is running BaseDraft, so you do not need to guess.

```json
{
  "mcpServers": {
    "basedraft": {
      "command": "/absolute/path/to/python",
      "args": ["/absolute/path/to/basedraft/02-产品/mcp_server.py"]
    }
  }
}
```

## How it works

- Backend: Python standard library only (`http.server` + `sqlite3`), SQLite in WAL mode.
- Frontend: native ES modules and CSS variables. No build step, no framework.
- Storage: one file, `02-产品/data/base.db`. JSON backup/restore from the UI.
- Interop: Markdown, CSV, standard Agent Skills, MCP over stdio.
- Local security: binds `127.0.0.1` only, validates `Host` and `Origin`, blocks path traversal, caps request bodies at 12 MB, no outbound network calls.

## Tests

```bash
cd 02-产品
python run_all.py
```

`run_all.py` runs the engine self-test, starts an isolated server on a temporary port, runs the API suite and the MCP protocol suite against `data/test.db`, then deletes the test database. It never writes to your real vault.

The suite covers compilation across 120 purpose/target/budget combinations, project isolation, 36 rules, empty/oversized/English inputs, every REST endpoint, backup/restore, path traversal, Host/Origin checks and the five MCP tools.

## Known limitations

- Single-user, single-machine. No accounts, sync or collaboration yet.
- Imports `.md` and `.txt`; Word/PDF/PPT need to be converted to text first.
- Review is rule-based by design. It catches deterministic problems, not "is the argument correct".
- Scores are heuristic and comparable within a document type, not across types.
- No authentication because it listens on loopback only. Do not expose it to a LAN or the public internet.

## Roadmap

- Team vault with per-entry permissions (content stays local where possible)
- `.docx` / `.pdf` / `.pptx` import with heading structure
- Browser extension to capture a page into the vault
- Rule packs for regulated industries
- Diff view between two reviews of the same deliverable

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first. For security reports, use [SECURITY.md](SECURITY.md), not a public issue.

## License

[MIT](LICENSE). The demo data, company names and people in the screenshots are fictional.

---

**中文文档：** [README.zh-CN.md](README.zh-CN.md)
