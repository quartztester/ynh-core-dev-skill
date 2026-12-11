# Eval harness

Prompts, assertions and the regex grader used to validate this skill.

## Layout

- `evals.json` — 12 prompts: CLI/actionsmap, bash helpers, i18n policy,
  branch/commit/PR workflow, cross-repo portal impact, admin toolchain,
  config-panel forms, v1-helper retirement, dev-loop restart, ssowat conf
  ownership, and a multi-repo bug-planning case (PR split + landing order +
  validation-cell enumeration)
- `grade.py` — grades answer files into per-run `grading.json`
  (`text`/`passed`/`evidence` fields, summary block with pass_rate)

## Running

Each prompt runs twice — once with the skill installed, once without — in
isolated agents that save their full answer to:

    <workspace>/iteration-N/eval-<name>/{with_skill,without_skill}/run-<M>/answer.md

Then:

    python3 grade.py <workspace>/iteration-N

Benchmark aggregation and the review viewer come from the
[skill-creator](https://github.com/anthropics/skills/tree/main/skill-creator)
tooling (out of scope here).

## Isolation rules (a violated one voided a result)

Backtest/eval agents must see ONLY their assigned tree. A closed-PR backtest
case was invalidated when an agent diffed a pre-existing clone elsewhere in
the workspace that happened to contain the fixed line — an oracle. Wall
agents from all other clones, cached ground-truth JSON, and prior eval
workspaces; name those exact paths as off-limits in the task context, and
verify the pre-fix tree with a reverse-grep of the fix's distinctive lines
before dispatching. NOTE: git worktrees share the object DB and remote refs
— `git log --grep` inside one surfaced a later fix's commit subject. For
full isolation export the tree with `git archive <sha> | tar -x` and forbid
git entirely.
Dispatch prompts for eval runs must be copied VERBATIM from evals.json —
one hand-paraphrased prompt invalidated two graded assertions (checks
tested a scenario the agent was never given). Symptom reports for backtest
cases must be written from the FULL PR title and the PR body after skimming
the diff's intent — one report fabricated from a truncated title described
the opposite of what the PR fixed, voiding the case (SSOWat#191: merged fix
blocked redirects TO unmanaged domains; report claimed unmanaged-domain
requests were swallowed).

## Closed-PR backtest, Dec 2026 (backtest2 + backtest3)

Eleven valid cases (one voided per above): agents investigated
`merge_commit^1` trees of real merged fixes across all five core repos.
Root cause found 11/11 with code access (vs 0/4 in blind from-report plans) —
this is what motivated validation-checklist Q8. Fix design: 6 matched the
maintainer (3 byte-level, incl. a Lua clear_headers restructure planned
verbatim), 2 chose a valid but different layer, 2 over-reached
(wire-format change / shared-machinery guard) where the maintainer patched
in place — encoded as the blast-radius rule in SKILL.md. One case
(moulinette umask) diverged on the library/app boundary — encoded as the
moulinette-parameter rule. One case flipped the other way: the agent's
autofill fix avoided the landmine that the MERGED admin#673 submit-sync loop
later sprouted as the #679 checkbox regression.

## Eval sweep iteration-2, Dec 2026 (with-skill only)

All 11 evals (incl. new eval-10 multi-repo redirect plan), verbatim
evals.json prompts, offline (no browsing/VMs): **54/55 assertions**.
The one FAIL — agent cited the skill's own merged-PR-style note instead of
running `gh pr list` — became the "check, don't quote the snapshot" wording
fix. Iteration-1 was 47/47 on softer assertions; discriminating power now
comes from backtest-derived checks (blast radius, library boundary,
freshness-probe execution, disclosed skip matrices).

## Backtest4: 30-case stratified sweep, Dec 2026

Thirty merged PRs (10 core / 6 moulinette / 6 SSOWat / 5 admin / 3 portal,
2018-2026), `git archive` trees, hardened isolation wording, symptom reports.
Verdicts: **11 match** (several byte-level: SSOWat clear-headers-era regex
class, HMAC hex-parse, font urls, cookie json round-trip, php-version sweep,
purge modal, autocomplete props), **16 partial** (root cause right in the
tree, merged scope different — merged fixes are frequently narrower than
titles suggest: comment-only edits, copy tweaks, an append-flag where agents
design a config system), **3 void** (2 reports synthesized from truncated
titles described phantom scope; 1 oracle-fetch, recovered as a match on
hardened rerun). Root cause identification in-tree: airtight in every
measurable case, including three where the agent correctly rejected the
report's own diagnosis as a red herring. Harness lessons (report authoring,
never truncate ground-truth patches, stratify synthesized-report cases) are
in the isolation notes above and the closed-pr-backtesting skill.

## v1.0.0 results

- 28 graded runs across 2 models (glm-5.3-w4a8, qwen3-8-flash-next)
- with-skill: 100% of substantive checks on every run
- baseline (no skill): 91.4-95%, every failure a fact this skill encodes
  (Weblate locale policy, bash quoting, `subsystem:` commit prefix,
  `dev` merge target)
- final 20-run with-skill suite: 97/97 checks, stddev 0.0
- two runs exposed real errors that were fixed before release:
  docs' "merged in unstable" (no such branch; PRs target `dev`) and
  actionsmap help-string conventions
