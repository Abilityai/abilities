---
name: agent-fleet-analysis
description: Audit a stack of automations and agents in ANY form — n8n workflow exports, a described list of Zapier or Make automations, LangChain/CrewAI/AutoGen apps, custom AI code, plain scripts, and Claude Code agents — and decide for each one whether to keep it where it is, wrap it with an agent and an approval, or rebuild it as an agent, with the reason, the evidence and a confidence. Says plainly when an automation should be left alone. Existing Claude Code agents get a build-quality score and a fix list. Produces a PDF an operations lead can read on one page, plus a markdown and JSON work order that /agent-dev:agent-fleet-migrate executes.
allowed-tools: Read, Bash, Write, Glob, Grep, mcp__trinity__share_file
user-invocable: true
argument-hint: "[path ...] [--inventory zaps.csv]"
metadata:
  version: "3.1"
  created: 2026-07-30
  updated: 2026-12-01
  author: Ability.ai
  changelog:
    - "3.1: Fixes from the first migrate dry run — a top-level `memory/` folder counts as memory (the create-agent scaffold writes it there), an agent with no skill of its own cannot score above 59, the scanner skips `_sources/`, `pending-skills/` and `_rescore/` so a migrated workspace can be re-scored cleanly, and the version banner says to read the file's frontmatter"
    - "3.0: Keep / wrap / rebuild — every automation that is not already a Claude Code agent gets a verdict with a reason, evidence and a confidence instead of a Migration Readiness score, and keep means leave it alone; new scripts/scan_automations.py reads every n8n workflow the same way each time (no 50-file cap, one-file multi-workflow exports split, duplicate copies skipped) and takes a described inventory (CSV/JSON/YAML) for Zapier, Make and anything else without an export; plain scripts are a paradigm; the report is rebuilt for an operations lead (one-page summary with the three counts, decision table, engineering detail in an appendix), the two scores are never averaged, no time-to-finish claims, and the PDF no longer drops text containing angle brackets, cuts sentences or prints empty boxes"
    - "2.5: .claude/settings.json leaves the required-ignore audit list — Trinity no longer ignores it (ent#708: it is project settings and may be committed); a committed copy is flagged only when it carries /opt/trinity/ hook paths or credential keys."
    - "2.4: Knowledge-brain upgrade path now points at /create-agent:custom + /agent-dev:add-memory — the kb-agent wizard was retired from the marketplace (create-agent 2.0.0, 2026-09-14)"
    - "2.3.3: New gap `freeform delegation` — prose schedule messages or prose inter-agent briefs instead of one-line playbook calls (fleet convention protocols/playbook-call.md); mapped to agent-dev:adjust-playbook in the marketplace table"
    - "2.3.2: The .gitignore audit list matches Trinity's current birth-state set — adds .env.*, credentials.json, *.pem, *.key, .claude/plugins/ and .claude/settings.json (container-only config that bricks outside clones, trinity#2036), and notes the platform enforces this on every Push"
    - "2.3.1: Upgrade-path table now names `agent-dev:add-project-management` — the skill moved into the agent-dev plugin, and this was the one row emitting an un-namespaced command into generated work orders"
    - "2.3: Marketplace integration — published into the agent-dev plugin (abilities marketplace); frontmatter normalized to marketplace conventions (comma-separated allowed-tools)"
    - "2.2: Universal agent discovery — classify n8n / framework (LangChain, CrewAI, AutoGen) / freeform-coded agents as first-class inventory entries (paradigm field), scan depth 2 -> 3; Migration Readiness score (0-100) for non-Claude-Code agents; marketplace upgrade paths — every recommendation maps to an installable abilities-marketplace skill (add-orchestrator, add-memory, kb-agent, add-canon, create-agent:custom, trinity:onboard); new 'Making your agents useful' report section; JSON schema + report script additions (paradigm column, upgrade_paths)"
    - "2.1: Markdown report twin (agent-executable work order) alongside the PDF; roadmap reframed to agent-speed (hours, not weeks); multiple scan paths per invocation; empty CLAUDE.md scores 0 for identity; local-run output path fallback; schema field name fix (maturity_score)"
    - "2.0: Reframe — fleet quality + architecture first, Trinity as natural landing in phase 4 only; score renamed Fleet Maturity Score; roadmap phases 1-3 platform-agnostic"
    - "1.0: Initial version — agent scan, Trinity compatibility scoring, fleet architecture recommendation, ASCII topology, 4-phase migration roadmap, ReportLab PDF"
---

