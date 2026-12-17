---
name: add-canon-lint
description: Install deterministic consistency linting into a fleet's shared canon repo — seeds tools/canon-lint/ (stdlib-only Python, no LLM), lint/rules.yaml (severity config), a GitHub Actions workflow that lints every push/PR, and the "Lintable structure" section of CONVENTIONS.md defining the two-zone folder schema (facts.yaml = purely lintable claims, docs/ = prose with a linted envelope). Runs the first lint, offers migration seeding for pre-schema folders, and optionally makes the lint a required PR status check. Targets the canon repo itself, not an agent — run once per fleet; the per-agent gate ships with add-canon ≥1.4 runtime skills (/canon-publish lints before pushing, /canon-doctor verifies the linter).
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion
user-invocable: true
metadata:
  version: "1.3"
  created: 2026-07-29
  author: Ability.ai
  changelog:
    - "1.3: Trinity 1.1.0 truth sync — the push-failure fix covers instances where the Enterprise GitHub App supplies the agent's git token"
    - "1.2: Internal tracking (ent#673, PM standard §16): project-envelope learns `tracking:` — `external | internal`, anything else fails; `epic:` is required only when the project is external (explicit, or no tracking: and a real epic #N); an internal charter's `priority:` must be p1|p2|p3; and an internal project's tasks/T-NNN.md are linted by front matter alone — id equals the file name, id/title/status/owner/priority/updated present, status and priority in the standard's vocabulary, created/updated valid dates; anything else under tasks/ is a layout warning. A pre-#673 charter (epic, no tracking:) lints exactly as before. No new rule key, so no rules.yaml change — the upgrade is the linter file alone"
    - "1.1: projects/ zone (operator rulings R21, 2026-09-10 — one PM standard, two visibility levels — and 2026-09-22 — shared projects at the canon ROOT, written directly by everyone; ent#585) — the linter learns the root projects/<slug>/ zone and gains two rules. project-envelope: every slug folder needs a project.md charter (owner = the steward, which must name an agents/<name>/ folder in the canon — the ownership rule checks it; status in the registry epic's vocabulary active|blocked|needs-decision|paused|pending-verification|done; epic as owner/repo#N — #0 = not yet registered, legal for a scaffold, flagged by reconcile —; valid updated/review_by; tldr) and an optional append-only decisions.md ledger (owner/status/updated/tldr — no review_by, never stale); the charter joins the staleness rule (paused/done exempt); a file dropped directly under projects/ is a layout warning; everything else in a slug folder is unlinted workspace (two-zone rule holds — the linter still never reads past front matter). project-placement (warn): the earlier placement, agents/<name>/projects/<slug>/, is still linted (owner = folder) and each such project warns, pointing at the move. rules.yaml gains project-envelope + project-placement rows; the CONVENTIONS section gains § Projects and the projects/ carve-out. Upgrade path for a live canon (Step 3b): ship the linter and the rules.yaml rows in ONE commit — the old linter rejects an unknown rule key (exit 2). Also: the linter gains `--baseline <report.json>` (the ratchet — exit 1 only on failures absent from a previous JSON report, keyed by rule+path+message, line numbers excluded; pre-existing findings still print, tagged `(baseline)`), and the seeded workflow uses it: `pull_request` = no NEW failures vs the PR base (the base is linted with the PR's own linter + rules), `push` to main = the full report — so a fleet whose canon is already red can gate every PR on not making it redder instead of switching the check off"
    - "1.0: Initial version — deterministic canon linter (9 rules: envelope, fact-schema, key-grammar, one-home-per-key, ownership, staleness, source-resolution, reachability, layout warn) seeded into the canon repo as tools/canon-lint/canon_lint.py + lint/rules.yaml + .github/workflows/canon-lint.yml + CONVENTIONS.md two-zone schema section; strict vs migration (report-only) presets; first-run report; sanctioned migration seeding for pre-schema folders; optional required-status-check branch protection; delivery via direct push or PR"
---

# Add Canon Lint

