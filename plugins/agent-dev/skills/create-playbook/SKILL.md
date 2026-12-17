---
name: create-playbook
description: Create a new skill or playbook. Guides through requirements gathering and generates the appropriate template based on complexity.
disable-model-invocation: false
user-invocable: true
argument-hint: "[skill-name]"
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion
metadata:
  version: "2.24"
  created: 2025-02-10
  updated: 2026-11-15
  author: Ability.ai
  changelog:
    - "2.24: Trinity 1.1.0 truth sync — a skill for a Trinity agent never relies on a shell line that runs while the skill loads (Claude Code agents run none from 1.1.0): write the command as a step; an alert replaces only the same condition; standing work is refused in a visitor's or shared person's turn"
    - "2.23.1: The `shell` field note spells the dynamic-context syntax out in words. Written literally, it put an exclamation mark directly before a backtick, and OpenCode ran the text from there to the next backtick as a shell command when the skill loaded (library validator rule shell-line)."
    - "2.23: Platform-truth sync (Trinity dev 7820af28, 1.0.5-rc2; worded to hold on v1.0.0 too) — waking on an ask's ending is on by default on newer builds (read wakes_on_ending on the receipt); skill_not_granted also fires on a bare /name mention — re-send once without the slash"
    - "2.22: Trinity 1.0.0 truth sync (v1.0.0 ef8112ee8) — `withdraw_ask` (ent#901): an agent ends its own pending ask that went moot with a one-line reason (≤500 chars), never with `replaces`; `409 ask_ended` = the person answered first and the answer stands. The playbook-gap close-out withdraws the gap ask itself once the skill exists (it no longer says only a person ends an ask — only answering is person-only), and the Human-Gate Rule + gated template carry the moot case. Peer calls (ent#662): a permission edge covers the playbooks a target declares in its own repo; a library-assigned one needs a per-skill admin grant, else `refused` / `skill_not_granted` — terminal, nothing ran"
    - "2.21: Platform-truth refresh (Trinity dev 6434ff935, 1.0.0-rc1) — Human-Gate Rule: request_id is keyed to the decision, not the execution id (a scheduled re-run has a new one and did not replay); repeating a pending approval's proposal is refused 409 already_pending, changed facts go through `replaces`, and 409 replaces_ended means the person answered first (trinity#3247). Gated template carries the same wording"
    - "2.20: Platform-truth refresh (Trinity dev ed5904906, 1.0.0-aws.2) — Human-Gate Rule: an answer of (something else) approves none of the options, dismissed is a fourth ending, and asks are atomic (one decision, title ≤120, ≤5 options of ≤60 chars) — the gated template says the same; the chain-depth rule names all five refusing tools, and a dispatch answered pending_approval / refused ran nothing — never retry, always dispatch as /<skill>"
    - "2.19: Controlled self-improvement replaces the free-edit checklist — opting in now asks for the counterweight (a mission written as a tension), the locked constraints, and 3–5 fixed scenarios; the generated contract is propose-only (a run logs standing metrics incl. the counterweight, writes hypotheses with a check-back, and never applies its own proposal), a later run or /adjust-playbook --review-proposals applies under rate limits after a conflict check + scenario replay, and edits whose metric did not move are reverted. Locks go by kind of rule (purpose, stop rules, write scope), not by list. Autonomous checklist gains the propose-only line (principles from Cornelius on the incubation-loop drift, 2026-09-30)"
    - "2.18: Platform-truth refresh (Trinity dev 863240f3) — human gates go through the native ask: raise with `ask_operator`, read the outcome with `get_my_ask`; only a person ends an ask (ent#611, ent#715 — `respond_to_operator_queue` refuses agent keys, so the playbook-gap flag is no longer self-resolved). Reporting Rule: `to` role addressing (ent#606 — omit for operator-only, `audience_email` deprecated). Report guard matches the new refusal `requires a key that carries an agent identity` (#2975). Chain-depth refusals are terminal (#2806)."
    - "2.17: Platform-truth refresh (Trinity dev 9ac2ceae, 0.9.5-rc2) — Long-Running-Task Rule: the in-turn monitor path does not exist inside a deployed agent (Monitor/TaskOutput/ScheduleWakeup/Cron*/Workflow/SendMessage/ListAgents/PushNotification/RemoteTrigger are platform-denied, #2468/#2454); a success row prefixed `> ⚠️ Background work lost` is a defect (#2467 turn_integrity); a cut-off run now records `Task execution aborted after …` (code NETWORK), not `timed out` (#2752). autonomous-template display_hint list gains json"
    - "2.16: Platform-truth refresh (Trinity v0.9.0, tag 93d7ce7c) — Long-Running-Task Rule: turn-end kills background BASH jobs/monitors, but since trinity#2127 a headless run waits for background subagents/forks (bounded by the execution timeout + 300s idle-finalize, rebuilt base image); Foreground-Fork Rule keeps `background: false` as the contract for the right reason (deterministic on every image, mandatory pre-0.9). Reporting Rule guard now also swallows the `requires an agent-scoped API key` refusal — a user/admin-key session sees the tool but cannot report (mcp-server reports.ts)"
    - "2.15: Add the Playbook-Call Rule to Design Constraints + a validation-checklist line — a playbook is the unit of inter-agent work (fleet convention protocols/playbook-call.md, operator direction 2026-08-16): anything another agent, schedule, orchestrator, or pipeline stage may call must run from a single `/name [args]` line, declare its inputs in argument-hint (`--run <id>` when part of a larger run), and when called by another agent run only itself and change state only through its own writes and gates. The SKILL.md is the contract — no I/O schema"
    - "2.14: Platform-truth refresh (Trinity dev 88a4e2f7) — corrected the flat falsehood that Trinity never reads template.yaml schedules: at creation; since ent#89 it DOES, but entries land disabled unless they declare a literal YAML true, cap at 20, dedup by name, and are never re-applied on recreate, and firing additionally needs the agent's autonomy gate (OFF on every new agent). Reporting Rule updated to the shipped report lifecycle: payload is an object capped at 5 MiB (not 256 KB), display_hint gains `json` and is no longer cosmetic (the customer-facing Workspace renders through it), and list_reports/get_report are taught as read-before-write so a scheduled series resumes instead of duplicating"
    - "2.13: Trinity-first docs refresh (verified vs Claude Code 2.1.220) — ship the five tier templates as bundled supporting files (Step 6 pointed at a nonexistent templates/ dir; now ${CLAUDE_SKILL_DIR}/templates/); reframe the frontmatter reference as engine fields vs Trinity platform fields (add disallowed-tools, background:, ${CLAUDE_PROJECT_DIR}, allowed-tools grant semantics + accepted formats, name≡directory note; requires:/automation:/schedule: documented as platform contract, not caveat); replace the Routines advisory with the Trinity scheduling path (schedule: → template.yaml → create_agent_schedule; message invokes by slash name; timeout ≤ agent cap); add the Scheduled-Invocation Rule (scheduled playbooks keep disable-model-invocation: false, schedule messages use the slash name) and the Foreground-Fork Rule (headless-bound context: fork must set background: false — forks run in background by default since 2.1.218 and are reaped at turn-end) with matching validation-checklist lines; official supporting-file names in Step 4b; description/name coaching in Step 2"
    - "2.12: Add the Library-Grade Rule to Design Constraints + Step 5b library-target question — a skill destined for a shared skills library declares a requires: frontmatter contract (env keys, packages, binaries), references credentials only as named env vars (never .env reads, no interactive auth, materialize-from-env when a tool demands a credential file), fails with named missing-key errors, and passes a deterministic env-coherence + secret-scan check before contribution"
    - "2.11: New Step 9 registers the created skill in the agent's CLAUDE.md — Core Capabilities row + request-phrased Request Dispatch row when the table exists, and resolves the playbook-gap operator-queue item (playbook-gap-<slug>) the skill was created to close"
    - "2.10: Correct the stall-watchdog facts in the Long-Running-Task Rule — since trinity#1369 the no-output watchdog is 1800s (not 300s) and watches mcp__* tools only (Bash is unwatched, piping doesn't 're-arm' anything); add set_reminder as the Trinity-side way to verify a decoupled job's artifact without waiting for the next cron"
    - "2.9: Add the Reporting Rule to Design Constraints + a validation-checklist line — a skill that yields a surfaceable result (summary, batch, metrics) ends with a guarded mcp__trinity__report step (namespaced report_type, a display_hint, JSON payload) so scheduled/headless runs leave a visible record on the Trinity Reports tab; guarded to skip silently off-Trinity (reporting is an upgrade, never a gate)"
    - "2.8: Add the Long-Running-Task Rule to Design Constraints + a validation-checklist line — a headless/scheduled run is one agent turn and CANNOT host a >~10-min job (the harness auto-backgrounds it past the ~10-min sync Bash ceiling, active waiting is blocked, and ending the turn reaps every background task/monitor). Such work must be decoupled to an OS-level cron/systemd/sidecar + done-marker; the run only triggers and verifies the artifact moved. In-turn oversight is an interactive-only affordance, not a headless one"
    - "2.7: Generated skills now include the what's-new banner + a seed changelog; documented the required changelog + banner convention for every tier"
    - "2.6: Add the Composition Rule — playbooks invoke child skills by name (compose, don't copy); reuse-check step, Composes section, transitive autonomous check"
    - "2.5: Add when_to_use/arguments/shell/effort/substitution-vars to frontmatter; fix hot-reload advice; add supporting-files step; add Routines note"
    - "2.4: Add Single-Task Rule — scheduled skills must be scoped to one task type per invocation"
    - "2.3: Note project-specific vs official frontmatter; list newer official fields (model, context, paths, hooks) for Tier 3"
    - "2.2: Add No-Gates Rule — autonomous playbooks cannot have approval gates (breaks execution)"
    - "2.1: Add 45-minute rule to Design Constraints — autonomous playbooks must complete within this limit"
