# BaseDraft · manual

> Switch AI tools ten times and it still remembers you; ten AI drafts and you dare to sign every one.

BaseDraft is a **context and delivery-governance workbench that lives on your own machine**. It does not write content and it does not take over your other software. It does two things:

1. **Turn the background in your head into context any AI can absorb.**
2. **Check what the AI hands back against your own standard, before you sign it off.**

---

## 1. Thirty-second start

Requirements: **Python 3.10 or newer** on Windows, macOS or Linux. No network, no dependencies, no account.

- **Windows**: double-click `getting-started\start-windows.bat`.
- **macOS**: double-click `start.command` in the project root.
- **Linux or a macOS terminal**: run `./start.sh` or `python3 start.py` from the project root.

The browser opens `http://127.0.0.1:8770/`. Close the black console window when you have finished and the server stops.

If a double-click does nothing, read the console: the usual cause is Python missing, or "Add Python to PATH" left unticked during installation.

To stop it deliberately: double-click `getting-started\stop-windows.bat` on Windows, or run `./stop.sh` on macOS and Linux.

Your data stays on this machine: `app\data\base.db`. The first launch creates the database and seeds the demo data.

---

## 2. Eight things on the screen

The icon strip down the left side, top to bottom:

| Icon | Module | In one line |
|---|---|---|
| Grid | Dashboard | What to do today |
| Layers | Context vault | Who I am, what the company is, what is true about this project |
| Quill | Context compiler | Build an opening brief for any AI, to a purpose and a budget |
| Checklist | Deliverable review | Run the AI's draft through 36 rules |
| Spark | Skill library | Turn a good method into a reusable skill card |
| Clock | Work ledger | How much time was saved, on the record |
| Arrows | Handoff pack | Change person or change AI, and pick up in half a day |
| Gear | Settings | Rules, backup, MCP |

Shortcut: `Ctrl/⌘ + K` opens the command palette, which jumps to a page or searches entries, skills and deliverables.

The interface is in Chinese in this release; the eight rows above are in the order of the left-hand strip, top to bottom.

---

## 3. Context vault: let the AI know who you are first

This is the foundation. Without it, every other module runs on nothing.

### 3.1 Eight kinds of entry

Choose the kind when you create an entry; the kind decides where it sits in a compiled brief.

| Kind | What goes in | Example |
|---|---|---|
| Identity | Who you are, how you write, what you will not do | "Who I am", "My house style", "Lines I will not cross" |
| Organisation | Team, division of work, public wording, pricing | "Who owns what", "Pricing and lead times" |
| Project | Goal, selling points, audience, tone for one client or project | "Qinghe Education · franchise campaign" |
| Fact | Numbers and conclusions that can be verified | "Qinghe · franchise policy" |
| Decision | What has been settled, and why | "Qinghe · no AI avatars for the pitch" |
| Style | Templates, tone, structural habits | "Long-form structure template" |
| Term | Words that must be written one way only | "Term: private domain" |
| Person | Key people, their preferences and how to talk to them | "Principal Wang · founder of Qinghe" |

### 3.2 The three fields that earn their keep

- **Sensitivity**: public, internal, confidential, secret. Unless "allow confidential material" is switched on for the compile, confidential entries are filtered out hard.
- **Tags**: comma-separated. Tags such as `client-a`, `franchise` or `figures` drive scoring and the tick-boxes in a handoff. Give every entry for one client the same client tag.
- **A check line at the end of the body**: for fact entries, add one line:

  ```
  Check: single-store franchise = 188,000 CNY; regional agency = 680,000 CNY; deposit = 50,000 CNY
  ```

  The review engine compares the numbers in a draft against this line, reports "number conflicts with the fact base" when one is wrong, and tells you the correct value.

### 3.3 Habits that pay

- One entry, one subject. Do not stuff "company profile + pricing + forbidden topics" into a single entry.
- Facts need a source and a shelf life. A stale figure is more dangerous than no figure.
- Decisions need their reasoning. Without it, an AI will quietly overturn the decision when you are not looking.
- The dashboard reminds you about entries not reviewed for 90 days.

---

## 4. Context compiler: compile once, paste anywhere

### 4.1 How to use it

1. Pick the purpose: proposal, copy, analysis, meeting, email, general.
2. Pick the target: general, Claude, ChatGPT, Doubao, WorkBuddy. The opening format differs; Claude gets a `CLAUDE.md`-style heading.
3. Set the token budget. The default of 3,000 suits a normal opening message.
4. Pick the project. Choose Qinghe and entries belonging to Shanye or Yuanchuan are excluded automatically, with "unrelated to the chosen project" recorded under "not included" — this is the step that stops the wrong client's material reaching the wrong draft.
5. Choose the scope: personal entries only, with the team, or with the whole organisation.
6. Decide whether confidential material may be included.
7. Press "pick by relevance", or tick the entries yourself.

