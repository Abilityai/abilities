# agent-dev

Develop and extend existing Claude Code agents with skills, memory systems, a full GitHub Issues development workflow, planning tools, and fleet-level analysis.

## Installation

```
/plugin install agent-dev@abilityai
```

## Usage

### Adding Capabilities

```
/agent-dev:create-playbook    # Create a new skill/playbook for the agent
/agent-dev:adjust-playbook    # Modify an existing skill/playbook
/agent-dev:add-memory         # Add a memory system (file-index, brain, json-state, workspace)
/agent-dev:add-backlog        # Install the full GitHub Issues development workflow
/agent-dev:add-git-sync       # Install auto-commit hooks for durable state
/agent-dev:add-orchestrator   # Make the agent a system-aware orchestrator of other agents
/agent-dev:add-canon          # Join the fleet's shared canonical-data repo (publish/consume/reconcile/doctor)
/agent-dev:add-canon-lint     # Install deterministic linting into the canon repo (two-zone schema, CI on every push)
/agent-dev:add-pipeline       # Add a long-running multi-stage pipeline (+ instance/stage/validate helpers)
/agent-dev:add-project-management  # Install the cross-actor project-management standard (GitHub Issues as the registry)
```

### Development Workflow

Once backlog is installed, the full cycle looks like:

```
/agent-dev:groom              # Tag issues with skill:* labels, set priorities
/agent-dev:roadmap            # View issues grouped by affected skill
/agent-dev:claim              # Claim the next issue, mark in-progress
/agent-dev:autoplan           # Analyze the issue against the current SKILL.md
# → /agent-dev:adjust-playbook or /agent-dev:create-playbook
/agent-dev:commit             # Stage skill files, write commit, close issue
```

Or run the full guided cycle in one command:

```
/agent-dev:sprint             # roadmap → claim → autoplan → implement → commit
```

For autonomous processing of project-level issues:

```
/agent-dev:work-loop          # Autonomous loop — skill issues are deferred to /sprint
```

### Planning

```
/agent-dev:plan               # Plan multi-session work
/agent-dev:backlog            # Priority-ordered view of open issues
```

### Fleet Analysis & Migration

```
/agent-dev:agent-fleet-analysis [path ...] [--inventory zaps.csv]  # Audit automations and agents: keep, wrap or rebuild each one
/agent-dev:agent-fleet-migrate [report|path] # Build what the audit calls for — keep items left alone, sources never changed
```

## Skills

### Capability Building

| Skill | Description |
|-------|-------------|
| **create-playbook** | Scaffold a new skill/playbook (guided wizard) |
| **adjust-playbook** | Modify an existing skill — steps, logic, triggers, interface |
| **add-memory** | Copy a memory system into the agent |
| **add-backlog** | Install the full GitHub Issues development workflow |
| **add-git-sync** | Install auto-commit hooks for durable cross-session state |
| **add-orchestrator** | Make the agent a system-aware orchestrator — installs `/discover-agents` (scan a repo list for Trinity specs into `fleet/system-map.yaml`), `/compose-system` (map → Trinity `SystemManifest` → `deploy_system`), and `/orchestrate` (route / fan out / run ephemeral agents). Aligns with Trinity's `SystemManifest`; orchestration stays agent-owned. |
| **add-canon** | Give the agent a shared canonical-data layer — a fleet **canon repo** (`agents/<name>/` owned folders in the two-zone schema + `protocols/`) with `/canon-publish`, `/canon-consume`, `/canon-reconcile`, `/canon-doctor` runtime skills. Own-folder-only writes, cross-folder via PR — except the shared `projects/` zone, which everyone writes directly |
| **add-canon-lint** | Install deterministic consistency linting into the canon repo — stdlib-Python linter + CI on every push (schema, key grammar, one-home-per-key, ownership, staleness, reachability, shared-project charter envelope), `lint/rules.yaml` severities, optional required PR check. Run once per fleet |
| **add-pipeline** | Install a long-running, multi-stage pipeline (heartbeat + status/recover/pause/resume runtime skills). Extend with `add-pipeline-instance` and `add-pipeline-stage`; lint with `validate-pipeline` |
| **add-project-management** | Install the cross-actor project-management standard — GitHub Issues as the single write-authoritative registry, uniform task anatomy, the `open → pending-verification → done` completion lattice, loop closure in both directions, and projection sync (Google Tasks adapter v1). Writes `PROJECT_STANDARD.md` + five runtime skills (`/project-init`, `/project-task`, `/project-intake`, `/project-steward`, `/project-reconcile`). **Altitude:** governs humans + multiple agents on shared projects; for one agent's own dev-loop backlog use `add-backlog`. Moved here from its own plugin in 1.12.0. A project lives at agent level (`project_files/<slug>/`) or, with `/project-init --canon`, as a shared project in the fleet canon — same charter, epic, steward and ledger; placement decides only who can read it (ruling R21) |
| **agent-fleet-analysis** | Audit a stack of automations and agents in **any form** — n8n exports, a described list of Zapier / Make automations (CSV/JSON/YAML), framework apps (LangChain/CrewAI/AutoGen), custom AI code, plain scripts, Claude Code agents. Each automation gets a **keep / wrap / rebuild** verdict with the reason, the evidence and a confidence; keep means leave it alone, and the report says so. n8n workflows are read by a fixed script (`scripts/scan_automations.py`), so the same export gives the same signals every time. Existing Claude Code agents get a build-quality score and a fix list. Output: a PDF with a one-page summary for the operations lead and an appendix for engineers, plus a markdown and JSON work order. |
| **agent-fleet-migrate** | Execute the audit's work order — the *execute* half of the pair. Follows the verdicts: **keep** items are left in place, **wrap** items get a wrapper agent that starts the unchanged workflow behind an approval step, **rebuild** items are scaffolded into `fleet-migrated/` with their logic extracted, existing Claude Code agents are copied and fixed. Sources are never changed; every built agent passes the review gate; the run ends with a per-verdict report and a gated deploy offer. |