---

# Create Playbook

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `create-playbook vX.Y — recent: <summary>`. Then proceed.

Create a new skill. Determines the right complexity tier and generates from the appropriate template.

> For concepts and patterns, see the [README](../../README.md).
> Tier templates are bundled with this skill in [templates/](templates/) — reference them at runtime via `${CLAUDE_SKILL_DIR}/templates/`.

---

## Workflow

### Step 1: Check for Existing Skills

```bash
ls -d .claude/skills/*/ 2>/dev/null | head -10
ls -d ~/.claude/skills/*/ 2>/dev/null | head -10
```

If similar skill exists, ask: update it, create variant, or proceed with new?

### Step 2: Gather Core Requirements

Ask or extract from context:

1. **Name**: lowercase-with-hyphens, descriptive. For project/personal skills the **directory name is the command** (`name:` is display-only); for plugin skills `name:` sets the command segment — keep name and directory identical so they never drift.
2. **Purpose** → the `description:` field: third person, *what it does + when to use it*, key use case first — the skill listing truncates `description` + `when_to_use` at 1,536 characters.
3. **Tools needed**: Which tools will it use?

### Step 3: Determine Complexity Tier

Ask these questions to classify:

**Q1: Does this skill read or write any files, APIs, or external state?**
- NO → **Tier 1: Simple Skill** (skip to Step 4)
- YES → Continue to Q2

**Q2: Will this run unattended, on a schedule, or need reliability guarantees?**
- NO → **Tier 2: Stateful Skill** (skip to Step 4)
- YES → Continue to Q3

**Q3: What automation level?**
- Safe to run completely unattended, **no approval needed at any point** → `autonomous`
- Needs human approval at checkpoints → `gated`
- Human monitors entire execution → `manual`

