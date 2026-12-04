# BaseDraft

**The context and delivery-governance layer for people who work with AI.**

> Switch AI tools ten times — it still remembers you. Ten AI drafts — you dare to sign every one.

BaseDraft is a local-first workbench that runs on your own machine. It does **not** generate content. It does the two jobs every AI-heavy workflow is missing:

1. **Compile context.** Turn the background in your head — who you are, what the company does, the facts of a project, the decisions already taken, the words you insist on — into one portable brief that Claude, ChatGPT, Doubao, Cursor or any other model can absorb.
2. **Review deliverables.** Check what the AI hands back against your own rules, point to the exact line, explain why it is wrong and suggest a fix — before you sign it off.

No account. No cloud. No telemetry. No third-party dependencies.

![Dashboard](docs/screenshots/dashboard.png)

*The interface is in Chinese in this release; an English interface is on the roadmap. The layout, the modules and the rule engine are the same.*

## Why this exists

AI tools are everywhere now, and the bottleneck has moved: it is no longer "can the model write?" but "does it know enough about my work, and can I trust what it returns?"

Most people answer that with longer prompts and manual copy-paste. BaseDraft turns it into a system:

- context lives in a structured, versioned vault;
- every task gets a budgeted brief, compiled for the target model;
- every deliverable gets a rule-based review, with line numbers and fixes;
- every saved method becomes a reusable skill card;
- every handoff becomes a document that does not lose the "why".

## What is inside

| Module | What it does |
|---|---|
| **Dashboard** | What changed, what is stale, what to do next |
| **Context vault** | Eight kinds of entry, sensitivity levels, expiry, versions, Markdown import |
| **Context compiler** | 6 purposes × 5 targets × 7 budgets, project isolation, token budget, and an explanation of everything left out |
| **Deliverable review** | 36 built-in rules, blocker/major/minor/note, line-level evidence, fix suggestions, and a review prompt for the semantic checks it will not fake |
| **Skill library** | Turn a method into a skill card; export a standard `SKILL.md` for Claude Code, Codex or Cursor |
| **Work ledger** | Minutes saved, cash equivalent, rework rate, ROI by tool and by skill |
| **Handoff pack** | Eight-part Markdown, generated once and frozen as a snapshot |
| **Settings** | Rule toggles, custom rules, JSON backup and restore, MCP setup |

### Context compiler

![Compiler](docs/screenshots/compiler.png)

Pick a purpose, a target model, a token budget and a project. BaseDraft scores entries, filters by sensitivity and scope, packs them into the budget, and lists every excluded item with its reason. Choosing one client hard-excludes other clients' material — no more "the proposal mentions the wrong customer".

### Deliverable review

![Review](docs/screenshots/review.png)

The engine checks leftover placeholders, advertising-claim risk, private contact details, number conflicts against your fact base, unsourced claims, terminology drift, AI-sounding filler, structure, punctuation, duplication and empty phrases. Findings are merged by rule and line (`×N`), scored, and come with a fix. Semantic judgement is not faked: BaseDraft produces a **review prompt** you can paste into any model.

### Skills and handoff

![Handoff](docs/screenshots/handoff.png)

Skill cards export to the open `SKILL.md` format. Handoff packs freeze at the moment of generation, so history does not change when the vault does.

### MCP server

BaseDraft ships a standalone MCP server (stdio, JSON-RPC 2.0) with five tools:

| Tool | Purpose |
|---|---|
| `search_context` | Search the context vault |
| `get_context_pack` | Get a compiled brief for a purpose, target and budget |
| `list_skills` | List skill cards |
| `get_skill` | Read one skill card |
| `check_deliverable` | Run the review engine and return a sign-off report |

It reads the same SQLite file directly, so it works even when the web interface is not running.

## Quick start

Requirements: **Python 3.10+** on Windows, macOS or Linux. No `pip install`.

```bash
git clone https://github.com/mumengxun/basedraft.git
cd basedraft
python start.py
```

The browser opens `http://127.0.0.1:8770/`. Close the console window to stop, or run the stop script.

- Windows: double-click `getting-started/start-windows.bat`
- macOS: double-click `start.command`
- Linux or macOS terminal: `./start.sh`

The first launch creates `app/data/base.db` and seeds three fictional demo clients: 30 context entries, 8 skill cards, 36 rules, sample deliverables and ledger rows. Everything can be edited or deleted.

The [manual](getting-started/manual.md) covers each module in turn.

## MCP setup

Open **Settings → MCP**, copy the generated JSON into your client's MCP configuration, restart the client. The settings page writes the absolute path of the Python interpreter that is running BaseDraft, so you do not have to guess it.

```json
{
  "mcpServers": {
    "basedraft": {
      "command": "/absolute/path/to/python",
      "args": ["/absolute/path/to/basedraft/app/mcp_server.py"]
    }
  }
}
```

## How it works

- Backend: Python standard library only (`http.server` + `sqlite3`), SQLite in WAL mode.
- Frontend: native ES modules and CSS variables. No build step, no framework.
- Storage: one file, `app/data/base.db`. JSON backup and restore from the interface.
- Interoperability: Markdown, CSV, standard Agent Skills, MCP over stdio.
- Local security: binds `127.0.0.1` only, validates `Host` and `Origin`, blocks path traversal, caps request bodies at 12 MB, makes no outbound calls.

## Tests

```bash
cd app
python run_all.py
```

`run_all.py` runs the engine self-test, starts an isolated server on a temporary port, runs the API suite and the MCP protocol suite against `data/test.db`, then deletes the test database. It never writes to your real vault.

The suite covers compilation across 120 purpose/target/budget combinations, project isolation, all 36 rules, empty and oversized input, every REST endpoint, backup and restore, path traversal, Host and Origin checks, and the five MCP tools.

## Known limitations

- Single-user, single-machine. No accounts, sync or collaboration yet.
- The interface is Chinese-only in this release, including the demo data. An English interface is planned; until then the [manual](getting-started/manual.md) keeps a module-name mapping.
- Imports `.md` and `.txt`; Word, PDF and PowerPoint need converting to text first.
- Review is rule-based by design. It catches deterministic problems, not "is the argument correct".
- Scores are heuristic, comparable within a document type rather than across types.
- No authentication, because it listens on the loopback interface only. Do not expose it to a LAN or the public internet.

## Roadmap

- English interface, with the Chinese one kept as a locale
- Team vault with per-entry permissions, content staying local where possible
- `.docx`, `.pdf` and `.pptx` import that preserves heading structure
- A browser extension that captures a page into the vault
- Rule packs for regulated industries
- A diff view between two reviews of the same deliverable

## Contributing

Issues and pull requests are welcome; read [CONTRIBUTING.md](CONTRIBUTING.md) first. For security reports use [SECURITY.md](SECURITY.md), not a public issue.

## Licence

[MIT](LICENSE). The demo companies, people and numbers are fictional.

---

Built alongside [Skill Maker](https://github.com/mumengxun/skill-maker), which turns a repeated workflow into a tested Agent Skill.