# Agent Fleet Analysis

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` in this file's frontmatter (read the file if it is not in view) — e.g. `agent-fleet-analysis vX.Y — recent: <summary>`. Then proceed.

Audit a stack of automations and agents and answer one question per item: **keep it, wrap it, or rebuild it?**

- **Keep** — a fixed job done well by a workflow tool. Leave it where it is. An agent platform adds nothing, and the report says so.
- **Wrap** — the workflow stays exactly as it is; an agent starts it, a person approves the risky step, every run is on record.
- **Rebuild** — it is doing judgment work (reading free text, deciding, remembering) in a tool built for fixed steps. It should be an agent.

Not everything belongs in an agent. A skill that recommends rebuilding everything is wrong and will be seen to be wrong; the keep verdict is a real outcome, not a consolation prize.

What it reads: n8n workflow exports, a described list of Zapier / Make automations, LangChain / CrewAI / AutoGen apps, custom AI code, plain scripts that run on their own, and Claude Code agents. Claude Code agents are already agents, so they get a **build-quality score** and a fix list instead of a verdict. The two measures are different things and are never averaged.

It writes three files:

1. **PDF** — for the person who owns the automations. Page one is the decision: the three counts, what to do first, the risks. The decision table follows. Everything an engineer needs is in an appendix.
2. **Markdown** — the same content as a work order with checkboxes.
3. **JSON** — the structured work order `/agent-dev:agent-fleet-migrate` executes.

**How to write the report (binding):**

- The reader is an operations lead, not an engineer. Plain words: "coordinator", "shared knowledge agent", "approval step" — never "hub", "canon layer", "Cornelius pattern" outside the appendix fields (`fleet_topology`, `upgrade_paths`).
- No promise of how long anything takes ("a couple of hours", "same session", "this week"). State effort per item as one of: `None`, `Small` (up to a day), `Medium` (a few days, run beside the old one before switching), `Large` (a week or more).
- Every verdict cites what was seen. What the files cannot show — what a failure costs, real volume, how often people change it — goes in `questions` for the owner, never guessed.
- Recommend a platform (Trinity) only for wrap and rebuild items, and for existing agents that should run unattended. For keep items the answer to "what does a platform add?" is "nothing".

## Usage

```
/agent-fleet-analysis [path ...] [--inventory file.csv]
```

- `path` (optional, one or more): directories to scan. Defaults to `.`. Several paths are scanned in one run and merged into one report.
- `--inventory file` (optional, repeatable): a described list of automations for tools with no bulk export — Zapier, Make, anything a person can list. CSV, JSON or YAML. See Step 2, Pass 3.

The skill runs through all steps without stopping and prints the report locations at the end.

---

## Step 1: Resolve the Scan Paths

Parse `$ARGS` into a list of paths and any `--inventory <file>` pairs (whitespace/newline separated; ignore any leading free-text note the user included). If no paths and no inventory are given, use the current directory. If the user describes their Zapier or Make automations in the conversation instead of giving a file, write that description to an inventory CSV yourself (columns in Step 2, Pass 3) and use it.

For each path: if it doesn't exist, report it and continue with the remaining paths. If NO valid paths remain, print an error and stop.

## Step 2: Discover What Is There (any form)

Three passes. Every discovered item becomes a first-class entry with a `paradigm` field — nothing is demoted to a footnote.

### Pass 1 — Claude Code agents (`paradigm: claude-code`)

An agent directory is any directory containing at least one of `CLAUDE.md`, `template.yaml`, or a `.claude/` subdirectory, up to 3 levels deep:

```bash
# Find candidate directories (run per scan path)
find "$SCAN_PATH" -maxdepth 3 \( -name "CLAUDE.md" -o -name "template.yaml" \) \
  -not -path "*/node_modules/*" -not -path "*/.venv/*" -not -path "*/venv/*" \
  | xargs -I{} dirname {} | sort -u
find "$SCAN_PATH" -maxdepth 3 -type d -name ".claude" \
  -not -path "*/node_modules/*" | xargs -I{} dirname {} | sort -u
```

Deduplicate (same directory found via multiple markers). Nested agent directories are allowed — record both and note the nesting.

### Pass 2 — n8n workflows (`paradigm: n8n`) — read by script, not by eye

Run the scanner once over all scan paths. It reads **every** JSON file (no file cap), recognises a workflow by its `nodes` + `connections`, splits one-file exports that hold many workflows, skips duplicate copies, and writes the signals and a suggested verdict for each:

```bash
SCRIPT_DIR="<skill base directory>/scripts"
python3 "$SCRIPT_DIR/scan_automations.py" <scan path> [<scan path> ...] \
  [--inventory <file> ...] --out /tmp/fleet_scan.json