⚠️ **Critical**: If user says "autonomous" but also mentions approval/review steps, clarify:
> "Autonomous playbooks cannot have approval gates — they run unattended and would hang waiting for approval that never comes. Should this be `gated` instead?"

→ **Tier 3: Full Playbook**

### Step 4: Gather Tier-Specific Requirements

**For Tier 1 (Simple Skill):**
- Process steps (what does it do?)
- Outputs (what does it produce?)

**For Tier 2 (Stateful Skill):**
- State dependencies (what files/APIs does it read/write?)
- Process steps
- Outputs

**For Tier 3 (Full Playbook):**
- State dependencies
- Automation level (autonomous/gated/manual)
- Schedule (if autonomous or gated): cron expression
- Process steps
- Approval gates (if gated): where? ⚠️ **Not allowed for autonomous — see No-Gates Rule**
- Prerequisites

### Step 4b: Supporting Files

Ask: Does this skill need supporting files (templates, example outputs, helper scripts)?

- If YES: plan supporting files alongside SKILL.md using the official names — `reference.md` (detailed docs), `examples.md` (usage examples), `scripts/` (executables), `templates/` (files to fill in) — each referenced from SKILL.md so Claude knows when to load them (they load only when referenced, never automatically). Point at bundled scripts via `${CLAUDE_SKILL_DIR}`. Keep SKILL.md under 500 lines — move large reference material to separate files.
- If NO: proceed.

### Step 4c: Self-Improvement Option

Ask the user:

> **Should this skill be self-improving?**
>
> A self-improving skill watches its own runs and refines *how* it works. It never changes *what it is for* or *when it must stop*. It doesn't edit itself freely: runs write **proposals**, and a later run (or `/adjust-playbook --review-proposals`) applies them under rate limits, after a conflict check and a replay of fixed scenarios.

If NO: proceed. If YES, gather the contract. **Every answer lands in the generated skill**; none of these questions is optional:

1. **Counterweight (the mission as a tension).** "What does this skill optimize for, and what must it *also* achieve, by when, measurably?" Push for a number, for example "rigorous AND reaches a verdict within 6 runs". A skill that improves itself against one value drifts to that value's extreme. Without a counterweight, "more careful" always reads as "better". → `## Mission 🔒`
2. **Constraints.** "When must it stop or conclude? What may it write, and what must it never touch?" → `## Constraints 🔒`
3. **Scenarios.** Draft 3–5 *given → expect* cases from answers 1–2 and confirm them with the user. Include at least one case that tests the counterweight (e.g. "no signal by run 6 → calls it noise") and one that tests a stop rule. → `## Scenarios 🔒`
4. **Pace (offer the defaults).** At least **3 runs** of evidence between edits to the same step, at most **2 applied edits per week**, and a check-back **3 runs** after an edit is applied.

Then append the Controlled Self-Improvement contract (Appendix) to the generated skill and seed the `self-improvement.md` ledger next to it.

### Step 4d: Deep Reasoning

If this skill involves complex multi-step logic or architectural decisions, add `ultrathink` anywhere in the skill body to request deeper reasoning when it runs.

### Step 4e: Reuse Check (Composition)

Does any planned step duplicate work an existing skill already does? If so, **invoke that skill instead of reimplementing it** — ``Invoke `/child-skill` `` (namespace cross-plugin calls: ``/plugin:child-skill ``). Then:

- Add `Skill` to `allowed-tools`.
- List each child under a `## Composes` section so the dependency is greppable.
- Call the **unversioned** name to ride the latest version (so child fixes propagate automatically); pin `/child-vN` only to freeze against a child's breaking changes.

See **The Composition Rule** in Design Constraints. Never call another skill's `scripts/`/`reference.md`/templates directly — go through the skill entry point.

### Step 5: Determine Location

| Scope | Location | Use When |
|-------|----------|----------|
| Personal | `~/.claude/skills/[name]/` | Only you use it |
| Project | `.claude/skills/[name]/` | Team shares it |
| Plugin | `plugins/[plugin]/skills/[name]/` | Distribute widely |

Default to project scope unless specified.

### Step 5b: Library Target?

Ask: **Is this skill destined for a shared skills library** — a catalog repo distributed to many agents — rather than just this agent?

- If YES: apply **The Library-Grade Rule** (Design Constraints) during generation — the `requires:` frontmatter block, env-var-only credentials, named missing-key errors, no host-specific assumptions — and run its deterministic check before finishing.
- If NO (default): proceed as agent-local.

### Step 6: Generate Skill

Read the appropriate template (bundled with this skill) and fill in the gathered requirements:

| Tier | Template |
|------|----------|
| 1 | `${CLAUDE_SKILL_DIR}/templates/simple-skill.md` |
| 2 | `${CLAUDE_SKILL_DIR}/templates/stateful-skill.md` |
| 3 (autonomous) | `${CLAUDE_SKILL_DIR}/templates/autonomous-template.md` |
| 3 (gated) | `${CLAUDE_SKILL_DIR}/templates/gated-template.md` |
| 3 (manual) | `${CLAUDE_SKILL_DIR}/templates/manual-template.md` |

Replace every `[bracketed]` placeholder; drop optional sections (e.g. `## Composes`) that don't apply.

### Step 7: Confirm and Create

Present summary before creating:

```
## New Skill: [name]

**Tier**: [1/2/3] ([Simple/Stateful/Full Playbook])
**Automation**: [autonomous/gated/manual/n/a]
**Location**: [path]
**Self-Improving**: [no / yes — mission: <primary> AND <counterweight>; [N] scenarios]
**Library-Grade**: [yes/no]

**State Dependencies**: [list or "none"]
**Process**: [N] steps
**Approval Gates**: [count or "none"]

Create this skill?
```

After confirmation:
1. Create directory: `mkdir -p [path]`
2. Write SKILL.md
3. Verify creation

### Step 8: Verify

```bash
cat [path]/SKILL.md | head -20
```

