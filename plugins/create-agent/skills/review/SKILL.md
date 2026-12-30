---
name: review-agent
description: Review an existing agent against best practices and report findings — a read-only audit of CLAUDE.md, skills, composition integrity, and Trinity readiness. Produces a prioritized findings report and hands off to /adjust-agent or /adjust-playbook to apply fixes. Makes no changes itself.
argument-hint: "[path to agent] [focus area]"
disable-model-invocation: false
user-invocable: true
allowed-tools: Read, Glob, Grep, Bash, Skill
metadata:
  version: "1.13"
  created: 2026-06-14
  updated: 2026-12-30
  author: Ability.ai
  changelog:
    - "1.13: New check 2l Development Workflow — CLAUDE.md carries the three rules for how the agent changes itself, one record of asks exists (BACKLOG.md or a named tracker, never both), recent commits name an id, nothing in Now is older than a week without a commit, and no path has sat uncommitted for more than a day; read from git, read-only"
    - "1.12: Platform-truth refresh (Trinity dev 7820af282, 1.0.5-rc2) — the Reporting to Trinity check no longer says every user/admin-key session is refused: a user key cannot publish as the agent unless it is an admin's key naming the agent with `agent_name` (ent#1024); the guard the check requires is unchanged"
    - "1.11: Trinity 1.0.0 truth sync (v1.0.0 ef8112ee8) — deprecated operator-queue check no longer says only a person ends an ask: only a person answers one, an agent withdraws its own moot ask with withdraw_ask (ent#901), never with `replaces` as a close-out"
    - "1.10: Token-tier note names the full working-branch condition (Trinity dev ed5904906, ent#705): the repo must also sit under the token's own GitHub account — an organisation-owned or someone else's repo stays pull-only even with a write-capable personal token; the create response's git_mode (pushes, reason) says which"
    - "1.9: Platform-truth refresh (Trinity dev 863240f3, 2026-09-30) — Trinity Readiness stops requiring .claude/settings.json in .gitignore (ent#708: project settings may be committed; flag a committed copy only for /opt/trinity/ hooks or credential keys); new warning for deprecated operator-queue paths (file appends, responded_by, agent-side respond — ent#611/ent#715) and recipient_email/audience_email (ent#606 `to` role); report-guard check matches the #2975 refusal wording; repository check explains the working-branch default vs pull-only by token tier (ent#705)"
    - "1.8: Trinity Readiness gains the declared-metrics checks (Trinity dev 1a1deb2b, the ent#476 metrics merge, 2026-09-22): template.yaml metrics: entries must be well-formed (name charset, six types, status values, cadence 60 s–366 d — finding D-009) and metrics.json must be gone (retired, finding D-010; record_metrics is the only write path)"
    - "1.7: Trinity Readiness (2h) gains two checks — template.yaml declares a plugins: block (trinity#1704; trinity@abilityai is pre-installed since ent#411, so its absence is a warning, not a blocker), and CLAUDE.md's Reporting to Trinity guard covers both tool absence and the `requires an agent-scoped API key` refusal, never retrying"
    - "1.6: Audit checklist adds the .mcp.json.template URL rule from Trinity v0.9.0 — an http/sse server url must resolve to a public address (loopback/private/link-local/CGNAT 100.64/10 refused, trinity-enterprise#394)"
    - "1.5: Playbook-call checks — schedule messages must be one-line `/skill [args]` calls (no prose briefs), and inter-agent hand-offs in CLAUDE.md/skills must be playbook calls, not prose delegation (fleet convention protocols/playbook-call.md, operator direction 2026-08-16)"
    - "1.4: Audit checklist matches the current platform contract — schedule entries key on `name` (there is no `id` field), template.yaml must declare credentials: + credential_setup: (gate T-015, ent#128), .mcp.json.template must keep ${VAR} inside env blocks with an allowlisted command and no hand-written trinity entry, and .gitignore must exclude .claude/settings.json (trinity#2036) and .trinity/*"
    - "1.3: Trinity-readiness check (2h) now audits repository deployability — remote present, tree clean, branch pushed, plus the instance GitHub token note for private repos — because Trinity deploys an agent by cloning its repo; a repo-less agent is reported as deploy-by-upload-only (no reproducible source) with the one-command fix"
    - "1.2: Audit Request Dispatch (new check 2k) — CLAUDE.md carries the SOP routing table: request-phrased rows, every user-invocable skill covered or deliberately internal, routes resolve, playbook-gap fallback with operator-queue escalation and /agent-dev:create-playbook pointer; scorecard + checklist rows added"
    - "1.1: Audit Documentation Coherence — README/ARCHITECTURE/TARGET-ARCHITECTURE present, current/target split intact, docs match skills and subagents"
    - "1.0: Initial version — read-only agent audit that hands off to /adjust-agent"