```

It prints one line per automation (`verdict  confidence  name`) and a totals line. The JSON carries, per automation: `name`, `dir` (the file), `purpose` (a draft), `autonomy_level` (how it starts), `verdict`, `verdict_reason`, `confidence`, `effort`, `evidence[]`, `risks[]`, `questions[]`, `trinity_value`, and `signals{}` (the raw readings, including `prompt_excerpt` and `notes_excerpt`).

Do not re-derive these by reading workflow files one by one. Open a workflow file only to settle a verdict you doubt (Step 3g).

### Pass 3 — described automations (`paradigm: zapier | make | …`, `basis: description`)

Zapier and Make have no bulk export on most plans. The same scanner takes a list a person wrote:

| Column | Meaning | Example |
|--------|---------|---------|
| `name` | what people call it | New lead to CRM |
| `tool` | where it runs (default `zapier`) | zapier |
| `trigger` | what starts it | New Typeform entry |
| `apps` | the apps it touches, comma-separated | Typeform, HubSpot, Slack |
| `steps` | number of steps | 4 |
| `volume` | runs, any unit | 40/day · 2000 per month · every 5 min |
| `owner` | who looks after it | Marketing ops |
| `uses_ai` | yes / no | no |
| `approval` | does a person approve before it acts? yes / no | no |
| `failure_cost` | low / high — what a wrong run costs | high |
| `notes` | what it does, in a sentence | Creates a contact for every form fill |

Only `name` is required; the more columns, the better the verdict. Zapier's Task History CSV export is a good source for `volume`. Every verdict from a described list is marked **"from description, not from code"** in the report and its confidence is never `high`.

### Pass 4 — code (`framework` · `freeform-coded` · `script`)

For directories not already claimed, classify by evidence (first match wins):

| Paradigm | Evidence |
|----------|----------|
| `framework` | Source files importing `langchain`, `crewai`, `autogen`, the OpenAI Assistants API or a similar agent framework |
| `freeform-coded` | LLM API usage (anthropic / openai / gemini SDK or direct REST calls) PLUS prompt assets (a `prompts/` dir, `*_prompt*` files, `system_prompt*`) or an evident agentic loop |
| `script` | No LLM anywhere, but evidence it runs **on its own** to automate something: a crontab line, a systemd timer, a scheduled GitHub Actions workflow, a scheduler library (`schedule`, `APScheduler`, `node-cron`), or a deploy file that runs it as a job |
| `non-agent` | None of the above — list the path once under "Scanned, neither automations nor agents" and move on |

```bash
grep -rlE "from langchain|import crewai|import autogen|from anthropic|import anthropic|from openai|import openai" \
  "$SCAN_PATH" --include="*.py" --include="*.js" --include="*.ts" \
  --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=venv 2>/dev/null | head -20
grep -rlE "crontab|schedule\.every|APScheduler|node-cron|cron:" "$SCAN_PATH" \
  --include="*.py" --include="*.js" --include="*.ts" --include="*.sh" --include="*.yml" --include="*.yaml" \
  --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=venv 2>/dev/null | head -20
```

A library, an app's back end or a one-off utility is not an automation — never guess one into existence.

If nothing is found in any pass, print:
```
Nothing found in <paths>. Try a directory containing n8n workflow exports,
Claude Code agents (CLAUDE.md), agent code, or pass --inventory with a list
of your Zapier / Make automations.
```
and stop.

**Build the list** — for each item record `dir`, `name`, `paradigm` (`claude-code` | `n8n` | `zapier` | `make` | `framework` | `freeform-coded` | `script`). n8n and inventory entries come from the scan file as they are.

## Step 3: Score the Agents, Decide the Automations

For each **`claude-code`** agent directory, run 3a–3f: it is already an agent, so the question is how well it is built. Everything else skips to **3g** and gets a keep / wrap / rebuild verdict instead of a score. An entry has `maturity_score` or `verdict`, never both.

### 3a: Read Core Files

```bash
AGENT_DIR="<agent_dir>"
test -f "$AGENT_DIR/CLAUDE.md"         && HAS_CLAUDE_MD=1    || HAS_CLAUDE_MD=0
test -f "$AGENT_DIR/template.yaml"     && HAS_TEMPLATE=1     || HAS_TEMPLATE=0
test -f "$AGENT_DIR/.mcp.json.template" && HAS_MCP_TEMPLATE=1 || HAS_MCP_TEMPLATE=0
test -f "$AGENT_DIR/.env.example"      && HAS_ENV_EXAMPLE=1  || HAS_ENV_EXAMPLE=0
test -f "$AGENT_DIR/.gitignore"        && HAS_GITIGNORE=1    || HAS_GITIGNORE=0
test -d "$AGENT_DIR/.claude"           && HAS_CLAUDE_DIR=1   || HAS_CLAUDE_DIR=0
test -d "$AGENT_DIR/.claude/skills"    && HAS_SKILLS=1       || HAS_SKILLS=0
{ test -d "$AGENT_DIR/.claude/memory" || test -d "$AGENT_DIR/memory"; } && HAS_MEMORY=1 || HAS_MEMORY=0
test -f "$AGENT_DIR/fleet.yaml"        && HAS_FLEET=1        || HAS_FLEET=0
```

Read CLAUDE.md to extract: purpose (first non-empty paragraph), any explicit autonomy/role signals.

If template.yaml exists, read it for: `name`, `display_name`, `description`, `resources`, `credentials`, `schedules`.

If .gitignore exists, check it excludes: `.env`, `.env.*`, `.mcp.json`, `credentials.json`, `*.pem`, `*.key`, `content/`, `.claude/projects/`, and `.claude/plugins/`. Do **not** require `.claude/settings.json` — it is the agent's project settings and may be committed (Trinity ent#708); flag a committed copy only when it registers `/opt/trinity/` hook paths or carries a credential key (`env`, `apiKeyHelper`, `awsAuthRefresh`, `awsCredentialExport`, `gcpAuthRefresh`, `otelHeadersHelper`). For a Trinity-deployed agent this list is enforced platform-side on every Push, so a gap is repaired rather than silently persisted — but it churns until the repo matches.

### 3b: Credential Security Scan

```bash
# Check for hardcoded credentials (never expose results in the report — just flag pass/fail)
grep -r --include="*.yaml" --include="*.yml" --include="*.json" --include="*.md" \
  --include="*.py" --include="*.sh" --include="*.js" --include="*.ts" --include="*.env" \
  -lE "(api_key|API_KEY|secret|password|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}" \
  "$AGENT_DIR" 2>/dev/null \
  | grep -vE "\.gitignore|\.env\.example|template\.yaml|node_modules|\.venv|__pycache__" \
  | wc -l