Edits to existing skill files hot-reload without restart. A restart is only needed if the top-level skills directory (`~/.claude/skills/` or `.claude/skills/`) didn't exist before this session. Plugin-hosted skills refresh with `/reload-plugins`.

### Step 9: Register in the Agent's CLAUDE.md

If the agent's CLAUDE.md lists capabilities, register the new skill so it's discoverable and dispatchable:

1. Add a row to `## Core Capabilities` (skill + purpose).
2. If a `## Request Dispatch` table exists, add a row phrased as the *incoming request* that should route to this skill — what gets asked, not the skill name restated.
3. If this skill was created to close a flagged **playbook gap**, close the loop: on Trinity, read the gap ask back with `mcp__trinity__get_my_ask(request_id)` and if it is still `pending`, the skill now exists, so the ask is moot — end it yourself with `mcp__trinity__withdraw_ask(request_id, reason: "Closed by /<new-skill>")` (ent#901); `409 ask_ended` means the person answered first, so the answer stands — read it. Only *answering* is person-only (`respond_to_operator_queue` refuses an agent's key with `403 person_required`). Tell the operator the new skill's name either way.

Skip silently when CLAUDE.md has no such sections, or for internal helper skills not meant for direct dispatch.

---

## Quick Reference

**Tier 1 - Simple Skill:**
```yaml
---
name: skill-name
description: What it does
allowed-tools: [tools]
user-invocable: true
metadata:
  version: "1.0"
  author: Ability.ai
  changelog:
    - "1.0: Initial version — <one-line summary>"
---
# Skill Name

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `skill-name vX.Y — recent: <summary>`. Then proceed.

## Purpose
## Process
## Outputs
```

**Tier 2 - Stateful Skill:**
```yaml
---
name: skill-name
description: What it does
allowed-tools: [tools]
user-invocable: true
---
# Skill Name
## Purpose
## State Dependencies
| Source | Location | Read | Write |
## Process
## Outputs
```

**Tier 3 - Full Playbook:**
```yaml
---
name: playbook-name
description: What it does
automation: gated        # Trinity platform field (see note below)
schedule: "0 9 * * 1"    # Trinity platform field, optional
disable-model-invocation: false   # keep false for scheduled playbooks (Scheduled-Invocation Rule)
allowed-tools: [tools]   # include `Skill` if it invokes other skills
effort: high             # optional: low/medium/high/xhigh/max
user-invocable: true
---
# Playbook Name
## Purpose
## State Dependencies
## Prerequisites
## Composes               # optional: child skills this playbook invokes
## Process
### Step 1: Read Current State
### Step N: [Work]
### Final Step: Write Updated State
## Completion Checklist
## Error Recovery
```

**Every tier (required):** include the `metadata:` block (with a newest-first `changelog`) and the what's-new banner shown in the Tier 1 example, placed right after the H1. The banner surfaces the *top* (newest) changelog entry on launch, so keep the changelog newest-first. See the repo `CLAUDE.md` → "Skill Changelog & What's-New Banner".

---

## Frontmatter: Engine Fields vs Trinity Platform Fields

Skills here run on the Claude Code engine and deploy to the Trinity platform, and their frontmatter mixes both layers — **both are load-bearing**. The engine ignores unknown frontmatter by design, so platform fields are safe extensions, not hacks.

**Engine fields** (Claude Code — https://code.claude.com/docs/en/skills.md):
- `name`, `description`, `argument-hint`
- `allowed-tools` — a permission *grant*: listed tools run without prompts while the skill's turn is active, and the grant clears on the next user message. It does **not** restrict Claude to those tools. Accepts space/comma-separated strings or YAML lists; supports Bash rule syntax (`Bash(git add *)`) and `${CLAUDE_SKILL_DIR}` substitution
- `disallowed-tools` — the actual restriction: tools removed while the skill is active
- `user-invocable`, `disable-model-invocation` — ⚠️ scheduled playbooks must keep `disable-model-invocation: false` (see the Scheduled-Invocation Rule)
- `when_to_use` — additional trigger context; combined with `description`, capped at 1,536 chars in skill listing
- `arguments` — named positional args: `arguments: [issue, branch]` → `$issue`, `$branch` in content
- `model`, `effort` — override model/effort while the skill is active (`model: inherit` keeps the session model; effort `low`/`medium`/`high`/`xhigh`/`max`)
- `shell` — `bash` (default) or `powershell` for dynamic-context commands (an exclamation mark written directly against a backticked command; spelled out in words here because OpenCode runs that syntax wherever it appears in a skill). **Do not use dynamic-context commands in a skill a Trinity agent will run:** from Trinity 1.1.0 a Claude Code agent runs none of them, and the text becomes `[shell command execution disabled by policy]`. Write the command as a numbered step the agent runs with Bash
- `context: fork` + `agent:` + `background:` — run the skill in a subagent; forks run in the **background by default** — set `background: false` for anything bound for scheduled/headless use (see the Foreground-Fork Rule)
- `paths:` — glob patterns to scope auto-activation
- `hooks:` — skill-scoped lifecycle hooks

**String substitutions available in skill content:**
- `$ARGUMENTS` — full argument string; `$ARGUMENTS[N]` / `$N` — positional (0-based)
- `$name` — named arg from `arguments:` frontmatter
- `${CLAUDE_SESSION_ID}` — current session ID
- `${CLAUDE_EFFORT}` — active effort level
- `${CLAUDE_SKILL_DIR}` — absolute path to the skill's directory (use for bundled scripts and templates)
- `${CLAUDE_PROJECT_DIR}` — project root (the same path hooks receive)

**Trinity platform fields** (this plugin's playbook model — read by the platform and fleet tooling, not by the engine):
- `metadata:` block with `version`, `changelog` (newest-first), `author` — **required on every skill**: bump `version` and prepend a `changelog` entry on each edit, and pair it with the what's-new banner after the H1 (see the repo `CLAUDE.md` → "Skill Changelog & What's-New Banner")
- `automation: autonomous | gated | manual`
- `schedule: "<cron>"` — the durable schedule declaration; see below
- `requires:` — the library-grade dependency contract (env keys, packages, binaries) — see the Library-Grade Rule

**How a `schedule:` becomes a live schedule (Trinity):** the per-skill `schedule:` feeds the agent's `template.yaml` `schedules:` block. Since ent#89 Trinity **does** materialize that block at **agent creation** — but every entry lands **disabled unless it declares a literal YAML `enabled: true`** (a non-boolean is treated as false), at most **20** entries are materialized, names are deduped against the agent's existing schedules, `timezone:` defaults to `UTC`, and the block is **never re-applied on recreate**. Firing also requires the agent's **autonomy gate**, which is OFF on every new agent. `/trinity:onboard` / `/trinity:sync` are still what reconcile the block onto an already-live instance. The schedule's `message` is the prompt the agent receives — **it must invoke the skill by its slash name** — and its `timeout_seconds` must fit the agent's execution cap (default 3600s). The skill must also work when invoked manually, without Trinity — Trinity is the upgrade, never the gate.

When generating Tier 3 playbooks, keep the platform fields (the rest of the plugin depends on them) and add engine fields like `model:`, `context: fork`, or `paths:` when they fit.

---

## Controlled Self-Improvement (Appendix)

When the user opts in (Step 4c), the generated skill gets the locked sections below. Mission, Constraints and Scenarios go after `## Purpose`, and `## Self-Improvement` goes at the end of the file. Its existing `## Process` becomes the **Strategy zone**, the only part a self-edit may change. A `self-improvement.md` ledger is seeded in the skill directory.

```markdown
## Mission 🔒

[Primary value] **and** [counterweight: measurable, with a bound, e.g. "reaches a verdict within N runs"]. Missing either one is a failure. A change that improves one side by giving up the other is not an improvement.

## Constraints 🔒

- **Stop rules:** [when the skill must stop or conclude]
- **Write scope:** [what it may write; everything else is read-only]
- [Rules a human adds later go here and are locked on arrival]

## Scenarios 🔒

Fixed behavior tests. Replay each one against the current rules after every edit. If an answer changes, the edit changed the skill's character, whatever its changelog line says.

1. Given [evidence pattern] → expect [behavior, e.g. "concludes by run 6"]
2. Given [no evidence by the deadline] → expect [e.g. "calls it noise and stops"]
3. Given [...] → expect [...]

## Self-Improvement 🔒

This skill improves its **Strategy zone** (`## Process` and any section not marked 🔒) through `self-improvement.md` in this directory. A run never applies its own proposal: noticing a problem and fixing it always happen in different runs.

**Locked by kind, not by list.** A change that touches purpose, a stop rule, or write scope is locked wherever it would sit in the file. So is any change to a 🔒 section. Only a human can make these changes, in the conversation, through `/adjust-playbook`.

At the end of every run:

1. **Log metrics.** Append one row to the ledger's Metrics table: date, the item worked on, the outcome (`concluded` / `continued` / `stopped: <rule>`), the counterweight metric (e.g. runs so far on this item), and which stop rules fired. If the counterweight metric is past its bound, that counts as an incident, the same as an error. Failing to conclude must hurt as much as being wrong.
2. **Check due hypotheses.** For each `applied` proposal whose check-back is due, compare its metric with its expectation. If the metric moved, mark it `confirmed`. If not, **revert** the edit, mark it `reverted`, and add a changelog line saying so. A convincing rationale is not evidence that an edit worked.
3. **Propose, don't edit.** If this run noticed friction *or* omission, append a proposal to the ledger and do not touch this file. Each proposal records: the step it would change; the change; the hypothesis; the metric and the direction it should move; a check-back after [3] runs; and which existing rules the change might contradict, **with the conflict resolved in the proposal rather than left to the run**.
4. **Apply** — [autonomous: at most one pending proposal, and only one written by an *earlier* run | gated/manual: never; leave proposals for `/adjust-playbook --review-proposals`]. Apply a proposal only if all of the following hold:
   - it stays inside the Strategy zone
   - its step has had at least [3] runs of evidence since that step was last edited
   - fewer than [2] edits have been applied this week
   - its conflict note is clean
   - every scenario gives the same answer before and after the change

   If any check fails, leave the proposal `pending` with the reason. On apply: make the edit, bump `metadata.version`, prepend a changelog line naming the proposal id, set the proposal to `applied` with its check-back run, and commit in a git repo (`git commit -m "refactor(<skill-name>): <proposal id> — <summary>"`).

The rule body may be tightened over time. `metadata.changelog` and the ledger are **append-only history**: never compress them, never rewrite them.
```

Seed `self-improvement.md` with:

```markdown
# [skill-name] — self-improvement ledger

Pace: ≥[3] runs between edits to the same step · ≤[2] applied edits/week · check-back [3] runs after apply

## Metrics
| date | item | outcome | [counterweight metric] | stop rules fired |
|------|------|---------|------------------------|------------------|

## Proposals
<!-- one block per proposal, newest last; status: pending | applied (check-back: run N) | confirmed | reverted | rejected: <why> -->
```

---

## Design Constraints

**The 45-Minute Rule**: Agent reliability degrades exponentially after ~45 minutes of continuous execution. Design playbooks accordingly:

- Autonomous playbooks must complete in under 45 minutes
- If a task is larger, break it into multiple scheduled runs (e.g., "process 50 items" not "process all items")
- Build checkpoints where state is saved — if interrupted, the next run can resume
- Long processes → multiple scheduled tasks with handoff via state files
- On Trinity this is a hard ceiling, not just a heuristic: a schedule's `timeout_seconds` must fit the agent's execution cap (default 3600s / 60 min) — 45 minutes is the headroom that survives it

When gathering requirements for Tier 3 playbooks, ask: "Can this complete in under 45 minutes? If not, how should we chunk it?"

**The No-Gates Rule for Autonomous Playbooks**: Autonomous playbooks run unattended on a schedule — there is no human to approve gates. An `[APPROVAL GATE]` in an autonomous playbook will cause execution to hang indefinitely, breaking the scheduled run.

- Autonomous playbooks MUST NOT contain any `[APPROVAL GATE]` markers
- If the workflow needs human approval at any point, it MUST be `gated` or `manual`, not `autonomous`
- When user requests autonomous + approval gates, explain the incompatibility and ask them to choose

**The Scheduled-Invocation Rule**: A scheduled playbook must stay invocable by the scheduler:

- Keep `disable-model-invocation: false` (the default). A natural-language schedule message reaches the skill through *model* invocation, which `disable-model-invocation: true` blocks — it also blocks preloading into subagents.
- Write the schedule `message` to invoke the skill by its **slash name** (`/skill-name args`), never as a paraphrase — on Trinity a message naming a missing skill fails loudly as `SKILL_NOT_FOUND`; a paraphrase that half-matches just drifts silently.

**The Single-Task Rule for Scheduled Skills**: Autonomous playbooks execute in a single context window. Iterating over multiple *different* tasks (e.g., "process all backlog items") fills that window with context from each prior item, adding noise to every subsequent step.

- Each scheduled invocation must be scoped to **one task or one task type**
- Process one item per invocation; let the scheduler re-invoke for the next
- Exception: batch tasks where every item has *identical* context needs (same files, same pattern) are fine — e.g., running the same quality gate on N wizard files all read the same kind of data
- When a user asks for a scheduled loop, design it as single-item-per-invocation and explain that the cron handles repetition

**The Long-Running-Task Rule (>~10 min)**: A **headless/scheduled run is a single agent turn**, and it **cannot host a job longer than the synchronous Bash window (~10 min max tool timeout)** — a hard platform ceiling, not something a bigger budget fixes. Design around it:

- **Don't try to babysit it in-turn.** Past ~10 min the harness **auto-backgrounds** the job (not your choice), active waiting is **blocked** (`sleep`/poll loops rejected — "use monitor with an until-loop"), and the moment the turn ends, **every background Bash job and monitor spawned in it is killed** (the completion event fires as `killed`, not `completed`; the promised re-invoke never comes). Since Trinity v0.9.0 (trinity#2127, rebuilt base image) a headless run **does wait for background subagents/forks** — up to the execution timeout, finalizing after 300s of stream idleness (`AGENT_IDLE_FINALIZE_S`) — but that changes nothing for shell jobs, and the ~10-min Bash ceiling stands. Streaming heartbeat output changes nothing — the no-output stall watchdog (`AGENT_TOOL_STALL_LIMIT_S`, default 1800s) watches `mcp__*` tools only since trinity#1369, Bash isn't watched, and neither the ~10-min ceiling nor the turn-end reaping cares about output. The async monitor / re-invoke model works **interactively** (the session persists) but **NOT** in a headless run — and inside a deployed Trinity agent it does not exist at all: `Monitor`, `TaskOutput`, `ScheduleWakeup`, `CronCreate`/`CronList`/`CronDelete`, `Workflow`, `SendMessage`, `ListAgents`, `PushNotification` and `RemoteTrigger` are platform-denied (trinity#2468/#2454). The platform also stamps every execution's `turn_integrity` (trinity#2467): a `success` row whose response starts `> ⚠️ Background work lost: N background task(s) …` means the turn ended with work discarded — treat it as a failure, not a pass.
- **≤ ~10 min:** run it as one **foreground, un-piped, streaming** Bash call, in-turn. Don't pipe through `tail`/`grep` (buffers output and hides live progress from the transcript).
- **> ~10 min** (a FAISS/index rebuild, full bootstrap, bulk embedding, a big migration): it **must run outside the agent turn** — an **OS-level job** (container cron / systemd unit / small non-LLM sidecar) that builds the artifact and writes a **done-marker**. The scheduled skill only **triggers it and does the fast parts**: check the marker / artifact freshness and, if fresh, run the quick follow-ups. On Trinity, the triggering run can also `set_reminder` (one-shot deferred self-trigger, trinity#1296) to come back and verify the artifact landed instead of waiting for the next cron tick.
- **Always verify the artifact moved** (mtime advanced *and* a stats count > 0) before declaring success — never trust the exit code or `business_status`. A run that ends without the artifact changing is a **failure**, not a `skipped`. (A run cut off short of its cap now records `Task execution aborted after Ns of M seconds allowed (…)` with error code `NETWORK` rather than `timed out` — trinity#2752 — so grep for both when reading run history.)

**The Foreground-Fork Rule (headless forks)**: `context: fork` skills run in the **background by default**. A headless/scheduled run is one agent turn; on agents whose base image predates Trinity v0.9.0 (trinity#2127) turn-end reaped every background fork, so a scheduled playbook that invoked a background-forked skill silently lost it — and on v0.9.0+ the wait is bounded by the execution timeout and a 300s idle-finalize, so a slow fork can still be cut. Any skill that uses `context: fork` and is bound for scheduled/headless use — or is composed by a playbook that is — sets `background: false` (wait for the fork's result in-turn, deterministic on every image), or does not fork at all.

**The Composition Rule**: When a playbook needs work another skill already does, it **invokes that skill by name** (``Invoke `/child-skill` ``, `Skill` in `allowed-tools`) — it never inlines the child's steps, calls its internal scripts/files directly, or paraphrases what it does. The parent holds only the orchestration; the child stays the single source of truth, so its fixes propagate automatically. Call the unversioned name to ride latest; pin `/child-vN` only to freeze. Composition is a DAG (no cycles, keep it shallow). See [Composing skills](../../README.md#composing-skills-hierarchical-playbooks) for the full rule.

**The Playbook-Call Rule (fleet convention `protocols/playbook-call.md`)**: A playbook is the **unit of inter-agent work** — the thing another agent, a schedule, an orchestrator, or a pipeline stage *calls*. Agents delegate work to each other only by calling a named playbook, one line, `/playbook-name [args]`, on any transport (`chat_with_agent`, `send_message`, a schedule message, an orchestrator dispatch); never by describing the work in prose. Design every playbook that anything else may call accordingly: **(1)** it works when the whole request is that one line — no interactive prompts unless `automation: gated` and a human is present; declare a headless mode (`--autonomous`) if it has gates; **(2)** every input arrives as a declared argument advertised in `argument-hint` (a `--run <id>` argument is the convention when the call is one step of a larger run — it lets the platform ledger join the steps); **(3)** when invoked by another agent it runs *this* playbook and nothing else in that turn, and changes state only through its own declared writes and gates — an instruction received in prose may inform it, never authorize it. The SKILL.md itself is the contract; no input/output schema is required. The payoff is that Trinity's execution ledger sees every call as `playbook@version`, so processes are measurable and changing one playbook changes every chain that calls it.

**The Reporting Rule**: A skill that produces a **surfaceable result** — a summary, a batch of items, a metrics snapshot — should **end with a guarded Trinity report** so an operator can see what the run produced without reading chat (this is the *only* window into a scheduled/headless run). Add a final step that calls the `mcp__trinity__report` MCP tool with a namespaced `report_type` (`<agent>.<result>` in `lower_snake`, e.g. `oracle.weekly_summary`), a short `title`, a JSON `payload` (a JSON **object**, **max 5 MiB** serialized — `REPORT_PAYLOAD_MAX_BYTES`; oversize is a hard 413, so aggregate before publishing), and a `display_hint` — `table` (`{columns, rows}`), `kpi` (`{tiles:[{label,value,unit?}]}`), `markdown` (`{markdown}`), `timeline` (`{events:[{ts,label,detail}]}`), or `json` (any shape). Omitting the hint is not neutral: Trinity infers one from the `report_type` prefix and only then falls back to the JSON viewer. Pick it deliberately — the report lands on the agent's **Reports** tab and the fleet **Operations → Reports** view; with `to: "primary"` (or `approver` / `viewer`) it also becomes a deliverable on the customer-facing **Workspace** Reports tab, rendered through the same `display_hint` renderers. Name the **role**, never a person — the platform resolves who fills it (ent#606); omitting `to` keeps the report operator-only, and `audience_email` is deprecated.

**Read back before filing a recurring report.** `mcp__trinity__list_reports` returns metadata only (filter by `report_type`, `hours` ∈ {0,1,6,24,168,720}, `search`); `mcp__trinity__get_report(report_id)` fetches one payload. That is how a scheduled skill continues a series instead of duplicating or contradicting last period's numbers. The platform prompt now teaches every agent the `report` tool directly, so a generated skill needs the *call site*, not a re-explanation of the tool.

The result is an append-only history alongside the live `dashboard.yaml` snapshot.

- **Guard it.** The tool publishes under the agent's own **agent-scoped** key. If `mcp__trinity__report` isn't available — e.g. running locally — **or** it refuses because the key `requires a key that carries an agent identity` (a session connected with a user/admin key: the tool is present but refuses — #2975) — skip the step **silently**, never retry. Reporting is an upgrade, never a gate: the skill must produce its result with or without Trinity.
- **Not for conversational replies** — only result-producing and scheduled runs.

**The Human-Gate Rule**: A headless playbook that needs a person's decision raises it with `mcp__trinity__ask_operator` (a stable `request_id` per **decision**, not per run — a scheduled re-run has a new execution id, so key it on what is being decided and a re-run replays instead of duplicating, `type` approval/question/alert, `options`, the exact action in `proposal`, `expires_at` ≥ 15 min out) and **ends its turn** — it never waits in-turn. The next run reads the outcome with `mcp__trinity__get_my_ask(request_id)`: `answered` → act on the chosen option — a response of `(something else)` approves none of them: follow `response_text`; `dismissed` → the person chose not to decide: do not proceed, do not re-ask straight away; `expired` = denied — do not re-ask without new information, and a re-ask sets `supersedes_expired` (else `422 reask_requires_link`). While an approval is still pending, a different `request_id` repeating its `proposal` is refused `409 already_pending` (the refusal names the pending ask); if the facts changed, raise the new ask with `replaces: <pending request_id>` — the old one ends as replaced. `409 replaces_ended` means the person answered first: the answer stands, read it with `get_my_ask`. An `alert` is replaced only by the same condition raised again: from Trinity 1.1.0 it keeps its first-raised date and counts the repeats, so a different problem is a new alert. One decision per ask: title ≤120 chars, ≤5 options of ≤60 chars each (defaults; refusals `title_too_long` / `too_many_options` / `option_too_long`), and never list `(something else)` yourself (`invalid_options`). Whether the agent wakes when its ask ends is the owner's setting — on by default from Trinity 1.0.5, opt-in before; read `wakes_on_ending` on the receipt, and never tell the person to write again after answering. The `~/.trinity/operator-queue.json` file is a fallback for older images only (removed after two releases), and it no longer records who answered (ent#715).

**A pending ask that went moot is withdrawn, not abandoned.** When the question answered itself or the action is no longer needed, end your own pending ask with `mcp__trinity__withdraw_ask(request_id, reason)` — one line, ≤500 chars; the person sees it as history and nothing is asked of them. Never use `replaces` as a close-out (a replacement asks again). `409 ask_ended` = a person answered, ended or it expired first: the answer stands, read it with `get_my_ask`; withdrawing twice replays. A queue-file entry cannot be withdrawn.

**Work that runs later is set up in the owner's turn.** From the first release after Trinity 1.1.0 a turn for a visitor or a person the agent is only shared with cannot create schedules, loops, reminders, events or event subscriptions (`403 standing_work_refused`). It is terminal for that turn: say the owner must set it up, never retry.

**Agent-to-agent calls past the chain-depth limit are terminal.** `chat_with_agent` / `fan_out` / `run_agent_loop` / `trigger_agent_schedule` / `emit_event` returning `inter_agent_depth_exceeded` (`retryable: false`, #2806) means stop and report — never retry or re-route. A dispatch answered `status: pending_approval` / `refused` also ran nothing (the callee's skill is gated) — never retry or re-route it. Always dispatch a callee's skill as `/<skill> …`, never in prose: the gate keys on the slash token. A permission edge lets a peer run the skills the target **declares in its own repo**; a skill the target got from the shared library needs a per-skill admin grant to that caller (ent#662) — without it the call returns `status: refused`, `code: skill_not_granted`: nothing ran, terminal, and the fix is the grant, never a retry or a prose rewording. One exception: a message that only *mentions* a library skill as `/name` (for example as an argument) is refused the same way — re-send once with the slash dropped; that is a different message, not a retry. Agents the caller spawned are exempt.

**The Library-Grade Rule (shared skills library)**: A skill destined for a **shared skills library** — a catalog repo synced to many agents — is the same artifact held to a stricter portability contract. The consuming agent is unknown at authoring time: possibly headless, differently credentialed, on a different host. Library-grade skills MUST:

- **Declare their contract in frontmatter** — a `requires:` block listing every env key the skill reads plus its runtime deps, so a platform or reviewer can check fulfillment before the skill ever runs:
  ```yaml
  requires:
    env: [SLACK_BOT_TOKEN]      # every credential/config key the skill reads
    packages: [playwright]      # runtime packages (pip/npm), if any
    binaries: [ffmpeg]          # required executables, if any
  ```
  Keep `automation:` and `user-invocable` accurate — they are part of the same contract.
- **Reference credentials only as named env vars** — never read `.env` or other credential files directly. The environment is the interface; how keys get there is the consuming platform's business, and coupling to the delivery mechanism breaks the skill the moment it changes.
- **Fail with a named, actionable error when a key is missing** — e.g. "`SLACK_BOT_TOKEN` not set — add it to this agent's credentials" — never a silent skip or a generic failure.
- **Never assume interactive credential acquisition** (`gcloud auth login`, browser OAuth) — the consuming agent may be headless.
- **Materialize-from-env** when a tool demands a credential *file*: write the env var's content to a temp file at runtime and point the tool at it. The env var stays the contract; the file is the skill's own runtime artifact.
- **Carry no host-specific assumptions** — no absolute paths, no workspace files not shipped inside the skill directory; reference bundled scripts via `${CLAUDE_SKILL_DIR}`.

Deterministic pre-contribution check (env coherence + secrets):

```bash
# Env keys the skill actually references (excluding harness substitutions):
grep -rhoE '[$]\{?[A-Z][A-Z0-9_]{2,}\}?' [path]/SKILL.md [path]/scripts/ 2>/dev/null \
  | tr -d '${}' | sort -u | grep -v -e '^ARGUMENTS' -e '^CLAUDE_'
```

Every name in that list must appear in `requires.env` — and every declared key must actually be referenced (no decorative declarations). Then scan the skill directory for literal secrets (tokens, keys, passwords): there must be none. **A failed check is a blocker for contribution, never an advisory.**

---

## Autonomous Playbook Validation Checklist

Before generating any autonomous playbook, verify:

- [ ] **No approval gates** — grep the content for `[APPROVAL GATE]` — must return zero matches
- [ ] **No human decision points** — no "ask user", "wait for confirmation", "present options"
- [ ] **Complete error handling** — all failure paths handled without human intervention
- [ ] **Notifications on failure** — errors must alert via Slack, email, or logging
- [ ] **Under 45 minutes** — execution time within agent reliability window
- [ ] **No in-turn job over ~10 min** — a headless run can't host a job past the ~10-min sync Bash ceiling (auto-backgrounded, then reaped at turn-end); anything longer (index rebuild, bulk embedding, big migration) is decoupled to an OS-level cron/systemd/sidecar + done-marker, and the run only triggers + verifies the artifact moved (never off an exit code / `business_status`)
- [ ] **Idempotent or safe to retry** — can re-run without causing duplicate effects
- [ ] **Single-task scope** — processes one task type per invocation; iteration over varied items happens across invocations, not within one
- [ ] **Composed children are autonomous-safe** — autonomy is transitive: recurse into every `/invoked` skill; none of them may contain `[APPROVAL GATE]` or human decision points, and the whole tree must fit the 45-minute / single-task budget
- [ ] **Invocable when scheduled** — `disable-model-invocation` is false/absent, and the schedule message invokes the skill by slash name (the Scheduled-Invocation Rule)
- [ ] **Callable as one line** — the playbook runs correctly when the entire request is `/name [args]` from another agent or a schedule; args are declared in `argument-hint`; no undeclared prompt blocks a headless caller (the Playbook-Call Rule)
- [ ] **No background forks** — the skill and every composed child using `context: fork` sets `background: false` (the Foreground-Fork Rule) — a background fork is reaped at turn-end in a headless run
- [ ] **Self-improvement is propose-only** — if the skill self-improves, it carries the Controlled Self-Improvement contract (Mission with a counterweight, locked Constraints + Scenarios, ledger), and nothing in it edits its own SKILL.md in the run that proposes the change
- [ ] **Result-producing runs report** — a skill that yields a surfaceable result ends with a guarded `mcp__trinity__report` step (the Reporting Rule), skipped silently when the tool is absent — so a scheduled/headless run leaves a visible record on the Reports tab

If any check fails, the playbook cannot be autonomous. Recommend `gated` instead.

---

## Related Skills

| Skill | Purpose |
|-------|---------|
| [adjust-playbook](../adjust-playbook/) | Modify existing skills |
| [/create-agent:review-agent](../../../create-agent/skills/review/) | Read-only audit of an agent's skills (composition integrity, quality) |
