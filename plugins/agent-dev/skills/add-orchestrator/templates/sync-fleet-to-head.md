---
name: sync-fleet-to-head
description: Ensure every fleet agent on Trinity is running its GitHub HEAD, non-destructively (never discards local changes). Scope comes from the orchestration narrative — only agents declared in fleet/orchestration.md + fleet/system-map.yaml are touched.
when_to_use: When you want to verify or bring the fleet's Trinity agents up to their appropriate GitHub HEAD after upstream changes — "check the agents are on latest", "sync the fleet to HEAD", "are any agents behind their repo", periodic fleet git hygiene. Pull-only and non-destructive; it never force-resets and never pushes.
automation: gated
argument-hint: "[--autonomous] [agent ...]"
allowed-tools: Read, Grep, Skill, AskUserQuestion, mcp__trinity__list_agents, mcp__trinity__get_git_sync_state, mcp__trinity__get_git_status, mcp__trinity__git_pull, mcp__trinity__chat_with_agent, mcp__trinity__get_git_log
effort: high
user-invocable: true
metadata:
  version: "1.12"
  created: 2026-07-01
  author: orchestrator
  changelog:
    - "1.12: Trinity 1.1.0 truth sync — the clean-pull rules now name 1.1.0 as the base image that keeps local edits and reports kept_local_files"
    - "1.11: Platform-truth sync (Trinity dev fa82382f0, after v1.0.5; worded to hold on v1.0.5 too) — on an agent rebuilt onto the base image of the first release after 1.0.5, `clean` sets uncommitted edits aside and puts them back itself, and where the local edit and the update changed the same lines it keeps the local file and still answers success: a non-empty `kept_local_files` is a conflict (the update for those files did not land), never a clean pull; a new 409 names files created locally that the update would overwrite (ent#1414). The `unstaged changes` refusal stays for older images"
    - "1.10: Platform-truth sync (Trinity dev 7820af28, 1.0.5-rc2; worded to hold on v1.0.0 too) — a tag-pinned agent refuses every pull with 400 and is listed as pinned, never forced (trinity#4470); an identical repeat replays only within the same turn"
    - "1.9: Trinity 1.0.0 truth sync (v1.0.0 ef8112ee8) — under an agent key (the scheduled headless run) owning or sharing an agent grants nothing: `get_git_*` / `git_pull` reach only self and agents behind a permission edge from this one (MCP access gate + backend reach, ent#629), and `list_agents` returns only that reach (trinity#3810). A narrative agent missing from `list_agents` is reported as \"out of reach (no edge)\", not \"declared but not running\"; a missing edge is named as a structural denial cause beside the access-loss pattern. A person's key keeps the owner/sharee rule"
    - "1.8: Platform-truth refresh (Trinity dev ed5904906, 1.0.0-aws.2) — git_pull 409 agent_busy (the agent's own sync cycle holds the repo lock, likelier since the ent#703 pull loop) is a retry-later, not a conflict; get_execution_result takes agent_name + execution_id; the queued_timeout reason follows the delegation contract"
    - "1.7: Ahead is a finding, not a footnote — universalized from the production orchestrator (field lesson 2026-09-24): an audit found 40 commits on 10 agents that existed only on container disks, every one of them an agent this run had listed under 'Left ahead' each morning for weeks, which read as normal until it was a data-loss report. Ahead > 0 is now a needs-attention line with the commit count and the age of the oldest unpushed commit (get_git_log), confirmed over get_git_status before reporting (the sync-state row is a cache that has been wrong both ways); diverged/ahead agents lead the report and age over 24 h is red. Still pull-only — the push half is the agent's own."
    - "1.6: A null ahead/behind count is unknown, never at-HEAD — Trinity now reports a count it cannot compute (no upstream, detached HEAD) as null instead of 0, and measures the working tuple against the agent's own branch whatever it is named (#2105)."
    - "1.5: Permission denials are a regression signal, never a scope boundary — universalized from the production orchestrator (field lesson 2026-08-17, closing the issue #5 back-flow gap once more): a key that loses read access to an agent used to make that agent silently disappear from the run ('nothing to pull' over a shrinking reachable set), and in one fleet ~10 agents went unsynced for six weeks that way — the losses clustered around container recreations, nobody revoked anything on purpose. New rule block after Step 3: every narrative-scoped agent is attempted every run (no known-denied skip list, ever), each denial is classified covered-by-another-tier / covered-by-nobody and named with the verbatim error, and a previously-denied agent that becomes reachable is reported FIRST and loudly because nothing else in the fleet watches for it. Optional tiering documented: where one key cannot read the whole fleet, a second agent runs this same playbook for its own group, earlier, with intentional overlap (pull-only is idempotent) — tiers are declared in the fleet narrative, never hard-coded here. Report section and the Error Recovery row updated to match"
    - "1.4: `--autonomous` run mode (new Run modes section) — back-ported from the production orchestrator (issue #5). A gated skill on an unattended cron otherwise blocks on an approval prompt nobody sees and burns its whole timeout; the mode makes the cron message the bare call `/sync-fleet-to-head --autonomous`. It relaxes nothing safety-relevant: the pull ladder stays clean → stash_reapply, force_reset/reset_to_main_preserve_state stay forbidden, and a non-trivial conflict is never guessed — it becomes a needs-attention line. Auto-proceeding past Step 4 is safe precisely because every action below it is non-destructive by construction — that invariant earns the mode, not convenience. The bundle-wide convention this instantiates is tracked in issue #6"
    - "1.3: Error Recovery row for the 400 submodule-fetch failure — `git pull --rebase` fetches submodules and fails on an unmounted one, and MCP `git_pull` has no `--no-recurse-submodules`; flag as needs-attention with a direct-Bash workaround, do not retry"
    - "1.2: Distinguish two 409 subtypes from `clean` — 'unstaged changes' (dirty tree → escalate to stash_reapply) vs 'unmerged files' (pre-existing conflict state; stash_reapply also fails → go straight to Step 6); Error Recovery rows for both"
    - "1.1: Operational note — `get_git_sync_state` lags after `git_pull` (persisted cache, not live); confirm the real post-pull HEAD via `get_git_status`; Final Step verification updated accordingly"
    - "1.0: Initial version — narrative-scoped fleet HEAD sync; non-destructive pull ladder (clean -> stash_reapply), stash-reapply-warning detection, trivial-conflict union-resolve via chat_with_agent, ahead/no-repo/out-of-scope handling; two approval gates"