```

For each flagged file, classify the match as placeholder vs. real-looking WITHOUT printing values: if the matched value contains `your|example|placeholder|xxx|dummy|changeme|<|>` (case-insensitive) it's a placeholder — not an exposure. Only real-looking values count.

If any real-looking match remains: credential exposure risk = true (flag in report with file names only, do NOT print the values). Also check whether real `.env` files exist on disk and whether they are git-tracked (`git ls-files` inside the agent dir) — a tracked `.env` is an exposure even if the content scan found nothing.

### 3c: Build-Quality Score (0–100, field `maturity_score`)

Score each agent on **agent quality** — not platform-specific files. These dimensions apply to any well-designed autonomous agent regardless of where it runs:

| Criterion | Points | Why it matters |
|-----------|--------|----------------|
| `CLAUDE.md` exists with clear identity and purpose — an empty or near-empty file (< 100 bytes of content) scores 0 | 20 | Without clear instructions, the agent's behavior is unpredictable |
| `.env.example` exists documenting required env vars | 15 | Portability — anyone can understand what credentials the agent needs |
| `.gitignore` exists excluding secrets (.env, .mcp.json) | 15 | Security — credentials stay out of version control |
| `.claude/skills/` directory present with ≥ 1 skill | 15 | Structured capability — the agent knows how to do something specific |
| `.claude/memory/` or a top-level `memory/` directory present | 10 | State persistence — the agent learns and remembers across sessions |
| No credential exposure detected in tracked files | 15 | Security hygiene — hardcoded secrets are a critical risk |
| `template.yaml` exists (deployment metadata) | 10 | Deployability — can run on any platform without manual setup |
| **Total** | **100** | |

An agent with no skill of its own — nothing under `.claude/skills/` beyond scaffold upkeep skills such as onboarding or dashboard updates — is capped at 59: it cannot do its job yet, whatever else is in place.

Score label:
- 80–100 → **Well-designed** (green)
- 60–79 → **Functional** (amber)
- 40–59 → **Needs improvement** (amber)
- 0–39 → **Early stage** (red)

### 3d: Gap List

For each failed criterion, produce a gap entry with a plain-language action:
- `CLAUDE.md missing` → "Add CLAUDE.md: write a clear purpose statement and operating instructions for this agent. This is the single most important file."
- `.env.example missing` → "Add .env.example listing every environment variable the agent needs (with placeholder values, not real ones). Makes the agent portable and self-documenting."
- `.gitignore missing/incomplete` → "Add .gitignore excluding .env, .env.*, .mcp.json, credentials.json, *.pem, *.key, content/, .claude/projects/, .claude/plugins/ — prevents secrets reaching version control. Commit .claude/settings.json only without /opt/trinity/ hook paths or credential keys (ent#708)."
- `.claude/skills/ missing` → "Create .claude/skills/ and add at least one skill file — a markdown file describing a specific task the agent knows how to do. This gives the agent structured, reusable capabilities."
- `.claude/memory/ missing` → "Create .claude/memory/ with a memory_index.json file — lets the agent persist facts, decisions, and context across sessions instead of starting fresh every time."
- `credential exposure` → "URGENT: Remove credentials from tracked files before sharing or deploying this agent. Use .env.example to document what's needed; actual values go in .env (gitignored)."
- `template.yaml missing` → "Add template.yaml describing the agent's name, purpose, and resource needs — enables deployment on any platform (Trinity, Kubernetes, etc.) without manual setup."
- `freeform delegation` (Claude Code agents: a `template.yaml` schedule `message` that is prose rather than a one-line `/playbook [args]` call, or a skill/CLAUDE.md that instructs the agent to brief other agents in prose instead of calling their playbooks) → "Move the work into a named playbook and call it: schedules and inter-agent hand-offs should be one-line `/playbook [args]` calls (fleet convention `protocols/playbook-call.md`). Prose briefs are unversioned process — the platform cannot measure or guard them, and changing the process means editing every caller."

### 3e: Quick Wins vs. Structural Changes

The split is **mechanical vs. decision-gated**, not fast vs. slow — an agent executes both; structural items just need an operator decision first.

**Quick wins** (mechanical — an agent applies each in minutes, no decisions needed):
- Creating .env.example
- Adding .gitignore exclusions
- Adding template.yaml (if CLAUDE.md exists — the agent's identity is clear)
- Writing a missing/empty CLAUDE.md when the codebase makes the purpose obvious

**Structural changes** (need an operator design decision before an agent executes):
- Adding .claude/skills/ from scratch (which capabilities?)
- Refactoring agent to follow stateful-folder pattern

### 3f: Autonomy Level

Infer from what's present:
- Has `schedules:` in template.yaml → `scheduled`
- Has `credentials.mcp_servers` in template.yaml → `mcp-connected`
- Has `.claude/memory/` or `memory/` → `memory-enabled`
- Has `.claude/skills/` with ≥ 3 skills → `skill-rich`
- None of the above → `basic`

Autonomy summary string: list applicable tags joined by `, ` or `basic` if none.

### 3g: Keep, Wrap or Rebuild — every automation that is not a Claude Code agent

One verdict per automation, from the same signals whatever the tool:

| Signal | Where to read it | Points to |
|--------|------------------|-----------|
| Only fixed steps (fetch, map, filter, send); no AI step | n8n node types · code with no LLM call | **Keep** |
| Runs every few minutes or on every event; cost per run matters | schedule interval, cron line, `volume` | **Keep** — an agent per run costs too much |
| One AI call used as a fixed step, no free text in, little branching, nothing remembered | one LLM node / one API call in a straight line | **Keep** — an agent would not do it better |
| Fixed steps, but it sends email, writes to the CRM, posts publicly or moves money and nobody approves it | write nodes / API calls, no approval step | **Wrap**, with an approval step |
| Fixed steps, but a person decides when to run it and checks the result | manual trigger, run-by-hand script | **Wrap** |
| An AI agent step, several chained AI calls, or AI reading free text (email, chat, transcripts, forms) | agent / LLM nodes, prompt files, free-text triggers | **Rebuild** |
| Many IF / Switch branches or long if-else chains sorting free text by hand-written rules | branch count, rule tables | **Rebuild** |
| AI plus state kept between runs in a sheet, database or files | store read + write, memory nodes, state files | **Rebuild**, with memory |

Order when signals conflict: judgment signals (the last three rows) win over everything; then high volume means keep; then costly unapproved writes mean wrap; otherwise keep.

**n8n and described automations:** the scanner already applied this rubric. Accept its verdict unless you have a concrete reason not to — you read the prompt excerpt and it is a fixed template, the workflow is a test stub, a "building block" belongs with its caller. To change one, add an entry to `overrides` in the data file (Step 7) with the new `verdict`, a `verdict_reason` that states what you saw, and a `confidence`. Never raise a confidence without new evidence. Improve the drafted `purpose` the same way where the workflow name and prompt excerpt tell you what it is really for; with more than about 30 automations, improve the wrap and rebuild ones and leave the rest.

**Code (`framework`, `freeform-coded`, `script`):** read the entry points and apply the same table yourself. A `script` with no LLM that runs on a timer is the textbook keep. A LangChain or CrewAI app is usually a rebuild — it is already an agent in everything but form — but say keep when it is a fixed chain that works and nobody edits. Write the same fields the scanner writes:

- `verdict`: `keep` | `wrap` | `rebuild`
- `verdict_reason`: one or two plain sentences naming what you saw
- `confidence`: `high` (the code shows it) | `medium` (most signals agree) | `low` (resting on one signal or on naming)
- `evidence`: 3–8 short lines — size, how it starts and how often, AI steps, free-text input, branches, costly writes, state, approval step, error handling
- `effort`: `None` | `Small` | `Medium` | `Large`
- `risks`: what could go wrong if the verdict is followed (or ignored)
- `questions`: what only the owner knows — failure cost, real volume, how often it changes, who fixes it
- `trinity_value`: for keep, "None. It already does its job where it is."
- `next_step`: one line — for keep "No action" plus anything to watch; for wrap what the wrapper does; for rebuild what to build first

**Honest outcomes are required.** If every automation in the scan is a keep, the report says so on page one and recommends nothing else.

## Step 4: Fleet Architecture Recommendation

This step is about **agents**: the existing Claude Code agents plus the automations with a `rebuild` or `wrap` verdict (they will be agents, or have one in front). Keep items are not part of the architecture — leave them out of the diagram. If there are fewer than two such entries, skip this step and omit `fleet_topology`.

All of this lands in the report's appendix for the technical team. An n8n "Chief" workflow with a rebuild verdict counts in role assignment like a Claude Code coordinator (note that it has to be rebuilt first). Read each entry's purpose and apply these heuristics:

### Role Assignment

Assign each agent exactly one primary role:

**Hub / Orchestrator** — matches if CLAUDE.md purpose contains any of:
`orchestrat`, `chief`, `coordinator`, `chief of staff`, `manager`, `director`, `oversee`

**Knowledge Brain** — matches if purpose contains:
`knowledge`, `brain`, `research`, `memory`, `second brain`, `intel`, `information`

**Domain Manager** — matches if purpose contains domain-management signals without hub signals:
`product`, `engineer`, `marketing`, `sales`, `finance`, `hr`, `operations`, `devops`

**Specialist** — default role if no other role matched

If multiple agents match Hub: recommend the highest-scorer as Hub; note the others as Hub candidates. Recommend exactly **one** orchestrator.

If no Hub exists: recommend the highest-scoring `claude-code` agent as the candidate Hub (a rebuild-verdict orchestrator workflow, if one exists, is noted as the design to rebuild from). With no Claude Code agents at all, recommend a coordinator only when three or more items will become agents.

### Shared knowledge agent

If there is no Knowledge Brain agent and three or more items are or will be agents: recommend creating one. Say explicitly:
> "Your agents have no shared knowledge. Consider adding one long-running agent with structured memory that the others ask for company knowledge, market context and past decisions. The concrete path: `/create-agent:custom` scaffolds one — describe it as a knowledge-base agent (typed graph, layered vault, scheduled coherence jobs) and add `/agent-dev:add-memory` for the structured memory layer."

If a Knowledge Brain exists: call out which agent fills this role and note which other agents should be wired to query it.

### Memory Recommendation (per agent)

For each agent that keeps no state (no `.claude/memory/` or `memory/`, no articulated state files), recommend a **specific memory kind** — installed via `/agent-dev:add-memory` — chosen from what the agent actually does:
- **file awareness** — the agent works over a corpus of documents/code it should know its way around
- **knowledge graph** — the agent accumulates entities and relationships (contacts, competitors, dependencies)
- **structured state** — the agent runs a repeatable process and must remember where things stand (queues, statuses, ledgers)
- **multi-session tracking** — the agent's work spans sessions and it must recall decisions and context

Never recommend generic "add memory" — always name the kind and the one-line reason.

### Shared facts (canon layer) recommendation

Identify which agents produce shared facts others might consume:
- Any agent with "report", "analysis", "research", "track", "monitor" in its purpose → canon publisher candidate
- Any agent with "orchestrat", "chief", "coordinator" → canon consumer candidate

Recommend (only when two or more agents exist or will exist): "Share facts between agents — install via `/agent-dev:add-canon` — have [publishers] write to `canon/agents/<name>/facts.yaml` so [consumers] can query current facts without ad-hoc chat calls."

### ASCII Fleet Topology Diagram

Draw a simple ASCII diagram. Use this template, filling in actual agent names:

```
                    ┌─────────────────┐
                    │  [HUB AGENT]    │  ← Orchestrator
                    │  score / verdict│
                    └────────┬────────┘
                             │
           ┌─────────────────┼─────────────────┐
           ▼                 ▼                 ▼
  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
  │ [DOMAIN MGR] │  │ [KNOWLEDGE]  │  │ [DOMAIN MGR] │
  │  score: XX%  │  │  score: XX%  │  │  score: XX%  │
  └──────┬───────┘  └──────────────┘  └──────┬───────┘
         │                                    │
    ┌────┴────┐                          ┌────┴────┐
    ▼         ▼                          ▼         ▼