### Development Workflow

Standalone skills — usable directly as `/agent-dev:<name>`, copied into an agent by `/add-backlog`, and mirrored into the public [`trinity-skills`](https://github.com/Abilityai/trinity-skills) library (category `project-management`) so Trinity instances can assign them and receive updates automatically. The units of work are skills; issues track what needs changing and why.

| Skill | Description |
|-------|-------------|
| **backlog** | Priority-ordered view of open issues |
| **roadmap** | Issues grouped by `skill:*` label — shows which skills have the most open work |
| **groom** | Tag untagged issues with `skill:*` labels, set missing priorities, flag stale in-progress |
| **claim** | Claim the next issue — surfaces the affected skill file to open |
| **autoplan** | Read the affected SKILL.md and produce a targeted change plan before touching files |
| **close** | Close an issue without a git commit (for project-level tasks) |
| **commit** | Stage changed skill files, write `[skill-name]: ... (closes #N)` commit, close issue |
| **sprint** | Human-supervised full cycle: roadmap → claim → autoplan → implement → commit |
| **work-loop** | Autonomous loop — processes project-level issues, defers `skill:*` issues to sprint |

**Label scheme:**
- `status:todo` / `status:in-progress` / `status:blocked` / `status:done`
- `priority:p0` (do now) / `priority:p1` (do soon) / `priority:p2` (do eventually)
- `skill:<name>` — which skill this issue affects (created dynamically by `/groom`)

### Project Management (cross-actor)

> **On Trinity with Projects** (standard 3.0, §28–§37) a project lives in the platform only: no epic, no task files, no labels, no sync. A person starts the project and picks its mode (Track / Propose / Auto); the platform wakes the steward, which plans once at kickoff, verifies done claims and starts work only with `start_project_task` as the mode allows. Development issues stay in their repo and are linked from tasks. `/project-init adopt <owner/repo#N>` moves a GitHub epic onto the platform. Off Trinity the earlier GitHub/folder mode runs as it was, frozen.

Standalone skills — usable directly as `/agent-dev:<name>`, copied into an agent by `/add-project-management` (which also renders `PROJECT_STANDARD.md` from the template shipped in `project-init/`), and mirrored into the `trinity-skills` library. All five read `PROJECT_STANDARD.md` as their configuration; `/project-init` materializes it from the template when it is missing, so the set works when assigned from the library without the installer.

| Skill | Description |
|-------|-------------|
| **project-init** | Create or adopt a managed project — GitHub epic + idempotent labels + workspace stub; self-heals a missing `PROJECT_STANDARD.md` |
| **project-task** | The only sanctioned interactive task-creation path — full task anatomy incl. Validation; `--headless` for cron/compose use |
| **project-intake** | Headless intake primitive — route actionable items from any source into the registry, dedupe by meaning, return the issue number |
| **project-steward** | Autonomous sweep — verify pending-verification claims, dispatch, escalate stalls, age open loops, write the digest |
| **project-reconcile** | Projection sync — Google Tasks adapter v1 + the adapter contract for other surfaces |
| **project-status** | Daily status for one project — what moved, what waits on the operator (Trinity asks), projected finish date from the `plan.md` ledger |

### Planning

| Skill | Description |
|-------|-------------|
| **project-plan** | Plan a managed project and keep the plan true — milestones → tasks → subtasks with dependencies, written to the `plan.md` ledger and the task list behind one approval; `revise` re-plans after a change and logs what changed and why; `check` writes nothing. Part of the project-management family |
| **project-plan-v1** | Frozen v1 planner for local single-agent use — splits one large job into sessions tracked in `project_plan.yaml` |

### Memory Systems

The `/add-memory` skill copies memory skills directly into the agent (no plugin dependency). Choose from:

| Type | Use Case | Skills Installed |
|------|----------|------------------|
| **file-index** | Agent needs awareness of workspace files | setup-index, refresh-index, search-files |
| **brain** | Connected notes, knowledge graph | setup-brain, create-note, search-brain, find-connections |
| **json-state** | Structured state, counters, config | setup-memory, load-memory, update-memory, memory-jq |
| **workspace** | Multi-session project tracking | setup-projects, create-project, create-session, archive-project |

### System Orchestration

`/add-orchestrator` makes an agent **system-aware** — able to discover other agents (deployed *or* just sitting in a GitHub repo), describe what each can do, and put them to work. It installs seven fleet skills (plus the opt-in six-skill project-management set) into the agent and a `fleet/` workspace:

| Skill Installed | Purpose |
|------|----------|
| **discover-agents** | Scan a repo list (local paths + `github:Org/repo`) for Trinity specs (`template.yaml`/`system.yaml`) into a descriptive `fleet/system-map.yaml`; refresh the roster/topology blocks in `fleet/orchestration.md` |
| **compose-system** | Turn the map into a Trinity `SystemManifest` (`fleet/system.yaml`) and `deploy_system` |
| **orchestrate** | Route a task to the best-fit agent, fan N tasks out to one agent (`fan_out`; many agents = parallel `chat_with_agent`), or roll a catalog agent out ephemerally (deploy → chat → tear down) |
| **sync-fleet-to-head** | Non-destructively bring in-scope agents to their GitHub HEAD (pull-only ladder, conflict gates) — fleet git hygiene |
| **profile-fleet** | Interview + introspect the agents, reconcile reality vs declared config, and correct the `orchestration.md` narrative behind a gate |
| **fleet-reconcile** | Fold already-verified deltas (session fixes, audit corrections) into every doc surface behind one gate — no new evidence |
| **reconcile-skill-map** | Diff the declared-intent `fleet/skill-map.yaml` against live `get_agent_skills`, apply approved additions via `assign_skill_to_agent`, report drift and never-reviewed agents — never auto-remove (ent#646 governance surface) |
| **project-\*** *(opt-in)* | The seven standalone project skills above, copied from this plugin (not embedded) and configured for the fleet by `fleet/project-standard.md` §0 — owners resolve through the fleet map, dispatch respects the narrative's §5 edges |

**Nothing ends in silence (standard §12).** The bundle treats an unclosed loop as a defect in both directions. Inbound: `/orchestrate` isn't finished until the person who asked has actually been told the outcome — successes *and* failures — and every report ends with *your open loops / waiting on you / next without you*; the steward's digest opens the same way. Outbound: work parked on somebody the fleet can't dispatch to (a client, a vendor, a colleague, an agent in another fleet) is labeled `waiting-on:<actor>`, aged in every digest, and handed over with a follow-up drafted at 3 days and weekly after — **the agent drafts it, the human sends it.** Nothing in the bundle contacts a third party on the operator's behalf.

**Two modes, not one pipeline:** to *describe and route over a fleet that already exists on Trinity*, run `/discover-agents` then `/orchestrate` — the map is the read surface, **skip `/compose-system`**. To *provision a new system* from catalog repos, go `/discover-agents` → `/compose-system` → `deploy_system` → `/orchestrate`.

The multi-agent *definition* aligns with Trinity's `SystemManifest` — no parallel format. Orchestration stays **agent-owned**: Trinity brokers the calls and the lifecycle but runs no central DAG engine. Agents self-describe via an optional `x-capabilities:` block in `template.yaml` — an extension key that coexists with Trinity's native flat `capabilities:` keyword list; the scanner reads both and degrades to `description` + `tags` when neither is present. Deployed agents are matched **repo-first** and called by their live `deployed_name` (which may differ from the template name). A fourth artifact — **`fleet/orchestration.md`** — holds the design *narrative* (who-calls-whom edges, permission intent, collaboration patterns) as human prose plus tool-refreshed roster/topology blocks; it's imported into the agent's `CLAUDE.md` (`@fleet/orchestration.md`) so it loads at session start, and `/compose-system` derives `agent_permissions` from its Permissions section — closing the loop from narrative intent to enforced permissions. It also carries an **ownership matrix** (§3b, RACI-lite): one fleet-wide informational table (domain → responsible / consulted / informed) that `/orchestrate`, `/project-init`, and `/project-steward` read as routing and consult/notify defaults — etiquette the orchestrator follows, never gates.

### Canonical Data Layer

`/add-canon` gives an agent a **published data layer**: a separately-versioned git repo — the fleet's **canon** — where each agent owns `agents/<name>/` (the canonical business facts humans and other agents rely on) and `protocols/` holds inter-agent contracts. Humans and agents co-edit under one rule: **own-folder-only direct writes; everything else via branch + PR** (CODEOWNERS routes review). Every folder follows the **two-zone schema**: `facts.yaml` — the purely lintable zone, structured claims (`key` = lowercase dotted `subject.relation` with **one home per key fleet-wide**, plus `value`/`status`/`updated`/`review_by`/`source`) — beside free prose in `docs/` under a linted front-matter envelope, indexed from `profile.md`. Statuses (`canonical`/`draft`/`superseded`) separate conviction levels so ideas can't dress as canon. Each agent carries the duty to keep its folder true — `/canon-reconcile` runs on a schedule, verifies facts against their declared sources, re-stamps `review_by:`, and flags what it can't verify instead of guessing. **Shared (company) projects live in canon too** — `projects/<slug>/` at the canon root carries the same `project.md` charter + `decisions.md` ledger as an agent-level `project_files/<slug>/`; canon placement decides only who can read it (ruling R21), it is the one zone every agent and human writes directly (ruling 2026-09-22 — the charter's `owner` is the steward), and `/canon-consume projects [slug]` reads it.

| Skill Installed | Purpose |
|------|----------|
| **canon-publish** | Review + commit changes to the agent's own canon folder — lints before pushing; cross-folder changes go out as a branch + PR |
| **canon-consume** | Read another agent's published data or a protocol — facts.yaml first, fresh, cited at `canon@<sha>`, staleness flagged |
| **canon-reconcile** | Scheduled external-truth pass — lint first, verify facts and docs against their sources, re-stamp, push |
| **canon-doctor** | Verify the layer end-to-end (credentials, clone, push probe, lint) — PASS/WARN/FAIL with the exact fix; dispatchable fleet-wide |

**`/add-canon-lint`** (run once per fleet, against the canon repo itself) installs the layer's *law*: a deterministic linter — stdlib Python, no LLM — plus a GitHub Actions workflow that checks every push and PR for schema validity, key grammar, cross-folder key conflicts, ownership violations, staleness, dead sources, and unreachable docs; severities live in `lint/rules.yaml` (strict or report-only migration preset), with an optional required status check on PRs. **Division of labor:** the linter on every push = internal consistency; each agent's scheduled `/canon-reconcile` = external truth — the LLM residual the linter deliberately leaves out.

The layer is **convention + skills on plain git** — no platform primitive. It's declared via `x-canon:` in `template.yaml` (the same `x-` extension pattern as `x-capabilities:`), which is how the orchestration layer sees it: `/discover-agents` scans it into a `canon:` field per map node (and reports **canon coverage** — N/M mapped agents enrolled), and `/orchestrate` serves reads of published facts from the canon repo instead of spending a chat turn — writes still route to the owning agent.

**Fleet enrollment:** on an orchestrator (`fleet/system-map.yaml` present), `/add-canon` doesn't stop at the agent it runs in — it offers to enroll **all mapped agents or a subset** into the same canon: each target repo gets the runtime skills, its `x-canon:` declaration, the CLAUDE.md section, and the reconcile schedule (local repos → direct commit; repo-only → branch + PR, or authorized direct push), and each `agents/<name>/` folder is seeded in the canon (the one sanctioned cross-folder write — enrollment seeding). Targets need no clone up front: their canon skills self-heal it on first use. Idempotent — already-enrolled agents are counted and untouched, so re-running aligns only the remainder.

## Composing skills (hierarchical playbooks)

**Compose, don't copy.** When a skill needs work another skill already does, it *invokes that skill by name* — it never inlines the other skill's steps, calls its internal `scripts/`/`reference.md`/templates directly, or paraphrases what it does. The child is the single source of truth for its own behavior; the parent owns only the *orchestration* (which children, in what order, with what inputs). A fix to the child then propagates to every parent automatically, with no edits to the parents. This is what `/sprint` does — it invokes `/claim`, `/autoplan`, `/commit` rather than reimplementing them.

**How:** add `Skill` to the parent's `allowed-tools`; in the body write ``Invoke `/child-skill` `` (leading slash = the entry point). Cross-plugin, namespace it: ``Invoke `/create-agent:custom` ``. Pass inputs the way a user would: ``Invoke `/child-skill <args>` ``.

**Latest vs. pinned.** Call the **unversioned** name (`/child`) to ride the latest version — this is the default and what gives automatic propagation. Pin `/child-vN` *only* when a parent must be insulated from a child's breaking changes.

**Never reach inside a child.** Go through the skill entry point so the child's own setup and guardrails run. Reaching past it (calling its scripts/files directly) reintroduces the drift you were avoiding.

**Composition is a DAG.** No cycles (A→B→A), keep it shallow — the harness won't re-enter a skill that's already running, and every nested skill spends the same context window / 45-minute budget.

**Autonomy is transitive.** An autonomous parent may only compose children that are themselves gate-free. The No-Gates, 45-Minute, and Single-Task rules apply to the *union* of parent + all invoked children, because they all run in one context window — validate the whole tree, not just the parent.

**Compose ≠ install (the two non-violations).** The rule governs *runtime* reuse, and two look-alike patterns are explicitly fine, not copies to refactor: **(1) Install/scaffold** — an `add-*` skill that `cp`s skill files into a *target* agent (`add-pipeline`, `add-memory`, `add-backlog`…) is installing deliverables that must physically live and run in that agent (often a remote with no access to the installer); copying is correct there. **(2) Example ≠ invocation** — an `` Invoke `/x` `` inside a code fence, in a skill whose job is to *generate* skill text (`create-playbook`, `adjust-playbook`), is documentation, not a call, and needs no `Skill` tool. A real violation is a skill that *executes* `` Invoke `/x` `` — only those must carry `Skill` in `allowed-tools`.

## How It Works

**Business metrics — declare, record, read (trinity-enterprise#476):** an agent declares its KPIs once in `template.yaml metrics:` (name, type, `cadence`, optional `direction` / `aggregation` / `dimensions`; Trinity reads the block into a per-agent registry), its `/update-dashboard` playbook records the numbers it writes to `dashboard.yaml` as points via the `record_metrics` MCP tool (the only write path — validated against the declaration, idempotent, all-or-nothing), and the platform reads them back with one stale rule (no point within 2× cadence) on the agent's tiles, `get_metrics`, and any dashboard widget bound with `metric: <name>`. `/create-agent` and `/trinity:create-dashboard` scaffold all three halves; the Dashboard tab's *Update Dashboard* button calls the playbook by that exact name.


**Skill development is the unit of work.** When you create an issue like "improve claim flow to show skill file path", `/groom` tags it `skill:claim`. `/roadmap` surfaces it alongside all other `skill:claim` work. `/autoplan` reads `.claude/skills/claim/SKILL.md`, identifies what changes, and flags risks. `/commit` writes `[claim]: show skill file path on claim (closes #N)`.

`/work-loop` is the autonomous sprint — but it skips `skill:*` issues since modifying SKILL.md files requires the interactive wizard tools. Those stay in `/sprint`.

**Trinity scheduling, in one line:** a schedule should call a single playbook and nothing else — business logic belongs in the playbook, so the cron prompt stays a bare skill invocation and behavior changes are edits to the playbook, never the schedule.

**Long-running tasks, in one line:** a **headless/scheduled run is one agent turn** and cannot host a job past the **~10-min synchronous Bash ceiling** — past it the harness auto-backgrounds the job and the turn ending kills it (fires `killed`, not `completed`; background *subagents/forks* are waited for since Trinity v0.9.0/trinity#2127 — bounded by the execution timeout — background *shell jobs* never are; streaming output changes nothing — the separate no-output watchdog watches `mcp__*` tools only, 1800s default — and the monitor/re-invoke model is interactive-only). So anything longer (index rebuild, bulk embedding, big migration) runs as an **OS-level cron/systemd/sidecar** writing a done-marker, and the run only triggers it and **verifies the artifact moved** (mtime + count, never an exit code / `business_status`). `/create-playbook` carries the rule as a Design Constraint; `/add-pipeline` keeps heavy compute out of the heartbeat turn.

## Source

This plugin consolidates:
- playbook-builder (create-playbook, adjust-playbook)
- file-indexing, brain-memory, json-memory, workspace-kit (memory templates)
- github-backlog (backlog workflow)
- project-planner (project-plan — rewritten 2.0 as the planner of the project-management family; the original is frozen as project-plan-v1)