---

# Sync Fleet to HEAD

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `sync-fleet-to-head vX.Y — recent: <summary>`. Then proceed.

## Purpose

Bring every **fleet** agent deployed on Trinity up to its **appropriate GitHub HEAD**, while **never destroying local changes**. "Which agents" is decided by the **orchestration narrative**, not by a raw Trinity listing: the roster in `fleet/orchestration.md` (§3 Nodes) and the machine-readable `fleet/system-map.yaml` define scope. An agent that is live on Trinity but absent from the narrative is reported, not pulled.

This is **pull-only and non-destructive**. It uses `clean` then escalates to `stash_reapply`; it **never** uses `force_reset` / `reset_to_main_preserve_state`, and it **never pushes**. Agents that are *ahead* of their remote (unpushed local commits) are flagged and left untouched.

ultrathink — git edge cases (rebase-vs-dirty-tree, partial stash pops, real merge conflicts, per-agent key scope) are the whole point of this playbook. Reason about each agent's state before acting; when in doubt, stop and preserve.

## State Dependencies

| Source | Location | Read | Write |
|---|---|---|---|
| Orchestration narrative (scope + intent) | `fleet/orchestration.md` | ✓ | |
| System map (nodes: `ref`, `source`) | `fleet/system-map.yaml` | ✓ | |
| Live Trinity agents | `mcp__trinity__list_agents` | ✓ | |
| Per-agent git state | `mcp__trinity__get_git_sync_state`, `get_git_status`, `get_git_log` | ✓ | |
| Agent workspaces (remote) | `mcp__trinity__git_pull` (pull only) | | ✓ |
| Conflict resolution (remote) | `mcp__trinity__chat_with_agent` | | ✓ |
| System map refresh (when stale) | `/discover-agents` | | ✓ (writes `fleet/system-map.yaml`) |

