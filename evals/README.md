# Eval harness

Prompts, assertions and the regex grader used to validate this skill.

## Layout

- `evals.json` — 11 prompts: CLI/actionsmap, bash helpers, i18n policy,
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