The right-hand pane builds Markdown live. You can:

- **copy the whole text** into the first message of any AI session;
- **download the `.md`** and save it as `CLAUDE.md` in a project root;
- **edit it by hand** and copy again;
- **save it as a context pack** for one-click reuse.

### 4.2 How the picking works

Score = purpose match × kind weight + pinned + priority + confidence + freshness + times used.

Hard filters: an entry that is not active, exceeds the sensitivity limit, falls outside the scope, or has expired is never included.

Packing: keep 8 per cent of the budget in reserve, then fill from the highest score down; what does not fit is degraded to a summary; what still does not fit is dropped, with the reason written under "not included, and why".

### 4.3 What the compiled context looks like

A fixed skeleton, always in this order:

```
identity → organisation → project → fact → decision → style → term → person
```

It always ends with:

> First restate your understanding of the background above, then start writing. If two parts of the background conflict, ask me rather than choosing one.

That line is the anti-hallucination device: it forces the model to expose its misreading before it writes.

---

## 5. Deliverable review: 36 rules, each one explainable

### 5.1 How to use it

1. Paste the draft, or drop a `.md` or `.txt` file into the pane.
2. Give it a title (stored as a deliverable, so you can trace it later), a type, and which AI wrote it.
3. Press "start review", or `Ctrl/⌘ + Enter`.

### 5.2 What it checks

| Category | What it looks for | Typical rule |
|---|---|---|
| Leftover placeholders | Template not cleaned up | `[to be added]`, `XX`, underscore placeholders |
| Absolutes and promises | Advertising-law risk | best, first, only, guaranteed, zero risk, full refund |
| Privacy leaks | Phone numbers, ID numbers, bank cards, email addresses, full addresses | a complete phone number in the body |
| Numbers and facts | Conflict with the fact base, a percentage without a base, a large number without a unit | draft says 168,000 CNY, fact base says 188,000 CNY |
| Sources and citation | "according to …" with no year, body or link in the same paragraph | a claim with no source |
| Term consistency | Different from the glossary | predictive maintenance vs predictive servicing |
| AI flavour | Jargon density, stock openings, three-part parallelism, piled adjectives | four or more jargon phrases per thousand words |
| Structure and layout | Empty headings, overlong paragraphs, long text without subheadings, mixed bullet styles, overlong sentences | a single paragraph over 400 characters |
| Punctuation | Spacing between Chinese and Latin text, repeated exclamation marks, half-width punctuation | a half-width comma inside a Chinese sentence |
| Repetition | Adjacent paragraphs too similar | similarity ≥ 72 per cent |
| Empty phrases | Filler with no information, hedging | "great importance is attached to", "to a certain extent" |

### 5.3 How the verdict is reached

- Any **blocker** at all → verdict "returned"; it cannot be signed off.
- No blocker, and a score of 85 or more → verdict "deliverable"; it can be signed.
- Anything else → verdict "needs review".

Score = 100 − Σ (severity weight × count^0.85). Weights: blocker 18, major 7, minor 3, note 1. The same rule hitting the same line twice is merged into one finding marked `×N`.

### 5.4 Why it does not fix the text for you

Editing means judgement, and a wrong edit is worse than none. BaseDraft does three things only: **point at the sentence, explain the reason, propose a fix**. The last press is yours.

Semantic judgement — a leap in logic, a contradiction, a question the reader will ask that the text never answers — is not faked. BaseDraft generates a **review prompt** that bundles the known facts with the problems found locally; paste it into any AI and let it act as the second reader.

### 5.5 After sign-off

- The deliverable records its last score and verdict.
- A dialogue asks you to log the job: minutes saved, and whether it passed first time or came back for rework.
- A Markdown review report can be exported for a colleague or the archive.

---

## 6. Skill library: turn "how I always do it" into an asset

### 6.1 What a skill card holds

- **When to use it**: the trigger, written specifically enough to be remembered.
- **How to do it**: the method in steps, examples allowed.
- **Examples**: input → output, one to three of them.
- **Tools it suits**: Claude, ChatGPT, Doubao, WorkBuddy, Kimi.
- **ROI**: times used, average minutes saved.

### 6.2 Three exports

In a skill's detail view, open "more":

- **Export as Agent Skill**: a `SKILL.md` with YAML front matter, ready for the skills directory of Claude Code, Codex or Cursor.
- **Export as prompt**: plain text for any AI.
- **Export as JSON**: for a program, or for backup.

The point: a method you invest in here is not locked into this product. Change tools and the cards travel with you.

### 6.3 When a card is worth writing