## Prerequisites

- Trinity MCP (`trinity` server) reachable and callable (`mcp__trinity__*`).
- `fleet/orchestration.md` and `fleet/system-map.yaml` exist. If the map is missing or clearly stale versus live Trinity, refresh it first (see Step 1 — composes `/discover-agents`).
- A Trinity key with scope to read git state and pull for the in-scope agents. **Under an agent key** — the scheduled headless run on a deployed orchestrator — that means an `agent_permissions` edge from this agent to each in-scope agent: `get_git_*` and `git_pull` reach only self and permitted agents (ent#629), and owning or sharing an agent grants an agent key nothing. Under a person's key (an interactive local session) the owner/sharee rule still applies — some agents may be owned by **teammates** and are reachable when shared. Insufficient scope → skip that agent and flag it, never fail the whole run.

## Composes

- `/discover-agents` — rebuilds `fleet/system-map.yaml` from `fleet/sources.yaml` and live Trinity. Invoked only when the map is missing or stale; this playbook otherwise **reads** the map, it does not regenerate it.

## Run modes

Two modes. The mode comes from `$ARGUMENTS` — never from prose in a caller's message.

| mode | trigger | approval gates | on non-trivial conflict |
|---|---|---|---|
| **interactive** *(default)* | `/sync-fleet-to-head` | Step 4 (plan) + Step 6 (conflicts) | stop and hand to the human |
| **autonomous** | `/sync-fleet-to-head --autonomous` | none — never calls `AskUserQuestion` | skip that agent, report as needs-attention |

Bare agent names restrict scope to that subset.

### Autonomous mode contract

Auto-proceeding is safe here for one specific reason: **every action this playbook takes is non-destructive by construction.** That invariant is what earns the mode, and autonomous mode does not relax any part of it.

1. **Never call `AskUserQuestion`.** Step 4 becomes log-the-plan-and-proceed; Step 6's gate becomes skip-and-report.
2. **The pull ladder is unchanged:** `clean` → `stash_reapply`, nothing further. `force_reset` and `reset_to_main_preserve_state` remain forbidden in every mode.
3. **Never guess a conflict resolution.** Trivial union-mergeable files (`.gitignore`, lock files, append-only manifests) may still be resolved per Step 6. Anything else — source, semantic config — is left alone: the local work stays safe in the stash and the agent becomes a needs-attention line.
4. **Never push to an agent repo, never commit on an agent's behalf** (true in both modes).
5. **Report** per-agent outcome — in-sync / pulled / dirty-skipped / conflict / permission / error — and list every agent whose git state needs a human clearly as needs-attention. Do not "fix" a broken git state destructively.

This is the per-skill instance of a bundle-wide `--autonomous` convention (issue #6).

## Process

### Step 1: Load scope from the narrative

1. Read `fleet/orchestration.md` (§3 Nodes) for the human-facing fleet roster and intent.
2. Read `fleet/system-map.yaml` `agents:` block — the machine-readable roster. For each entry derive:
   - **`trinity_name`** = the deployed name to act on. It is the `deployed_name` field if present, else the last path segment of `ref:` (e.g. `trinity://default/researcher-prod` → `researcher-prod`). The map key is the *logical* name; the deployable Trinity name lives in `deployed_name`/`ref:`. Always act on `trinity_name`.
   - **`repo`** = `source:`/`github_repo:` — if it starts with `github:` the agent is GitHub-backed (strip the prefix → `Org/repo`); a local path (`../…`, `/…`, `~…`) or non-github source means **no repo → skip with a note**.
3. **Freshness check:** if `fleet/system-map.yaml` is missing, or its `agents:` set diverges materially from `list_agents` (Step 2), invoke `/discover-agents` to refresh, then re-read. Do not hand-edit the map.

The set of `trinity_name` values with a `github:` source is the **in-scope candidate list**. Nothing outside this list gets pulled.

### Step 2: Reconcile with live Trinity

Call `mcp__trinity__list_agents` once. Join to the narrative roster by `trinity_name` and partition:

- **In-scope + GitHub-backed + live** → survey for HEAD (Step 3).
- **No repo** (local template / system agent) → skip; list under "no repo".
- **Live but not in the narrative** → **out of scope**; list under "on Trinity, not in fleet narrative" and suggest `/discover-agents` if it should be adopted. Do **not** pull it.
- **In narrative but not in the list** → under a person's key: drift, flag under "declared but not running". **Under an agent key the list is this key's reach** (self, permission edges, spawned — trinity#3810), so an absent agent may be live and merely edgeless: flag it under "out of reach (no edge)" with the fix (an admin adds the edge from this agent), never as not running.

### Step 3: Survey git state (read-only)

For every in-scope + GitHub-backed agent, call `get_git_sync_state` (compact — gives `ahead_working` / `behind_working`). Run them in parallel. Prefer `get_git_sync_state` over `get_git_status` for the survey — `get_git_status` can return enormous change lists (committed cache dirs, todos) that add nothing here. Classify each:

- **at-HEAD** — behind 0, ahead 0 → no action.
- **behind** — behind > 0, ahead 0 → will pull.
- **ahead** — ahead > 0, behind 0 → **unpushed local commits = work that exists only on a container disk**. Do **not** touch (pushing is out of scope for this run), but it is a **finding**: confirm the count over `get_git_status`, take the oldest unpushed commit's date from `get_git_log`, and carry both into the report as needs-attention (ahead > 0 for more than 24 h is red).
- **diverged** — ahead > 0 and behind > 0 → attempt non-destructive pull; likely needs manual resolution (Step 6).
- **unknown** — `ahead_working` or `behind_working` is `null` (no upstream, detached HEAD — the platform reports a count it cannot compute as `null`, never 0) → flag, do not pull, never count as at-HEAD.

**Permission denials are a regression signal, never a scope boundary.** A `get_git_*` denial on an in-scope agent does not remove it from scope — not this run, not the next. Keys lose access without anyone deciding it (the losses cluster around container recreations and re-shares), and under an agent key a **missing permission edge** is a structural cause of its own — no edge, no reach, whatever the ownership, and a run that quietly reports "nothing to pull" over a shrinking reachable set is exactly how a fleet ends up with agents nobody has synced for weeks. So:

- **Attempt every narrative-scoped agent, every run.** Never keep a "known-denied" skip list — a denial that is attempted again self-heals the moment access is restored, with no code change.
- **Classify each denial, never omit it:** *denied, covered by another tier* (another agent runs this same playbook over that group — say which), or *denied, covered by nobody* — name it every run, with the verbatim error.
- **A previously-denied agent that becomes reachable is reported FIRST, and loudly.** It is the only signal that the permission regression is fixed; nothing else in the fleet is watching for it.
- **Tiering (optional).** When one key cannot read the whole fleet, a second agent runs this same playbook for its own group, scheduled earlier so this run observes the post-tier state; overlap is intentional redundancy (pull-only is idempotent). Tiers are declared in the fleet narrative (`fleet/orchestration.md`), never hard-coded in this skill.

### Step 4: Present the plan — [APPROVAL GATE — interactive mode only]

**Autonomous mode:** print the same table to the run result, then proceed to Step 5 without asking. Every action below is non-destructive (Run modes item 2).

Show a single table and wait for approval before any pull:

```
agent (trinity)          repo                          behind  ahead  planned action
researcher-prod          your-org/researcher             2      0     pull -> HEAD (non-destructive)
analyst-prod             your-org/analyst               29      0     pull -> HEAD (non-destructive)
writer-prod              your-org/writer                 0      2     NONE (unpushed commits — flag only)
scheduler                (local template)                -      -     skip (no repo)
some-other-agent         (not in narrative)              -      -     skip (out of scope)
```

State plainly: pulls are non-destructive (never force-reset, never push); ahead agents are left alone. Get a yes before mutating. If there is nothing to pull, report and stop here.

### Step 5: Pull behind/diverged agents (non-destructive)

For each agent to pull, walk this ladder — stop at the first success:

1. `git_pull(strategy: "clean")`.
   - Success with no `kept_local_files`, or an empty one → done for this agent.
   - **Success with a non-empty `kept_local_files`** (an agent on a Trinity 1.1.0 or newer base image) → not a clean pull. `clean` set the uncommitted edits aside, pulled and put them back, and for each listed file the local edit and the update changed the same lines, so the **local version was kept and the update's version did not land** (it is in `origin/<branch>`). Record the paths and go to Step 6 with them; never count this agent as at HEAD for those files.
   - **409 "cannot pull with rebase: You have unstaged changes"** (an agent on a base image older than Trinity 1.1.0) → there `clean` is a plain rebase and refuses on a dirty tree. This is expected; escalate to step 2. Nothing was changed.
   - **409 "The update would overwrite files you created: …"** → a file created locally and never committed has the same path as one the update adds. Nothing was changed, and `stash_reapply` meets the same collision. Go to Step 6 with the named paths (move or rename is a person's call unless the file is trivial).
   - **409 `agent_busy` ("Repository busy: auto-sync or git maintenance in progress")** → the agent's own sync cycle holds the repo lock — not a conflict. Retry once later in the run; still busy → list the agent as skipped-busy.
   - **400 "This agent is pinned to a tag or commit (detached HEAD) … Nothing was changed"** → the agent was created from `github:owner/repo@<tag>` (Trinity 1.0.5+) and is never pulled — expected, not a failure. List it as pinned; moving it means re-creating it at the new tag. Never `force_reset`.
   - **409 "Pulling is not possible because you have unmerged files"** → pre-existing conflict state in the working tree (UU/AA/DD entries from a prior failed merge or stash pop). `stash_reapply` will also fail here (`git stash` refuses with unmerged files). Skip step 2 and go directly to Step 6. Call `get_git_status` first to identify the conflicted paths.
2. `git_pull(strategy: "stash_reapply")` — stashes local changes, pulls, reapplies.
   - `success: true` with **no** warning → done; local changes preserved.
   - `success: true` **with `"Could not reapply local changes"`** in the message → the stash pop hit a conflict. **The local changes are NOT lost** (retained in the stash + left as conflict markers), but they are not applied. Go to Step 6. **Do not** treat this as clean success.
   - 409 real merge conflict → Step 6.

**Never** call `git_pull(strategy: "force_reset")` and **never** call `reset_to_main_preserve_state` — both discard local history. If a divergence genuinely can't be resolved non-destructively, hand it to the human (Step 6); do not force.

### Step 6: Conflict handling — [APPROVAL GATE for anything non-trivial — interactive mode only]

Call `get_git_status` for the agent and find unmerged paths (`UU` / `AA` / `DD`).

- **Trivial, union-mergeable files** — `.gitignore`, lock files, append-only logs/manifests: resolve by keeping **both** sides (dedupe, drop nothing unique) via `chat_with_agent`, then `git add` the file. Only after confirming **no** unmerged paths remain, `git stash drop` the auto-stash. **Never drop a stash that did not fully apply.** Delegation shape that works:

  ```
  chat_with_agent(
    agent_name=<trinity_name>, parallel=true, allowed_tools=["Bash"],
    message="Resolve the `.gitignore` merge conflict by keeping the union of both
             sides (remove <<<<<<< / ======= / >>>>>>> markers, keep every unique
             line). git add it. Confirm no remaining UU/AA/DD paths. Only then
             `git stash drop` the top 'auto-stash before pull' entry. Do NOT commit
             or push. Leave untracked files untouched. Print final `git status --short`,
             `git rev-parse --short HEAD`, and `git stash list`.")
  ```

- **Non-trivial conflicts** (source code, semantic config) → **STOP for this agent.** Do not guess a resolution. Report the conflicted files; the local work is safe in the stash. This is the gate — hand it to the human. Move on to the remaining agents. **Autonomous mode:** identical behaviour, minus the prompt — the agent becomes a needs-attention line in the run result.

Never `git commit` or `git push` during resolution unless the user explicitly asks.

### Final Step: Verify and report

Re-call `get_git_sync_state` for each acted agent. **Note:** the sync-state row can lag after a pull (it's a persisted cache, not live). If it still shows `behind_working > 0`, fall back to `get_git_status` to confirm the actual HEAD commit SHA and `behind: 0`. Trust `get_git_status` over `get_git_sync_state` for post-pull verification. Then report a compact before → after summary:

- **Pulled to HEAD:** agent → new short SHA.
- **Already at HEAD:** count / list.
- **NEEDS ATTENTION — diverged / ahead (unpushed commits):** first in the report, never last. One line per agent: `agent  +N unpushed  oldest <date> (<age>)  [+ behind M]`. Age over 24 h is red. This run never pushes; the fix is the agent's own push path (its Stop hook / the platform's git sync) or a human recovery-branch push — say which is missing. Do not write "by choice": nobody chose it.
- **Conflicts:** resolved (how) vs handed back (which files).
- **Skipped:** no-repo agents; out-of-scope (not in narrative) agents; declared-but-not-running drift.
- **Newly reachable:** any agent denied on the previous run that answered this time — first line of the report, not a footnote.
- **Permission-denied (regression watch):** every agent the key couldn't read/pull, with the verbatim error and its coverage — *covered by <tier agent>* or *covered by nobody*. Never omitted, never moved out of scope.

## Completion Checklist

- [ ] Scope was taken from `fleet/system-map.yaml` / `fleet/orchestration.md`, not a raw `list_agents` sweep.
- [ ] Every in-scope GitHub-backed agent surveyed; classified at-HEAD / behind / ahead / diverged.
- [ ] Plan approved at the gate before any pull.
- [ ] Behind agents pulled via the non-destructive ladder; no `force_reset`, no `reset_to_main_preserve_state`, no push.
- [ ] `stash_reapply` "could not reapply" warnings detected and routed to conflict handling (not mistaken for clean success).
- [ ] No stash dropped unless its changes fully reapplied and staged.
- [ ] Non-trivial conflicts handed to the human, not auto-guessed.
- [ ] Ahead / no-repo / out-of-scope / drift all reported.
- [ ] Every permission denial named with its coverage; any newly-reachable agent reported first.
- [ ] Post-pull `behind_working == 0` verified for every acted agent.

## Error Recovery

| Situation | Action |
|---|---|
| `fleet/system-map.yaml` missing or stale | Invoke `/discover-agents` to (re)build it, then re-read. |
| `get_git_*` permission denied for an agent | Insufficient key scope for this run — keep the agent in scope, record the verbatim error, classify covered-by-tier / covered-by-nobody, continue. Never add it to a skip list; attempt it again next run so restored access self-heals. |
| `clean` returns 409 "unstaged changes" | Expected on a dirty tree for an agent on a base image older than Trinity 1.1.0 (there clean = rebase). Escalate to `stash_reapply`. |
| `clean` succeeds with a non-empty `kept_local_files` | Newer base images: the local version of those files was kept and the update's did not land. Treat as a conflict — Step 6 with those paths; report the agent as needs-attention, not at HEAD. |
| `clean` returns 409 "would overwrite files you created" | A locally created file collides with an incoming one; nothing changed. Step 6 with the named paths; never `force_reset`. |
| `clean` returns 409 "unmerged files" | Pre-existing conflict state — `stash_reapply` also fails. Go directly to Step 6: call `get_git_status` to identify conflicted paths; non-trivial files → flag for human, do not auto-resolve. |
| `git_pull` returns 400 "pinned to a tag or commit" | Expected for an agent created at `@<tag>` — every pull strategy is refused and nothing changed. List it as pinned; re-create it at the new tag to move it. Never `force_reset`. |
| `git_pull` returns 409 `agent_busy` (repository busy) | The agent's own sync cycle holds the repo lock — not a conflict; retry once later in the run, else list as skipped-busy. |
| `clean` returns 400 "Could not access submodule" | `git pull --rebase` tries to fetch submodules and fails when a submodule is unmounted. MCP `git_pull` has no `--no-recurse-submodules` option. Flag as needs-attention; suggest the agent run `git pull --no-recurse-submodules origin main` directly via `chat_with_agent` Bash. Do not retry with `stash_reapply` (same underlying fetch fails). |
| `stash_reapply` success **with** "Could not reapply local changes" | Stash pop conflicted; go to conflict handling. Local work is in the stash — do not drop it. |
| Real merge conflict on non-trivial files | STOP for that agent; report conflicted paths; leave the stash intact for the human. |
| `chat_with_agent` returns `queued_timeout` | The task is still running — poll `get_execution_result(agent_name, execution_id)`; do NOT resend — an identical repeat from the same turn is answered with the original receipt (on newer builds a repeat from a later turn starts the work again), a reworded one runs the work twice. |
| Agent stopped / unhealthy | Skip git ops for it; flag as "not running". |
| Nothing is behind | Report "all in-scope agents at HEAD" and stop — no gate needed. |

## Operational Notes (hard-won)

- **`clean` depends on the agent's base image.** Before Trinity 1.1.0 it is `git pull --rebase`: it refuses on a dirty working tree, and that refusal is safe (nothing changed) and is the trigger to escalate, not an error to surface as failure. From the 1.1.0 base image it keeps uncommitted edits itself and answers success even when it kept a local file over the update — so read `kept_local_files` on every success.
- **`stash_reapply` can "succeed" and still not apply your changes.** Always check the message for the reapply warning.
- **The self-reference:** if this orchestrator is itself deployed on Trinity (often under a different name than this local repo), pulling that entry acts on the **deployed twin**, not this local repo. Resolving its conflicts via `chat_with_agent` is the orchestrator operating on itself — that's expected and fine.
- **Scheduling:** because of the approval gate this can't run fully unattended (it would hang). If you want a cadence, schedule a **survey-only** variant that just reports drift (Steps 1-3), and run the pulls interactively.

## Self-Improvement

After completing this skill's primary task, consider tactical improvements:

- [ ] **Review execution**: New git edge case, MCP behavior, or scope-mapping quirk encountered?
- [ ] **Identify improvements**: Could the pull ladder, conflict triage, or narrative-scope parsing be clearer or safer?
- [ ] **Scope check**: Only tactical/execution changes — NOT the core purpose (narrative-scoped, non-destructive, pull-only).
- [ ] **Apply improvement** (if identified):
  - [ ] Edit this SKILL.md; bump `metadata.version` and prepend a `changelog` entry (newest-first).
  - [ ] Keep changes minimal and focused.
- [ ] **Version control** (if in a git repository):
  - [ ] Stage: `git add .claude/skills/sync-fleet-to-head/SKILL.md`
  - [ ] Commit: `git commit -m "refactor(sync-fleet-to-head): <brief improvement description>"`