> ℹ️ **First, set expectations:** before anything else, print one short line with this skill's version and its most recent change — the top entry of `metadata.changelog` above — e.g. `add-canon-lint vX.Y — recent: <summary>`. Then proceed.

Make the fleet's canon repo **mechanically self-consistent**: a deterministic linter — plain Python, zero dependencies, zero LLM — that runs on every push and enforces the two-zone folder schema (`facts.yaml` structured claims + enveloped prose in `docs/`), catches cross-folder fact conflicts, stale canon, ownership violations, and unreachable docs *before* they become drift disputes.

**Division of labor (the design):** the linter on every push = **internal consistency** — grammar, ownership, one-home-per-key, staleness bounds. Each agent's scheduled `/canon-reconcile` = **external truth** — does the fact still match reality? The linter deliberately never judges content; reconcile deliberately never re-derives what the linter already proved.

**Where the gates sit** (own-folder writes are *direct pushes*, so CI alone cannot block them):

| Gate | When | Blocks? |
|---|---|---|
| `/canon-publish` local lint (add-canon ≥1.4 runtime skills) | before every push | yes — the real gate for agent writes |
| `.github/workflows/canon-lint.yml` | every push + PR | red X; backstop for human edits and drift |
| Required status check (optional, Step 6) | PRs to protected branches | yes — for `protocols/` + cross-folder PRs |

This skill targets the **canon repo**, not an agent — run it once per fleet, from the orchestrator, any enrolled agent, or inside the canon repo itself. `/add-canon` installs the layer; this installs its law.

---

## Process

### Step 1: Preflight — locate the canon repo

Resolve the target, first match wins:

1. **Run from an enrolled agent** — `template.yaml` has `x-canon:` → target is the clone at `clone_path` (default `canon/`); if the clone is missing, self-heal it exactly as `/canon-publish` Step 1 does (auth-aware).
2. **Run inside the canon repo** — `agents/` directory and `CONVENTIONS.md` present → target is the current directory.
3. **Neither** — ask for the canon repo ref (`github:Org/repo` → clone to a temp dir, or a local path).

```bash
command -v git     >/dev/null 2>&1 || { echo "git is required"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "python3 is required — the linter and the local publish gate run on it"; exit 1; }
command -v gh      >/dev/null 2>&1 || warn "gh not installed — PR delivery and branch protection (Step 6) will be unavailable"
```

Confirm the target is healthy: `git -C <canon> pull --ff-only` (divergence → stop, same rule as every canon skill). Record the default branch.

### Step 2: Confirm scope

Use `AskUserQuestion`:

**Q1 — Enforcement preset?**
- `Strict` (Recommended for new/small canons) — every rule `fail` (layout stays `warn`); the first CI run goes red until the repo conforms.
- `Migration (report-only)` — every rule `warn`; CI reports everything, blocks nothing. Flip rules to `fail` later by editing `lint/rules.yaml` (one line per rule, via PR).

**Q2 — Delivery?**
- `Branch + PR` (Recommended for adopted/shared canons) — the linting infrastructure lands via review, like any root-file change.
- `Direct push to <default branch>` — fine for a fresh canon or when you own the repo outright.

**Q3 — Branch protection: require the lint check on PRs?** *(only if `gh` is authed and the repo is `github:`)*
- `Yes` — `canon-lint / lint` becomes a required status check on the default branch (needs admin on the repo).
- `Not now` — the workflow still runs and reports; nothing is blocked at merge time.

### Step 3: Seed the linting artifacts (guarded — never clobber)