---

# Review Agent

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `review-agent vX.Y — recent: <summary>`. Then proceed.

Audit an existing agent against best practices and produce a findings report. **Read-only by construction** — this skill has no `Write`/`Edit` tools and changes nothing. It is the *detect-and-report* half of the pair; `/adjust-agent` (agent-level) and `/agent-dev:adjust-playbook` (skill-level) are the *apply* half.

This skill is the single source of truth for the agent audit rubric. `/adjust-agent` invokes this skill to get its findings rather than duplicating the checks.

## When to Use

- "review this agent", "audit my agent", "check best practices"
- Periodic health check on an established agent
- Before deploying or hardening an agent
- To **apply** fixes after reviewing → run `/adjust-agent` or `/agent-dev:adjust-playbook`

---

## Step 1: Locate and Read the Agent

If `$0` (path) provided, use it. Otherwise assume the current working directory.

Verify it's an agent:
```bash
ls CLAUDE.md 2>/dev/null && ls -d .claude/skills 2>/dev/null
```

If `CLAUDE.md` doesn't exist, ask for the correct path.

Read all agent artifacts (a missing one is itself a finding):

1. `CLAUDE.md`
2. `README.md`, `ARCHITECTURE.md`, `TARGET-ARCHITECTURE.md` (a missing one is a Documentation Coherence finding)
3. `template.yaml`
4. `.env.example`
5. `.gitignore`
6. `.mcp.json.template` or `.mcp.json`
7. All `SKILL.md` files: `find .claude/skills -name "SKILL.md" 2>/dev/null`
8. Any subagents: `ls .claude/agents/*.md 2>/dev/null`
9. Top-level listing: `ls -la`

If `$ARGUMENTS` names a focus area (e.g. "composition", "schedules", "trinity"), audit only that area; otherwise run the full audit.

---

## Step 2: Audit

Evaluate each area and assign a status:

- **PASS** — meets best practice, no change needed
- **IMPROVE** — present but incomplete
- **MISSING** — not present at all

Detect and classify only — do **not** draft fixes (that's `/adjust-agent`'s job).

### 2a. Identity
- `## Identity` section with the agent name in bold
- One-sentence purpose statement
- 2-3 paragraph description: what it does, who it serves, approach
- Repository URL (if a git remote exists)

### 2b. Core Capabilities
- `## Core Capabilities` (or equivalent) section
- Each capability links to a skill (`/skill-name`)
- Descriptions explain *when* to use, not just *what*
- Cross-reference: every skill in `.claude/skills/` is listed, and every listed skill exists

### 2c. Artifact Dependency Graph
- `## Artifact Dependency Graph` section
- `artifacts:` block with `mode` (prescriptive/descriptive) and `direction` (source/target)
- `sources` declared for target artifacts
- `sync_skills:` mapping skills to source→target edges

### 2d. Recommended Schedules
- A `schedules:` block in `template.yaml` (the design source of truth)
- Each entry has `name`, `cron`, `message` (optionally `timezone`, `purpose`, `enabled`) — `name` is the identity key Trinity dedups on; there is **no** `id` field, and a stray `id:` is silently ignored
- Only automatable tasks listed (not interactive ones), with sensible cadences
- `enabled: false` by default; a `## Recommended Schedules` table in CLAUDE.md renders the block
- Every `message` is a **one-line playbook call** — `/skill [args]`, ≤120 chars, no prose briefing or restated policy — and names a skill that exists (fleet convention `protocols/playbook-call.md` / `schedule-contract.md`; a prose message is unversioned process the platform cannot measure)

### 2e. Guidelines
- `## Guidelines` section with 2-4 domain-specific, actionable rules (not generic advice)