If you are explaining the same requirement to an AI for the third time, it should be a card.

---

## 7. Work ledger: turn "that felt much faster" into a number

After each job done with an AI, log it: task, tool, minutes saved, result, note.

By the end of the month you have:

- hours saved this month and their cash equivalent (set the hourly rate in settings);
- which tool the time went into;
- which skill card earned the most;
- the rework rate — the lower it is, the more reliable your context and cards are.

The ledger exports to CSV.

---

## 8. Handoff pack: change person or change AI, and pick up in half a day

### 8.1 Why it exists

Halfway through a project, a colleague takes over, or you continue with a different AI. What gets lost is not the files; it is **why it was done this way**.

### 8.2 How to use it

1. Fill in the matter, who it goes to, and the current state in one sentence.
2. Choose the project: entries tagged with it are ticked automatically, then the general background — identity, organisation, terms — is added.
3. Tick the outputs being handed over.
4. Decisions already made, one per line, **with the reason**.
5. Open items, one per line.
6. Generate.

You get a Markdown document in a fixed eight-part structure:

```
current state → background and goal → key facts → decisions and reasons
→ output list → open items → off limits → first action
```

Download the `.md` or copy the text. Past packs stay in the system, ready to reopen.

---

## 9. Connect BaseDraft to your own AI (MCP)

BaseDraft ships an MCP server, so Claude Desktop, Claude Code or Cursor can read your context and skills directly, and call the review engine.

### 9.1 Setup

In Settings → MCP, copy the JSON and merge it into:

```
%APPDATA%\Claude\claude_desktop_config.json
```

It looks like this (`command` is the absolute path of your local Python; the settings page writes it out for you):

```json
{
  "mcpServers": {
    "basedraft": {
      "command": "C:\\Python313\\python.exe",
      "args": ["C:\\path\\to\\basedraft\\app\\mcp_server.py"]
    }
  }
}
```

Save, then **quit Claude completely** — the tray icon too — and reopen it.

### 9.2 Five tools

| Tool | Purpose | When it is called |
|---|---|---|
| `search_context` | Search the vault by keyword | you say "in our company's wording" |
| `get_context_pack` | Fetch a compiled brief | before a new task begins |
| `list_skills` | List skill cards | the task looks like a familiar method |
| `get_skill` | Read one card in full | you decide to use a method |
| `check_deliverable` | Send a draft through the review engine | after a long draft, before it reaches you |

### 9.3 One sentence to try

> Use basedraft to look up Qinghe's franchise policy, then write a short franchise pitch for social media.

It reads the facts before writing. Afterwards, ask it to run `check_deliverable` on its own output.

---

## 10. Data and backup

- Everything lives in one file: `app\data\base.db`.
- No network, no upload, no account.
- Settings → Data and backup → export a full backup (JSON). Once a week is sensible, on a network drive or an external disk.
- Restoring overwrites the current data, and asks for confirmation first.
- New machine: copy the whole `app` folder, or just `data\base.db`.

---

## 11. Questions people ask

**Q: Why is "saved this month" zero?**
A: Nothing is logged for this month yet. Log one job and it moves.

**Q: The review says a number conflicts with the fact base, but I am sure it is right.**
A: The `Check:` line in the fact base wins. If the fact base is stale, correct the fact entry before reviewing again.

**Q: Why do some problems only get a note instead of blocking me?**
A: Blockers are the things that would hurt you once published: illegal claims, leaked private data, wrong facts. Style problems are noted, not enforced.

**Q: Can several people share it?**
A: V1 is single-user, with data on your own machine. The team direction is a shared vault and a common rule set — without uploading the content itself.

**Q: Does it work on a Mac?**
A: The code is pure Python standard library. On a Mac, replace the launcher with `python3 server.py`; the interface adapts.

**Q: Port 8770 is taken.**
A: The server looks for the next free port, writes the real one to `data\port.txt`, and opens the right address in the browser.

**Q: How do I know it is still running?**
A: Look at the black console window; closing it stops the server. You can also run `stop-windows.bat`.

---

## 12. What it does not do

- It does not generate content. That is the AI's job; BaseDraft supplies the background and checks the result.
- It does not rewrite your text automatically. Editing is judgement, and the last press must be human.
- It does not bind you to a model. It interoperates through MCP and Markdown.
- It does not upload anything. No cloud, no account, no telemetry.

---

## 13. One piece of advice for a first run

Do not build thirty context entries at once. Do one thing today:

**Take the background you explain to an AI most often, and write it as one entry.**

Next time you write something, compile once and paste it in. You will notice the difference immediately: the AI stops producing a draft that would work for any company with the name swapped.

Then add the second entry and the third. BaseDraft's value comes from your willingness to put real material into it.