```bash
SKILL_DIR="<this add-canon-lint skill's own directory>"
cd <canon>

# The linter — one file, stdlib only
if [ ! -f tools/canon-lint/canon_lint.py ]; then
  mkdir -p tools/canon-lint
  cp "$SKILL_DIR/templates/canon_lint.py" tools/canon-lint/canon_lint.py
fi

# Severity config — {{SEVERITY}} = fail (strict) or warn (migration), per Q1
if [ ! -f lint/rules.yaml ]; then
  mkdir -p lint
  sed "s/{{SEVERITY}}/$SEVERITY/g" "$SKILL_DIR/templates/rules.yaml.template" > lint/rules.yaml
fi

# CI workflow
if [ ! -f .github/workflows/canon-lint.yml ]; then
  mkdir -p .github/workflows
  cp "$SKILL_DIR/templates/canon-lint.yml.template" .github/workflows/canon-lint.yml
fi

# CONVENTIONS.md — append the schema/grammar section once
grep -q '^## Lintable structure' CONVENTIONS.md 2>/dev/null || \
  { printf '\n' >> CONVENTIONS.md; cat "$SKILL_DIR/templates/conventions-lint-section.md.template" >> CONVENTIONS.md; }
```

If an artifact already exists but differs from the template (e.g. an older linter), show the diff and ask: update / keep. An update to `canon_lint.py` is safe — behavior is config-driven; `lint/rules.yaml` is **live fleet configuration** and is never overwritten.

### Step 3b: Upgrading a live canon to a newer linter (rule additions)

A newer linter can carry a rule the fleet's `lint/rules.yaml` does not know yet (1.1 added `project-envelope` and `project-placement`). Because `rules.yaml` is never overwritten, do this by hand, and land **both halves in one commit/PR**:

1. Update `tools/canon-lint/canon_lint.py` (Step 3's diff-and-ask) — **preserving any fleet-local edits** the live copy carries (an extra `ALLOWED_TOP` entry, a fleet-specific message); apply the template's delta, don't clobber.
2. Add the new rules' rows to `lint/rules.yaml` under `rules:` (same severity as their siblings — `project-placement` stays `warn`; `warn` first for any rule if the fleet wants a report-only window).
3. Append the new CONVENTIONS subsection (`§ Projects` for 1.1) under `## Lintable structure` when the section is already present — the grep guard in Step 3 only seeds the whole section once, it does not patch it.

Ordering matters: the **old** linter exits 2 on an unknown rule key, and the **new** linter defaults a missing row to `fail` — so a rules.yaml row without its linter breaks CI, and a linter without its row silently enforces at `fail`. One commit, both halves. Then Step 4's first lint shows exactly what the new rule finds; any `projects/<slug>/` folder that predates the rule needs its charter (`project.md`) written by its steward (`/project-init --canon adopt`), and any project still under `agents/<name>/projects/` shows as a `project-placement` warning until it is moved to the root — the linter never scaffolds or moves content.

### Step 4: First lint — the state of the canon, measured

```bash
python3 tools/canon-lint/canon_lint.py --repo .
```

Show the report verbatim. Then interpret it honestly:

- **Clean** → say so; the fleet starts green.
- **Failures in pre-schema folders** (v1 front matter, no `facts.yaml`) → offer **migration seeding** — a sanctioned cross-folder write, same class as enrollment seeding (documented in the CONVENTIONS section): for each folder, scaffold `facts.yaml` with `facts: []`, and port existing front matter mechanically (`status: canonical`, `review_by:` = `verified:` + 30 days, `tldr:` from the first heading; `owner`/`updated` kept). **Never invent fact entries** — mirroring claims into `facts.yaml` is the owner's judgment; leave a one-line note in each seeded folder's report row telling the owner to run `/canon-publish` after declaring facts.
- **Real conflicts** (`one-home-per-key` across folders) → these are the drift disputes the linter exists for; list them and leave resolution to the owners (cross-folder = PR territory). Migration preset keeps CI green meanwhile; strict preset means CI stays red until they're settled — say which applies.

Re-run after any seeding and show the delta.

### Step 5: Deliver

One commit for the whole install: `canon: install deterministic linting (canon-lint) — <strict|migration> preset`.

- **Direct push** (Q2): `git push` from the default branch.
- **Branch + PR**: push `canon/add-lint` and `gh pr create` with the first-run report in the body — reviewers see exactly what goes red.

If this ran from an agent's `canon/` clone, note that the clone is now ahead-of/at HEAD — nothing else to sync.

### Step 6: Branch protection (only if Q3 = Yes)

```bash
SLUG="<Org/repo>"; BRANCH="<default-branch>"
gh api -X PUT "repos/$SLUG/branches/$BRANCH/protection/required_status_checks" \
  -f strict=true -f 'contexts[]=canon-lint / lint' 2>/dev/null || \
gh api -X PUT "repos/$SLUG/branches/$BRANCH/protection" \
  --input - <<'JSON'
{"required_status_checks":{"strict":true,"contexts":["canon-lint / lint"]},
 "enforce_admins":false,"required_pull_request_reviews":null,"restrictions":null}
JSON
```

(The first form updates an existing protection rule; the fallback creates one with only the status check set — it does **not** add review requirements the fleet didn't ask for.) Failure (no admin, API shape) → WARN with the manual path: repo Settings → Branches → require `canon-lint / lint`. Be explicit about the limit: protection gates **PRs**; agents' direct own-folder pushes are gated locally by `/canon-publish` — that's by design, not a hole.

### Step 7: Summary

```
## Canon linting installed → <repo ref> (<strict | migration> preset)

### Seeded
- tools/canon-lint/canon_lint.py        (deterministic, stdlib-only — 11 rules)
- lint/rules.yaml                       (severities — live config, change via PR)
- .github/workflows/canon-lint.yml      (lints every push + PR)
- CONVENTIONS.md § Lintable structure   (two-zone schema + restricted grammar + rule table)

### First run
<folders>/<facts>/<docs> scanned — <n> failures, <n> warnings
<one line per finding class, or "clean">
migration seeding: <n folders scaffolded | none needed | declined>

### Gates
- CI:        <pushed | PR <url>>
- Protection: <required check installed | manual: Settings → Branches | skipped>
- Local:     /canon-publish ≥1.2 lints before every push — fleets on older runtime
             skills get it by re-running /add-canon (or its Step 9 enrollment)

### Next steps
1. Owners of seeded folders: declare your facts — mirror the claims others rely on
   into facts.yaml, then /canon-publish.
2. Resolve any one-home-per-key conflicts via PR between the owning agents.
3. <migration preset only> When the report is quiet, flip lint/rules.yaml to fail (via PR).
4. /canon-doctor ≥1.1 verifies the linter end-to-end from any agent — dispatch it fleet-wide.
```

---

## Error handling

| Situation | Action |
|---|---|
| No canon repo found (no `x-canon:`, not in one, no ref given) | Stop → run `/add-canon` first; this skill installs the law, not the layer |
| `python3` missing | Stop — the linter and the publish gate both need it |
| `pull --ff-only` fails (diverged clone) | Stop, show status — never force; same rule as every canon skill |
| Artifact exists but differs from template | Show diff, ask update/keep; `lint/rules.yaml` is never overwritten |
| Newer linter carries a rule `rules.yaml` lacks | Step 3b — linter + rules row in one commit; CONVENTIONS subsection appended by hand |
| First lint finds cross-folder conflicts | Report as the product working, not an install failure; owners resolve via PR |
| Migration seeding on a folder with unparseable files | Skip that folder, name it in the report — never guess a port |
| Push/PR fails (auth) | Context-aware fix (workstation `gh auth login` · deployed `GH_TOKEN` per add-canon Step 6b, or a token set on the agent itself where the Enterprise GitHub App supplies its git token); commit stays local, say so |
| Branch protection API fails (no admin) | WARN + manual path; everything else stands |
| Canon repo has no `agents/` dir | Exit-2 from the linter — wrong repo; re-check the target |

## Idempotency

Re-running is safe: every artifact is seeded only when absent; `canon_lint.py` updates are diff-shown and asked; `lint/rules.yaml` and CONVENTIONS.md sections are grep-guarded and never overwritten; migration seeding skips folders that already conform; branch protection PUT is idempotent. Re-run after adding folders, after add-canon enrollments, or to roll out a newer linter.