### 2f. Skill Quality
For each `SKILL.md`:
- YAML frontmatter with `name`, `description`, `allowed-tools`, `user-invocable`
- `allowed-tools` is comma-separated (not a YAML array)
- Tools match what the skill actually needs (no over-permissioning)
- Clear, specific step-by-step instructions
- `metadata.version` present

### 2g. Composition Integrity

A cross-skill graph check — the part a per-file audit can't do. First build the call graph: which skills invoke which.

```bash
# Candidate invocations across all skills (review each by hand — see the two traps below)
grep -rnE "Invoke \`/|^Skill: " .claude/skills/*/SKILL.md 2>/dev/null
```

**Two false-positive traps — exclude these before reporting** (see [Composing skills](../../../agent-dev/README.md#composing-skills-hierarchical-playbooks)):

- **Install ≠ compose.** An `add-*`/scaffold skill that `cp`s skill files into a target agent is *installing* deliverables, not composing — not a finding.
- **Example ≠ invocation.** An `` Invoke `/x` `` inside a code fence, in a skill whose job is to *generate* skill text, is documentation, not a call — not a finding.

Real findings:
- **Missing tool** — a skill that *executes* `` Invoke `/child` `` but lacks `Skill` in `allowed-tools` (the call can't run).
- **Broken target** — an invoke target that doesn't resolve to an existing skill (typo / missing child).
- **Cycle** — A invokes B invokes A (the harness won't re-enter a running skill).
- **Autonomy violation** — an `automation: autonomous` skill that invokes a `gated`/`manual` child (transitive autonomy — the heartbeat would hang).
- **Frozen pin** *(informational)* — a parent pins `/child-vN` while an unversioned `/child` exists, so it won't receive the child's fixes.
- **Inlined logic** *(candidate)* — a step that paraphrases or reimplements another skill's behavior instead of invoking it.

### 2h. Trinity Readiness
- `template.yaml` with `name`, `display_name`, `description`, `avatar_prompt`, and a `credentials:` block naming every `${VAR}` used in `.mcp.json.template` (gate T-015), each enriched by a `credential_setup:` entry (ent#128)
- `template.yaml` declares `plugins:` (`marketplaces:` + `installed:`, trinity#1704) mirroring CLAUDE.md's Installed Plugins — Trinity re-installs them headlessly on every boot; `trinity@abilityai` is pre-installed in the agent base image since ent#411, so its absence is a warning, not a blocker
- If `template.yaml` declares `metrics:`, every entry is well-formed — `name` matches `^[a-z][a-z0-9_]{0,63}$` and is unique, `type` is one of counter/gauge/percentage/status/duration/bytes, a `status` metric lists `values`, `cadence` is `<n>(s|m|h|d|w)` or an ISO 8601 duration between 60 s and 366 d — a malformed entry is silently dropped from the registry and reported as compatibility finding **D-009** (trinity-enterprise#477); and no `metrics.json` exists in the workspace — the file is retired, nothing reads it, and its presence is finding **D-010** (trinity-enterprise#479): numbers enter Trinity only via `record_metrics`
- CLAUDE.md's **Reporting to Trinity** section guards `mcp__trinity__report` on both tool absence and the refusal for a key that `requires a key that carries an agent identity` (a user-key session cannot publish as the agent unless it is an admin's key naming the agent with `agent_name`; the older `requires an agent-scoped API key` wording is gone since trinity#2975) and never retries; a report meant for the person the agent serves names the role with `to` (`primary`/`approver`/`viewer`/`operator`) — `audience_email` is deprecated (ent#606), a **warning**
- `.env.example` documenting required variables
- `.mcp.json.template` declaring the agent's **own** MCP servers, with `${VAR}` placeholders **inside `env` blocks only** (a placeholder in `command`/`url`/`args` makes Trinity withhold the whole server at startup) an allowlisted literal `command`, and — for `http`/`sse` servers — a `url` that resolves to a public address (loopback/private/link-local/CGNAT `100.64/10` are refused with 400, trinity-enterprise#394) — never a hand-written `trinity` entry, which the platform overwrites
- `.gitignore` excluding `.env`, `.env.*`, `.mcp.json`, `credentials.json`, `*.pem`, `*.key`, `.claude/projects/`, `.claude/todos/`, `.claude/plugins/`, and `.trinity/*` with the authored hooks negated. `.claude/settings.json` is **not** required to be ignored — it is the agent's project settings and may be committed (ent#708); a *committed* copy is a finding only when it registers `/opt/trinity/` hook paths or carries a credential-bearing key (`env`, `apiKeyHelper`, `awsAuthRefresh`, `awsCredentialExport`, `gcpAuthRefresh`, `otelHeadersHelper`)
- Deprecated operator-queue paths — a skill or CLAUDE.md that appends to `~/.trinity/operator-queue.json`, reads `responded_by` from it, or calls `respond_to_operator_queue` itself is a **warning**: agents raise asks with `mcp__trinity__ask_operator` and read the outcome with `get_my_ask` (ent#611; the file is a two-release fallback; only a person answers an ask — the agent ends its own moot ask with `withdraw_ask`, never with `replaces` as a close-out); likewise `send_message` with `recipient_email` instead of the `to` role
- **Deployable from its repository** — Trinity deploys an agent by cloning its GitHub repo, so this is the difference between a reproducible deployment and an upload:
  - a `git remote` exists (`git remote get-url origin`)
  - the working tree is clean and the branch is pushed — anything uncommitted or unpushed simply won't exist on the deployed agent
  - note the token tier: with the owner's **own** GitHub token holding *Contents: Read and write* on the repo, and the repo under that same GitHub account, Trinity creates the agent on a working branch it alone writes (`trinity/<agent>/<id>`) with auto-sync on (ent#705); a read-only or instance-wide token, or a repo owned by an organisation or someone else, yields a pull-only agent whose work never reaches git (the create response's `git_mode.reason` says why) (a private repo needs at least *Contents: Read* to clone)
  - no remote → finding: *deploys by upload only; no reproducible source*. Not a blocker (the local-file path works), but the fix is one command: `gh repo create <name> --private --source=. --push`

### 2i. Project Hygiene
- Git initialized
- No committed secrets
- Skill directory naming convention (lowercase-with-hyphens)

### 2j. Documentation Coherence
The agent should keep an honest current→target picture and a human-facing overview.
- `README.md` present — human-facing capabilities overview, and its skill/capability list matches the actual skills
- `ARCHITECTURE.md` present — describes *current* state; components it names (skills, subagents, data, schedules) actually exist on disk, and nothing real is undocumented
- `TARGET-ARCHITECTURE.md` present — describes *target* state; the current/target split is intact (no item described as shipped/live in `ARCHITECTURE.md` is still listed as "planned" in the target doc)

### 2k. Request Dispatch

The agent's SOP for incoming requests — from the user, other agents, or the operator queue.

- `## Request Dispatch` section in CLAUDE.md with a request-routing table
- Rows are phrased as *requests* (what gets asked), not restated skill names, and every route resolves to an existing skill
- Every user-invocable skill in `.claude/skills/` has a dispatch row, or is deliberately internal (e.g. a vendored helper composed by another skill)
- A **playbook-gap fallback** is present: unmatched task requests are handled if safe and flagged — to the user interactively, or as a `playbook-gap-<slug>` operator-queue item when headless on Trinity — with a pointer to `/agent-dev:create-playbook`
- Cross-reference: the dispatch table and Core Capabilities agree (no skill listed in one but missing from the other)
- Inter-agent hand-offs are **playbook calls**: any place CLAUDE.md or a skill tells the agent to brief, instruct, or delegate to another agent in prose is a finding — it should call that agent's playbook by name (`/playbook [args]`) and expect the same in return (`protocols/playbook-call.md`)

### 2l. Development Workflow
How the agent changes itself: asked, built and used right away, improved in rounds, every round committed, released on the owner's word. Read from git; change nothing.
- CLAUDE.md's Development Workflow section carries the three rules (every ask is a line, every commit names its line, release is the owner's). Missing → MISSING.
- **One record of asks.** `BACKLOG.md` with Now / Next / Done, or a tracker CLAUDE.md names (a Trinity project, GitHub Issues). Neither → MISSING. Both → IMPROVE (one record, never two: the file goes).
- **Commits name an id.** Of the last 20 commits (`git log -20 --format=%s`), count those whose message starts with an id (`B-014:`, `T-014:`, `#14`). Under half → IMPROVE, with the count. An agent with fewer than 5 commits is not judged.
- **Nothing in Now has gone quiet.** For each id under *Now*, `git log -1 --format=%cr --grep <id>`; no commit for more than a week → IMPROVE (move it to Next, or finish it).
- **Nothing sits uncommitted.** `git status --porcelain`; for each listed path older than a day by its modification time → IMPROVE, with the count and the oldest path. Ignored paths do not count.
- The session-end check exists and is wired (`.claude/hooks/dev-workflow-check.sh`, a `Stop` hook in `.claude/settings.json`). Missing → IMPROVE, never a blocker: the rules hold without it, less reliably.
- The dependency graph registers these docs with correct `mode`/`direction` (README + ARCHITECTURE descriptive targets; TARGET-ARCHITECTURE prescriptive source)
- A `/reconcile-docs` skill exists to maintain this coherence (and ideally is scheduled)

This is the *detect* counterpart to a generated agent's own `/reconcile-docs` — the agent self-checks; this audit verifies the machinery is present and the docs aren't already drifting.

---

## Step 3: Report

Produce a findings report — **no edits, no AskUserQuestion to apply anything**. Order findings highest- to lowest-impact: structural gaps → completeness → quality → polish.

```
## Agent Review: [name]

**Path**: [path]
**Skills**: [count]
**Overall**: [healthy / needs work / incomplete]

### Findings

| # | Area | Status | Finding | Severity |
|---|------|--------|---------|----------|
| 1 | Composition | BROKEN | pipeline-tick invokes /foo, which doesn't exist | High |
| 2 | Identity | IMPROVE | Purpose statement missing | Medium |
| … | | | | |

### Scorecard

| Area | Status |
|------|--------|
| Identity | [PASS/IMPROVE/MISSING] |
| Capabilities | … |
| Dependency Graph | … |
| Schedules | … |
| Guidelines | … |
| Skill Quality | … |
| Composition Integrity | … |
| Documentation Coherence | … |
| Request Dispatch | … |
| Trinity Ready | … |
| Hygiene | … |
| Development Workflow | … |

### Apply fixes

This review changed nothing. To act on it:
- **Agent-level** (identity, graph, schedules, Trinity files): `/adjust-agent [path]`
- **Skill-level** (a specific SKILL.md — steps, permissions, composition): `/agent-dev:adjust-playbook [skill-name]`
```

---

## Audit Checklist Reference

| # | Area | Check | Priority |
|---|------|-------|----------|
| 1 | Identity | Named, purposeful, audience-aware | High |
| 2 | Capabilities | Listed, linked to skills, when-to-use | High |
| 3 | Dependency Graph | Artifacts declared, directions set, skills mapped | Medium |
| 4 | Schedules | Automatable skills scheduled with cadences; every message is a one-line playbook call | Medium |
| 5 | Guidelines | 2-4 domain-specific actionable rules | Medium |
| 6 | Skill Docs | CLAUDE.md ↔ .claude/skills/ in sync | High |
| 7 | Skill Quality | Frontmatter valid, permissions minimal, steps clear | High |
| 8 | Composition Integrity | Invocations resolve, no cycles, autonomy transitive, Skill tool present | High |
| 9 | Documentation Coherence | README/ARCHITECTURE/TARGET-ARCHITECTURE present, current/target split intact, docs match skills & subagents, /reconcile-docs exists | Medium |
| 10 | Request Dispatch | SOP routing table in CLAUDE.md — request-phrased rows, routes resolve, all user-invocable skills covered, playbook-gap fallback | Medium |
| 11 | Trinity Ready | template.yaml, .env.example, .gitignore, .mcp template | Low |
| 12 | Hygiene | Git init, no secrets, naming convention | Low |
| 13 | Development Workflow | Three rules in CLAUDE.md, one record of asks, commits name an id, nothing uncommitted for over a day | Medium |

---

## Related Skills

| Skill | Purpose |
|-------|---------|
| [/adjust-agent](../adjust/) | Apply the fixes this review surfaces (agent-level) |
| [/agent-dev:adjust-playbook](../../../agent-dev/skills/adjust-playbook/) | Apply fixes to a single skill |
| [/create-agent](../create/) | Scaffold a new agent from scratch |