[SPEC]     [SPEC]                     [SPEC]     [SPEC]
```

For fleets ≤ 3 agents, simplify to a two-level diagram. For fleets > 8 agents, group specialists by their domain manager.

Draw the diagram in plain ASCII (no Unicode box-drawing — use `+`, `-`, `|`, `>`, `<`, `v`, `^`). Ensure the diagram fits in 72 characters wide.

**Revised diagram using ASCII-safe characters:**
```
                  +-------------------+
                  |   [HUB AGENT]     |  <- Orchestrator
                  |   score: XX%      |
                  +--------+----------+
                           |
          +----------------+----------------+
          v                v                v
  +--------------+  +--------------+  +--------------+
  | [DOMAIN MGR] |  | [KNOWLEDGE]  |  | [DOMAIN MGR] |
  |  score: XX%  |  |  score: XX%  |  |  score: XX%  |
  +------+-------+  +--------------+  +------+-------+
         |                                   |
    +----+----+                         +----+----+
    v         v                         v         v
 [SPEC]    [SPEC]                    [SPEC]    [SPEC]
```

## Step 4b: Map Recommendations to Marketplace Skills

Every architecture recommendation must resolve to a **runnable install** from the abilities plugin marketplace (`Abilityai/abilities` — the plugin layer maintained by trinity-pm). This is what turns the report from advice into a work order:

| Fleet need | Marketplace skill | When to recommend |
|------------|-------------------|-------------------|
| Designate/create the orchestrator | `agent-dev:add-orchestrator` | Always — every fleet gets exactly one hub; installs /discover-agents, /orchestrate, /compose-system on it |
| Add memory (name the kind) | `agent-dev:add-memory` | Any agent with no persistent state; pick the kind per the Memory Recommendation heuristic in Step 4 |
| Shared knowledge agent | `create-agent:custom` + `agent-dev:add-memory` | No Knowledge Brain agent exists in the fleet |
| Build the agents for wrap and rebuild verdicts | `agent-dev:agent-fleet-migrate` (it scaffolds with `create-agent:custom`, builds a wrapper agent for wrap items and a full agent for rebuild items; sources are never changed) | Every `wrap` and `rebuild` automation — **never** a `keep` |
| Shared facts layer | `agent-dev:add-canon` | ≥ 2 agents where one produces facts another consumes |
| Cross-actor project management | `agent-dev:add-project-management` | The hub coordinates work across humans + agents |
| Audit / refine an existing agent | `create-agent:review` + `create-agent:adjust` | Any Claude Code agent scoring 40–79 |
| Make a playbook callable by other agents / fix freeform delegation | `agent-dev:adjust-playbook` (Make Callable by Other Agents) | Any `freeform delegation` gap |
| Run unattended with schedules, approvals and cost per run | `trinity:onboard` | Existing agents, and wrap / rebuild items once built — never offered for keep items |

Build an `upgrade_paths` list (see Step 7 JSON): each entry names the need, the marketplace skill, the target agent(s), and a one-line reason. These feed the appendix's **"Installable fixes"** table and turn work-order checkboxes into commands — e.g. `- [ ] Run /agent-dev:add-orchestrator on <hub>` instead of "wire the hub". No upgrade path may name a keep item as a target.

## Step 5: What To Do Next, by Verdict

The report has no phased migration roadmap. It has one short list per verdict (`next_steps`), written for this stack — name the automations:

- **`keep`** — leave them running; say which ones need a failure alert added in their own tool (the ones with "Error handling: none found"); say what would make you look again (people adding rules or AI steps).
- **`wrap`** — the workflow stays unchanged and gets a way to be called (a webhook); an agent starts it, shows a person what is about to be sent or written and waits for a yes; after a stretch of clean runs, decide which approvals can go. Name which item to wrap first and why.
- **`rebuild`** — which one first (the one that changes most or fails most, or the one whose mistakes cost most); build the agent, run it beside the old workflow, compare; switch the old one off only after the agent has matched it. `/agent-dev:agent-fleet-migrate` does the build.
- **`agents`** (only when Claude Code agents were found) — the fixes in order: any credential exposure first (remove, rotate, gitignore), then the mechanical quick wins, then the decisions.

Omit a list when no item has that verdict; the report then prints sensible defaults for wrap and rebuild.

**Where a platform comes in:** only at the end of wrap and rebuild, and for existing agents that should run unattended. Trinity is free to self-host; what it adds there is a schedule per agent, an approval step for risky actions, a record of every run with its cost, and one place to see and stop everything. Never list "deploy to Trinity" against a keep item.

## Step 6: Write the Page-One Summary

Three things, in plain words, specific to this stack:

- `headline` — one or two sentences: how many of each verdict and the one thing the reader should take away. If most things should stay as they are, say that first.
- `top_actions` — exactly three (fewer if there are fewer things worth doing), each naming an automation or agent and the reason. A credential exposure is always #1.
- `risks` — up to four, most serious first: unapproved costly writes, automations with no error handling, anything marked inactive that may be dead, verdicts that rest on a description, low-confidence verdicts that need the owner's answer.

Page one has to fit on one page: keep the headline under about 300 characters and each action and risk under about 200. Detail belongs in the per-automation entries, not here.

Also compile `quick_wins` for the appendix (Claude Code agents only): the mechanical fixes across all agents, deduplicated, security first, capped at 12.

## Step 7: Build the JSON Data File

Write `/tmp/fleet_analysis_data.json`. **n8n and inventory automations are not copied in by hand** — the report script merges them from `/tmp/fleet_scan.json` (Step 8, `--scan`). The data file carries what you decided: the summary, the Claude Code agents, the code automations you judged yourself, and any overrides to the scanner's entries.

```json
{
  "generated_at": "YYYY-MM-DD",
  "scan_path": "<paths, and inventory file names>",
  "summary": {
    "headline": "<one or two sentences>",
    "top_actions": ["<action 1>", "<action 2>", "<action 3>"],
    "risks": ["<risk>", "..."]
  },
  "agents": [
    {
      "name": "<name>", "dir": "<path>", "paradigm": "claude-code",
      "purpose": "<first paragraph of CLAUDE.md>",
      "role": "<hub|knowledge|domain-manager|specialist>",
      "autonomy_level": "<tags>",
      "maturity_score": 0,
      "score_label": "<Well-designed|Functional|Needs improvement|Early stage>",
      "gaps": ["<gap>"], "quick_wins": ["<win>"], "structural_changes": ["<change>"]
    },
    {
      "name": "<name>", "dir": "<path>", "paradigm": "<framework|freeform-coded|script>",
      "basis": "code",
      "purpose": "<what it does, one sentence>",
      "autonomy_level": "<how it starts: cron every 5 min, webhook, by hand>",
      "verdict": "<keep|wrap|rebuild>",
      "verdict_reason": "<one or two plain sentences>",
      "confidence": "<high|medium|low>",
      "evidence": ["<what was seen>", "..."],
      "effort": "<None|Small|Medium|Large>",
      "risks": ["..."], "questions": ["..."],
      "trinity_value": "<what a platform adds; for keep: None. ...>",
      "next_step": "<one line>"
    }
  ],
  "overrides": {
    "<automation name or file path from the scan>": {
      "verdict": "<keep|wrap|rebuild>", "verdict_reason": "<what you saw>",
      "confidence": "<high|medium|low>", "purpose": "<better one-liner>",
      "next_step": "<one line>"
    }
  },
  "next_steps": {
    "keep": ["..."], "wrap": ["..."], "rebuild": ["..."], "agents": ["..."]
  },
  "fleet_topology": {
    "hub": "<name or null>", "knowledge_brain": "<name or null>",
    "domain_managers": ["<name>"], "specialists": ["<name>"],
    "ascii_diagram": "<72-char-wide ASCII art, newlines as \\n>",
    "notes": ["<shared knowledge note>", "<shared facts note>"]
  },
  "upgrade_paths": [
    { "need": "<orchestrator|memory|knowledge|build agents|shared facts|project-management|audit|deploy>",
      "skill": "<marketplace skill, e.g. agent-dev:add-orchestrator>",
      "targets": ["<name>"], "note": "<one-line reason>" }
  ],
  "quick_wins": ["<win>"],
  "not_agents": ["<path scanned, nothing found>"]
}
```

Checks before generating:

- Every entry in `agents` has a `paradigm` and exactly one of `maturity_score` (Claude Code) or `verdict` (everything else). No `migration_readiness` — that field is retired.
- `verdict` is exactly `keep`, `wrap` or `rebuild`; every verdict has a `verdict_reason` and a `confidence`.
- Override keys match a `name` or `dir` in the scan file exactly; an override changes only the fields it names.
- No upgrade path targets a keep item. No text promises a duration. `ascii_diagram` is printable ASCII only.
- `scan_path` is short and readable (`~/automations/n8n, zaps.csv`), not a list of long absolute paths.
- Omit `fleet_topology`, `upgrade_paths`, `quick_wins` when there is nothing to put in them — the report drops empty sections.

## Step 8: Generate the PDF, Markdown and JSON

Resolve the output directory by environment:
- **Trinity container** (`/home/developer/public/` exists): `OUTPUT_DIR="/home/developer/public"`
- **Local run**: `OUTPUT_DIR="./session-files/$(date +%Y-%m-%d)_agent_fleet_analysis"` if the repo uses a `session-files/` convention; otherwise a `fleet-analysis/` folder in the working directory. Never write into the scanned repos.

```bash
DATE=$(date +%Y-%m-%d)
SCRIPT_DIR="<skill base directory>/scripts"

