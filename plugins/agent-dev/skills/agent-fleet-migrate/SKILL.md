---
name: agent-fleet-migrate
description: Build the agents an agent-fleet-analysis work order calls for, and nothing else. Follows the keep / wrap / rebuild verdicts — keep items are left exactly where they are, wrap items get a wrapper agent that starts the unchanged workflow behind an approval step, rebuild items become full Claude Code agents with their logic extracted (n8n exports, LangChain/CrewAI/AutoGen apps, custom AI code, scripts, described Zapier/Make automations), and existing Claude Code agents are copied and fixed. Sources are never changed; everything lands in fleet-migrated/, every built agent passes the review gate, and the run ends with a per-verdict report plus a gated deploy offer.
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, Skill, AskUserQuestion
user-invocable: true
argument-hint: "[report.md | report.json | fleet-path ...] [--target dir]"
metadata:
  version: "1.5"
  created: 2026-07-30
  updated: 2026-12-01
  author: Ability.ai
  changelog:
    - "1.5: Fixes from the first dry run — a wrap approval states what it can honestly show (a workflow that drafts and sends in one run is approved to start, and splitting the send is a listed prerequisite); a source may be a single file; target folders get a slug rule; one approval per run (chat locally, the platform gate on Trinity); the wrapper's domain skill is written once, by create-playbook; composed skills' own GitHub and deploy steps are declined inside the loop; new status `blocked` when skill files cannot be written, with where they were staged; the repo command no longer stops on an already-committed agent; webhook prerequisites name response mode, activation and authentication"
    - "1.4: Follows the keep / wrap / rebuild verdicts of agent-fleet-analysis 3.0 instead of converting everything — keep items are listed and left in place, wrap items get a wrapper agent (one skill that calls the unchanged workflow behind an approval step), rebuild items are converted as before; automations known only from a description are built from the description and marked for checking against the real thing; reports from before 3.0 are re-analysed first; statuses gain `wrapped` and `left in place`"
    - "1.3: The read token's real place in the UI — Settings → MCP Keys → Personal GitHub Token for a person, Settings → Integrations for the instance PAT (there is no 'Settings → GitHub token' page)"
    - "1.2: Missing-knowledge-brain next-action points at /create-agent:custom — the kb-agent wizard was retired (create-agent 2.0.0, 2026-09-14)"
    - "1.1: Deploy gate is repository-first — each migrated agent gets a GitHub repo as its final migration step (gh repo create --source=. --push) so /trinity:onboard deploys by cloning it and deploy_system can name it as template: github:Org/repo; names the instance GitHub token (Settings → GitHub token, Contents: Read) as the read prerequisite, and requires repo-less agents to be recorded in the report with what the local-file fallback costs"
    - "1.0: Initial version — execute the agent-fleet-analysis work order: non-destructive copies, per-paradigm logic extraction (n8n / framework / freeform), composed marketplace fixes, per-agent review gate + maturity re-score, capability coverage matrix, gated deploy handoff"
---

