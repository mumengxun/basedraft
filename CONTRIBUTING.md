# Contributing to BaseDraft

Thanks for taking the time to contribute. BaseDraft is a local-first tool, and the bar for changes is simple: **do not add a dependency, do not add a network call, and do not break the one-file data model.**

## Ways to help

- Report a reproducible bug.
- Propose a review rule with a real example (before/after text).
- Improve documentation, translations or screenshots.
- Add a test for an edge case you hit.
- Share a skill card that others can reuse.

## Development setup

Requirements: Python 3.10+. There is nothing to install.

```bash
git clone https://github.com/helloOmer/basedraft.git
cd basedraft
python start.py --no-browser
```

The app runs at `http://127.0.0.1:8770/`. Data is created at `02-产品/data/base.db` on first run.

## Tests

```bash
cd 02-产品
python run_all.py
```

This runs the engine self-test, a real HTTP server on an isolated port, the API suite and the MCP protocol suite, against a temporary database. It must stay green. If you add a rule, add at least one positive and one negative case.

## Code style

- Python: standard library only; keep functions small; no silent `except`.
- JavaScript: native ES modules, no build step, no framework; escape all user content with `esc()` before inserting HTML.
- CSS: use the existing variables in `app/assets/style.css`; keep the "paper and seal" visual language.
- Do not commit `data/*.db`, `port.txt`, `server.pid`, logs or `__pycache__`.
- Do not add analytics, telemetry or outbound requests.

## Adding a review rule

1. Add the rule to `02-产品/engine/rules_builtin.py` with a stable `id`, category, severity, message and suggestion.
2. Prefer deterministic checks: regex, keyword lists, structural checks.
3. Add a test case in `02-产品/apitest.py` or `selftest.py`.
4. Run `python run_all.py` and check for false positives on the clean sample.

Rules that need semantic judgement do not belong in the engine. They belong in the generated review prompt.

## Pull requests

- One topic per PR.
- Describe the user problem, not only the code change.
- Include before/after text for rule changes.
- Update `CHANGELOG.md` for user-visible changes.
- By submitting, you agree your contribution is licensed under MIT.

## Language

Issues and PRs can be written in Chinese or English. Documentation changes are welcome in either language.