python3 "$SCRIPT_DIR/generate_report.py" \
  --data /tmp/fleet_analysis_data.json \
  --scan /tmp/fleet_scan.json \
  --output   "$OUTPUT_DIR/agent-fleet-analysis-${DATE}.pdf" \
  --markdown "$OUTPUT_DIR/agent-fleet-analysis-${DATE}.md" \
  --json-out "$OUTPUT_DIR/agent-fleet-analysis-${DATE}.json"
```

Leave out `--scan` when Step 2 ran no scanner (a Claude Code-only folder). `--json-out` writes the merged data — scanner entries, your overrides and your own entries in one file — which is the work order `/agent-dev:agent-fleet-migrate` reads.

Check ReportLab before the first run (`python3 -c "import reportlab"`); if it is missing, install it (`pip install reportlab`) rather than stopping at the last step.

If the script exits non-zero, print the error and stop.

## Step 9: Deliver the Files

**On Trinity:** call `mcp__trinity__share_file` for BOTH `agent-fleet-analysis-${DATE}.pdf` and `agent-fleet-analysis-${DATE}.md`. Print:
```
Agent Fleet Analysis report generated.
PDF (for humans):      <pdf_url>
Markdown (for agents): <md_url>
```

**Locally** (no Trinity, or the file isn't in the container): print all three paths and, on macOS, open the output folder (`open "$OUTPUT_DIR"`):
```
Report saved:
  PDF (for humans):      <OUTPUT_DIR>/agent-fleet-analysis-<date>.pdf
  Markdown (for agents): <OUTPUT_DIR>/agent-fleet-analysis-<date>.md
  Data JSON:             <OUTPUT_DIR>/agent-fleet-analysis-<date>.json