# Agent Fleet Migrate

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` in this file's frontmatter (read the file if it is not in view) — e.g. `agent-fleet-migrate vX.Y — recent: <summary>`. Then proceed.

Execute the work order that `/agent-dev:agent-fleet-analysis` produces. The analysis is the *diagnose* half; this skill is the *execute* half — the same relationship as `create-agent:review` → `create-agent:adjust`, one level up.

**It builds only what the verdicts call for.** The analysis gives every automation one of three verdicts, and this skill does a different thing for each:

| Verdict | What this skill does |
|---------|----------------------|
| `keep` | Nothing. The automation is listed in the manifest and the report as **left in place**, with the analysis' reason. It is not a skipped item and not a failure — it is the right outcome. |
| `wrap` | Builds a small **wrapper agent**: the workflow stays unchanged in its own tool; the agent starts it, shows a person what is about to be sent or written, waits for a yes, and records the result. |
| `rebuild` | Builds a full agent: the automation's logic is extracted into instructions, skills, credentials references and memory. |
| *(Claude Code agent, scored not judged)* | **Uplift**: a copy of the agent with its gaps fixed. |

**Three properties are non-negotiable:**

1. **Non-destructive.** Source agents are never mutated — not even "safe" fixes. All writes land in the target workspace; a run is reversible by deleting a folder. The run proves this at the end (Step 7).
2. **Composition, not duplication.** This skill owns exactly three things: copy semantics, per-paradigm logic extraction, and the fleet-level before/after report. Every other stage is a named skill invocation (see the composition table). This file must contain **no inline restatement of any composed skill's checks or templates** — a restated rubric line is future drift. Gaps found in a composed skill get fixed *in that skill*.
3. **Honest gates.** An agent is reported "migrated" only after the review gate passes and the re-score clears the bar (Step 4d). Failures are reported as failures with named findings — never rounded up. A gate FAIL is a blocker, not an advisory.

## Composition table

| Stage | Invoke |
|-------|--------|
| Work order (missing or stale) | `/agent-dev:agent-fleet-analysis` |
| Scaffold target shape (non-Claude-Code paradigms) | `/create-agent:custom` |
| Extracted capabilities → skills | `/agent-dev:create-playbook` |
| Gap fixes on the copies | `/create-agent:adjust` (composes the review itself) |
| Memory / hub / canon wiring | `/agent-dev:add-memory` · `/agent-dev:add-orchestrator` · `/agent-dev:add-canon` — driven by the work order's `upgrade_paths`, which already names the skill per agent |
| **Verification gate** | `/create-agent:review` per migrated copy |
| Numeric before/after | `/agent-dev:agent-fleet-analysis` re-run on the target workspace |
| Deploy handoff (gated) | A GitHub repo per migrated agent, then `/trinity:onboard` per agent (deploys from the repo), or `mcp__trinity__deploy_system` naming each member `github:Org/repo` |

Execution is **sequential in the main loop** — one agent at a time, in manifest order. Slower than fan-out, but every composed skill resolves exactly as it does when the user runs it directly.

## Usage

```
/agent-fleet-migrate [report.md | report.json | fleet-path ...] [--target dir]
```

- **Report path** (`.md` or `.json` from a previous analysis run): execute it.
- **Fleet path(s)** (directories of agents): run `/agent-dev:agent-fleet-analysis` on them first, then execute the fresh report.
- **Nothing**: find the newest `agent-fleet-analysis-*.json` in the conventional output locations — `./session-files/*_agent_fleet_analysis/`, `./fleet-analysis/`, `/home/developer/public/` — and confirm it at the plan gate.
- `--target dir`: target workspace (default `./fleet-migrated/`). Never inside any source agent directory.

---

## Step 1: Resolve the Work Order

Parse the arguments per Usage. Whenever a markdown report is given or found, prefer its JSON twin (`agent-fleet-analysis-<date>.json`, written alongside) — the structured form carries `agents[]`, `upgrade_paths`, `fleet_topology`, and the roadmap without re-parsing prose. If only the markdown exists, work from it.

**Staleness check:** if any source agent directory listed in the report contains files newer than the report file itself, the diagnosis may no longer match reality. Say which directories changed and offer to refresh via `/agent-dev:agent-fleet-analysis` before executing. Proceeding on a stale report is the operator's call, made at the plan gate — never silent.

**Dead ends get a next action, never silence:**

| Situation | Action |
|-----------|--------|
| No report found anywhere | Print: `No fleet-analysis report found. Run /agent-dev:agent-fleet-analysis <fleet-path> first, or pass the fleet path directly to this skill.` Stop. |
| Report references source dirs that no longer exist | List them; migrate the ones that do exist; record the missing ones as `failed — source directory gone`. |
| Report has zero agents | Print the analysis skill's own no-agents guidance and stop. |
| Report predates analysis 3.0 (entries that are not Claude Code agents carry `migration_readiness` and no `verdict`) | Re-run `/agent-dev:agent-fleet-analysis` on the source paths — do not guess paradigms or verdicts, and do not treat a readiness score as a rebuild verdict. |
| Every automation is a `keep` and there are no Claude Code agents to fix | Print the list with the reasons and: `Nothing to build — these are fine where they are.` Stop. |

## Step 2: Migration Manifest — the Plan Gate

Build the manifest from the work order and present it for **one approval before any write**. Every row is editable at the gate (skip an agent, rename a target, change the hub):

```
## Migration manifest — approve before any write

Work order: <report path> (generated <date>, <fresh | STALE — details above>)
Target:     <target dir>   Sources: never mutated

| # | Item | Type | From the analysis | Action | Target |
|---|------|------|-------------------|--------|--------|
| 1 | <name> | claude-code | 45% build quality | uplift (copy + fix gaps) | <target>/<name>/ |
| 2 | <name> | n8n | rebuild · high confidence | rebuild (scaffold + extract) | <target>/<name>/ |
| 3 | <name> | n8n | wrap · medium confidence | wrap (wrapper agent + approval) | <target>/<name>/ |
| 4 | <name> | zapier (described) | rebuild · medium | rebuild from description | <target>/<name>/ |
| 5 | <name> | n8n | keep · high confidence | leave in place | — |

Coordinator: <name>  (from fleet_topology.hub, when present)
Fleet wiring after per-agent work: <upgrade_paths entries, mechanical vs. handoff — see Step 5>
Left in place: <N keep items — reasons in the analysis>
Skipped: <list with reasons — operator exclusion, low-confidence verdict the operator wants to check first>
```

Actions are: **uplift** (`claude-code` — the copy is the migration; fixes close the gap list), **rebuild** (verdict `rebuild` — scaffold + extraction), **wrap** (verdict `wrap` — wrapper agent), **leave in place** (verdict `keep` — no write of any kind), **skip** (recorded with reason). The default follows the verdicts exactly. Point out every `low`-confidence wrap or rebuild and suggest the operator answers the analysis' questions for it first.

The operator may change an action at the gate — including building an agent for a keep item. Do it, and record it in the report as an operator override with the analysis' original reason beside it; never do it unasked.

If nothing is left to build after the gate, print what was left in place or skipped and why. Stop — an empty manifest is not a run.

The **deploy offer is a second, separate gate** (Step 8). Approving the manifest never implies deployment.

## Step 3: Prepare the Target Workspace

```bash
TARGET="${TARGET_DIR:-./fleet-migrated}"
mkdir -p "$TARGET"
STAMP="$TARGET/.pre-migration-stamp"
touch "$STAMP"   # mtime marker — Step 7 proves no source file is newer than this
```

**Re-run semantics (additive, never destructive):** if `<target>/<name>/` already exists from a previous run, do **not** re-copy, delete, or overwrite it — treat it as a resume: skip Step 4a for that agent and run Steps 4b–4d against the existing copy. Hand-edits the user made to a migrated copy are preserved; the git history inside each copy (initialized in 4a) shows exactly what each run changed. To start over instead, the user deletes the folder or passes a fresh `--target`.

## Step 4: Per-Agent Migration Loop

Process manifest agents sequentially. **One agent's failure never aborts the fleet run** — record the failure with its named reason and continue with the next agent.

### 4a: Copy or scaffold — the non-destructive workspace

**Target folder names.** `<name>` in every target path is a slug of the item's name: lowercase, letters, digits and hyphens only, bracketed tags and tool words dropped, at most 40 characters (`[CLIENT] [SALES] ai_powered_sales_outreach` → `sales-outreach`). Show the slug beside the original name in the manifest; on a clash add a number.

**A source may be a single file.** The work order's `dir` is a folder for agents and code, and a file for an n8n workflow (`…/workflow.json`). Copy what it names — a file with `cp`, a folder with `rsync` — and apply the staleness check (Step 1) and the untouched proof (Step 7) to that file or folder.

**`claude-code` (uplift):** copy the source into the target, excluding volatile and secret-bearing paths, then initialize git so every later change is diffable:

```bash
SRC="<source agent dir>"; DEST="$TARGET/<name>"
mkdir -p "$DEST"
rsync -a \
  --exclude ".git" --exclude "node_modules" --exclude ".venv" --exclude "venv" \
  --exclude "__pycache__" --exclude ".env" --exclude ".env.*" --exclude ".mcp.json" \
  --include ".env.example" \
  "$SRC/" "$DEST/"
git -C "$DEST" init -q
git -C "$DEST" add -A && git -C "$DEST" commit -qm "pre-migration copy of $SRC"
```

Real `.env` / `.mcp.json` files are deliberately left behind — the migrated copy documents credentials via `.env.example` only; the user re-supplies real values when running the copy.

**`rebuild` (any paradigm that is not Claude Code):** copy the source material to `<target>/_sources/<name>/` (same exclusions; reference only, never git-inited) — the extraction in 4b reads from this copy, not from the original. For a one-file export holding many workflows, copy the file once and extract only the named workflow. Then scaffold the target agent: **Invoke `/create-agent:custom`** for `<target>/<name>/` with the purpose from the analysis (the report's `purpose` field) as the agent's stated purpose. Port the 4b extraction results into the scaffold.

**`wrap`:** copy the source to `<target>/_sources/<name>/` the same way, for reference. **Invoke `/create-agent:custom`** for `<target>/<name>/` with this purpose: *runs the "<workflow name>" workflow on request or on schedule, shows a person what it is about to send or write, waits for approval, and records what happened.* The workflow's own logic is **not** ported — it keeps running in its own tool. 4b extracts only the calling contract.

**Described automations (`basis: description`):** there is no source to copy. Save the analysis entry as `<target>/_sources/<name>/description.json` and build from it. Everything built this way is marked in the coverage matrix `from description — check against the real automation`.

**`keep`:** nothing is copied, scaffolded or written.

### 4b: Per-paradigm logic extraction (rebuild and wrap actions)

The one piece of new IP this skill owns. Extraction turns source artifacts into four kinds of ported material: **identity** (→ CLAUDE.md), **skill candidates** (→ `/agent-dev:create-playbook`, one per capability), **credential references** (→ `.env.example` entries, names + placeholders only, never values), and a **memory-kind recommendation** (→ `/agent-dev:add-memory`, using the analysis skill's four kinds vocabulary: file awareness / knowledge graph / structured state / multi-session tracking).

**`n8n`** — read each workflow JSON (`name`, `nodes[]`, `connections`):

- *Identity:* system prompts embedded in AI/LLM/Agent nodes (`systemMessage`, `prompt`, `text` parameters) + the workflow name and any sticky-note documentation → the CLAUDE.md identity section.
- *Skill candidates:* one per trigger-to-sink path through the connection graph, and one per `Execute Workflow` sub-workflow target. Intermediate nodes (HTTP Request, transform, DB) become **steps inside** that skill, not separate skills.
- *Triggers:* Cron/Schedule Trigger nodes → a `schedules:` recommendation in the copy's template.yaml; Webhook triggers → the skill's documented input contract.
- *Credentials:* every node-level `credentials` reference → one `.env.example` entry named after the service.
- *State:* data-store / DB / spreadsheet nodes → memory kind (usually structured state).

**`framework` (LangChain / CrewAI / AutoGen)** — read entry points and agent definitions:

- *Identity:* system prompts, prompt templates, CrewAI `role`/`goal`/`backstory`, AutoGen agent descriptions → CLAUDE.md.
- *Skill candidates:* each `@tool`/Tool definition, chain, or crew task → one skill candidate; agent-to-agent edges → delegation notes in CLAUDE.md.
- *Credentials:* `os.environ` / `getenv` / dotenv keys actually read by the code → `.env.example`.
- *State:* vector stores and retrievers → file awareness; entity/relationship stores → knowledge graph; queues, checkpointers, run ledgers → structured state.

**`freeform-coded`** — read the prompt assets and the agentic loop:

- *Identity:* `prompts/` dir, `*_prompt*` files, inline system-prompt strings → CLAUDE.md.
- *Skill candidates:* discrete functions or CLI subcommands the loop dispatches to → one each.
- *Credentials:* env-var reads → `.env.example`.
- *State:* state files, JSON ledgers, SQLite schemas → the matching memory kind.

**`script`** — read the script and what schedules it:

- *Identity:* the header comment, README and function names → CLAUDE.md. A script with a rebuild verdict has one because of what it decides, so state those decisions in words.
- *Skill candidates:* one per job the script does; the fixed mechanical parts stay as code the skill runs, the judgment parts become instructions.
- *Triggers:* the crontab line / timer / scheduled workflow → a `schedules:` recommendation.
- *Credentials:* env-var reads and config files → `.env.example`.

**Described (`zapier`, `make`, any `basis: description`)** — the description is all there is:

- *Identity:* the entry's `purpose` / notes → CLAUDE.md.
- *Skill candidates:* one skill for the whole automation, its steps written from `trigger`, `apps` and the notes; ask nothing, invent nothing — every step the description does not state is an explicit omission.
- *Credentials:* one `.env.example` entry per app named.

**Wrap contract (wrap actions, any paradigm)** — extract only how to call the workflow and what must be approved:

- *How to start it:* a Webhook trigger's path → a `<NAME>_WEBHOOK_URL` entry in `.env.example` and the input shape it expects. If the workflow has no webhook trigger, record the named prerequisite `"<workflow>" has no webhook trigger — its owner adds one in the workflow tool` in the coverage matrix and the report; never edit the source to add it.
- *What the person can be shown:* read the workflow's order of steps. If it produces a draft and then sends or writes in the same run, **nothing can be previewed** — say so in the skill and the report. The approval then covers starting the run, and shows what is known beforehand: which workflow, which inputs, who receives the result and roughly how many. Add the prerequisite `split "<workflow>" so the draft comes back before the send` for its owner; until then the approval is a start gate, never described as a preview.
- *What needs a yes:* every costly write the analysis listed in `evidence` / `risks` (email, CRM, payments, public posts, SMS) → the approval step's wording: what will be sent or changed, to whom, how many.
- *What to read back:* the workflow's response or the record it writes → what the agent reports and logs after the run.
- *One skill:* `/run-<workflow>` — gather the inputs, show the person what is about to happen, wait for approval, call the webhook, read the result, record it. Locally the agent asks in the chat. On Trinity, mark the skill "requires approval" in the agent's Skills tab; the platform then holds the run until the named role approves, and that **replaces** the chat question — one approval per run, never two. A scheduled or unattended run without that gate does not call the workflow: it stops and reports that it is waiting for a person.
- *Webhook prerequisite, in full:* the trigger must be added, set to answer when the workflow finishes (so there is a result to read), the workflow activated, and the webhook protected with a header secret — list all four for the owner.

**Named validation errors:** when a source artifact resists extraction, record an error naming the artifact and the reason — e.g. `n8n node "HTTP Request 3" (workflow "enricher") has no discoverable purpose — needs operator input` — in the analysis skill's error-table style. The capability goes into the coverage matrix as an **explicit omission**; the agent's migration continues with what did extract.

**Capability coverage matrix** — built per converted agent, from the union of the report's I/O contracts, gap list, and everything 4b discovered:

```
| Source capability | Evidence | Target skill | Status |
|-------------------|----------|--------------|--------|
| Enrich new leads via Clearbit | n8n path: Webhook → HTTP → Sheets | /enrich-lead | ported |
| Nightly digest email | Cron node "Daily 7am" | /send-digest + schedule rec | ported |
| <unclear node> | node "HTTP Request 3" | — | OMITTED: no discoverable purpose |
```

Every source capability maps to a named target skill or a listed omission — semantic fidelity, not file presence. **No silent capability loss.**

### 4c: Compose the fixes

Work through the copy's items from the work order — its gap list, quick wins, and the `upgrade_paths` entries targeting this agent:

- Structure and content gaps → **Invoke `/create-agent:adjust`** on the copy (it runs the review first and applies findings — do not pre-empt it with manual fixes it would make anyway).
- Each extracted skill candidate (4b) → **Invoke `/agent-dev:create-playbook`** in the copy. This is the one place domain skills are written: when `/create-agent:custom` offers to generate starter skills during the scaffold in 4a, decline — otherwise the same capability is written twice. The upkeep skills the scaffold always adds (onboarding, dashboard and the like) are fine and are not counted as the agent's capabilities.
- Composed skills bring steps of their own — a GitHub repository, a deploy, a Trinity ask. Inside this loop decline all of them: repositories and deploys belong to Step 8, behind its gate.
- If a skill file cannot be written (the session refuses writes under `.claude/`), do not route around the refusal with a shell command. Stage the files in `<target>/<name>/pending-skills/`, give the agent the status `blocked`, and put the two commands that install them in the report.
- `upgrade_paths` entries naming this agent → invoke the named skill (`/agent-dev:add-memory` with the recommended kind, etc.).

### 4d: Verify — the review gate and re-score

**Invoke `/create-agent:review`** on the copy. Read its scorecard and findings:

- Any **MISSING** or **BROKEN** area, or any **High-severity** finding → **Invoke `/create-agent:adjust`** to apply the findings, then re-review. Maximum **3** adjust→review rounds; if findings persist after that, stop looping — the remaining findings are named in the report and the agent is **not** counted as migrated.
- Review clean → the agent's migration gate is met pending the fleet re-score (Step 6).

**Per-agent status vocabulary** (the report uses exactly these):

| Status | Meaning |
|--------|---------|
| `migrated` | Uplift or rebuild: review gate passed AND re-scored build quality ≥ 60 (Functional). Copies also reaching ≥ 80 carry the Well-designed label. |
| `wrapped` | Wrap: the wrapper agent passed the review gate and re-scored ≥ 60, and its one skill names the approval step. A missing webhook trigger is listed as a prerequisite, not a failure. |
| `blocked` | The agent is built but its skill files could not be written into `.claude/skills/`; they are staged in `pending-skills/` with the install commands in the report. Not a quality failure — a permission the operator grants. |
| `left in place` | Keep verdict — nothing was written. The analysis' reason is shown. |
| `incomplete` | Gate not met after 3 rounds, or re-score < 60 — remaining findings named. |
| `failed` | Copy/scaffold/extraction failed — reason named (e.g. source gone, extraction needs operator input on the load-bearing artifact). |
| `skipped` | Operator call at the plan gate — reason recorded. |

The ≥ 60 bar is deliberate: thin source material (a low-confidence verdict, a described automation) often cannot honestly reach Well-designed in one pass, and looping until it fakes 80 would violate the honesty property. The report shows every score; raising the copy from Functional to Well-designed is a listed next action, not a silent loop.

## Step 5: Fleet-Level Wiring

After the per-agent loop, execute the fleet-scoped `upgrade_paths` entries **that are mechanical**:

- Hub designation → **Invoke `/agent-dev:add-orchestrator`** on the migrated hub copy.
- Canon layer (when the work order recommends it) → **Invoke `/agent-dev:add-canon`**.

Entries that require an interactive interview (e.g. `create-agent:custom` for a missing knowledge brain) are **not run autonomously** — they land in the report's next-actions list with the exact command, so the operator runs them with the interview they deserve.

## Step 6: Re-Score

**Invoke `/agent-dev:agent-fleet-analysis`** on the target workspace (its scanner skips `_sources/` and `pending-skills/` by itself; tell it to write its report into `<target>/_rescore/`, which it also skips). Read the fresh JSON: its `maturity_score` per built agent is the **after** number; the original work order holds the **before** (a build-quality score for Claude Code agents, a verdict for everything else). No scoring logic lives in this file — the delta comes from two runs of the same scorer.

## Step 7: Before/After Report + Non-Destructive Proof

Prove the sources untouched, then write the report:

```bash
for SRC in <each source dir from the manifest>; do
  find "$SRC" -newer "$STAMP" -type f | head -5
done
# Empty output for every source = proof. Any hit = report it loudly as a bug in the run.
```

Write `<target>/migration-report-<date>.md`:

```
# Fleet Migration Report — <date>

Work order: <report path> · Target: <target dir>
Sources verified untouched: <yes / VIOLATION — files listed>

## Before / after

| Item | Type | Before | After | Status |
|------|------|--------|-------|--------|
| <name> | claude-code | 45% build quality | 85% build quality | migrated (Well-designed) |
| <name> | n8n | rebuild verdict | agent, 65% build quality | migrated |
| <name> | n8n | wrap verdict | wrapper agent, 70% | wrapped — prerequisite: webhook trigger |
| <name> | zapier (described) | rebuild verdict | agent, 60% | migrated — from description, check against the real Zap |
| <name> | n8n | keep verdict | unchanged | left in place |
| <name> | freeform-coded | rebuild verdict | — | failed: <named reason> |

Built: <N agents> · Wrapped: <N> · Left in place: <N> · Failed or incomplete: <N>

## Left in place — and why
<one line per keep item: the analysis' reason, and anything it said to watch>

## Before the wrapped agents can run
<per wrapped agent: the prerequisite its owner does in the workflow tool, and the approval the skill asks for>

## Capability coverage (converted agents)
<per-agent matrix from 4b — ported rows + every omission>

## Incomplete / failed — what remains
<named findings per agent, verbatim from the last review>

## Next actions
- <interactive upgrade_paths handoffs, exact commands>
- <raise Functional copies to Well-designed — exact gaps>
- Deploy (gated): see below
```

Print the report path and the before/after table inline.

## Step 8: Deploy — the Second Gate

Deployment never runs inside the migration loop. Offer, don't do:

- **Trinity MCP available:** offer `/trinity:onboard` per built agent, or `mcp__trinity__deploy_system` for the whole fleet. Only on explicit approval, and only for agents with status `migrated` or `wrapped`. Items left in place are never part of a deploy offer — they do not run on Trinity and do not need to.
- **No Trinity connection:** print the local handoff instead — each migrated copy is a complete local agent: `cd <target>/<name> && claude`, credentials via its `.env.example`. Trinity is the upgrade, never the gate.

**Give each migrated agent a repo first.** Trinity deploys agents by **cloning their GitHub repository**, and a fleet manifest can only name `template: github:Org/repo` — so the last migration step for each agent is a repo, not a directory:

```bash
cd <target>/<name> && git init -q && git add -A \
  && { git diff --cached --quiet || git commit -qm "Migrated agent"; } \
  && gh repo create <name> --private --source=. --push
```

Then the instance needs to be able to read them: a fine-grained PAT with *Contents: Read* saved as your **Personal GitHub Token (Settings → MCP Keys)** on the Trinity instance, or set by an admin as the instance PAT under **Settings → Integrations** (public repos clone without one). With that in place, `/trinity:onboard` deploys each agent from its repo and `deploy_system` can name the whole fleet by ref — reproducible, and updatable by `git push` afterwards.

Migrated agents that stay repo-less can still deploy from local files, but say what that costs: no reproducible source, no `git push` update path, and they can't be members of a system manifest. Record which agents ended up repo-less in the report.

---

## Error Handling Reference

| Situation | Action |
|-----------|--------|
| No report + no paths given, none found | Named next action (Step 1 table), stop |
| Stale report (sources newer) | Offer refresh; operator decides at the plan gate |
| Source dir listed in report no longer exists | `failed — source directory gone`, continue with the rest |
| Composed skill not installed (e.g. create-agent plugin missing) | Print the exact `/plugin install <name>@abilityai` command, mark affected agents `incomplete`, continue where possible |
| Extraction hits an unreadable/opaque artifact | Named validation error (4b), capability → explicit omission, continue |
| Review gate still failing after 3 rounds | Status `incomplete` with named findings — never loop further, never round up |
| One agent fails mid-loop | Record, continue with the next agent |
| Target dir exists from a prior run | Resume semantics (Step 3) — update in place, never delete |
| Non-destructive proof finds a newer file in a source | Report loudly as a run bug at the top of the report — this is a defect, not a footnote |
| No Trinity connection at deploy time | Local handoff instructions (Step 8) — not a dead end |