```

Then print the result in three lines the person can read without opening anything: the keep / wrap / rebuild counts, the first of the top actions, and the biggest risk.

**Next step to offer:** `/agent-dev:agent-fleet-migrate <the .json file>` builds the agents for the wrap and rebuild items in a separate folder and leaves every source untouched. Do not offer it when everything is a keep — say that nothing needs building.

---

## Error Handling Reference

| Situation | Action |
|-----------|--------|
| A scan path doesn't exist | Report it, continue with remaining paths; stop only if none remain |
| Nothing found in any path or inventory | Print the Step 2 suggestion, stop |
| Scanned path holds automations that are not Claude Code agents | Classify per Step 2, give each a keep / wrap / rebuild verdict (3g), include as first-class entries |
| Very large export (hundreds of workflows) | The scanner handles it in seconds; do not open the files. Review the scanner's wrap and low-confidence verdicts, improve purposes for wrap and rebuild items only; the PDF keeps keep items in the table and details the rest |
| Inventory file unreadable or has no `name` column | Print which file and what is missing, continue with the paths; stop only if nothing else was given |
| Every automation is a keep | Say so on page one; no wrap / rebuild lists, no platform recommendation, no migrate offer |
| Directory has LLM code but classification is ambiguous | Prefer `freeform-coded` if prompts + an agentic loop are evident; otherwise `non-agent` — never guess an agent into existence |
| CLAUDE.md exists but is empty | Score identity criterion 0, list "write the empty CLAUDE.md" as a quick win |
| ReportLab not installed | Install it (`pip install reportlab`) and continue; if that fails, print the command and stop |
| Output path not writable | Print path and permission error, stop |
| JSON data malformed | Print which field failed validation, stop |
| share_file unavailable / local run | Print local paths, open folder on macOS, continue (not a fatal error) |
