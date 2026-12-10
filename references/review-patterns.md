# What reviews and rejections actually say (mined Dec 2026)

Frequency data from 874 review comments and 123 merged + 21 rejected PRs
(dev base, merged/closed since 2026-01-01) across the five core repos, plus
116 closed tracker issues. Counted by distinct PRs so one mega-thread cannot
inflate a theme. This file states what reviewers repeatedly punish; it is a
dated snapshot — rerun the mining (gh api pulls/comments + search/issues)
before trusting the counts.

## Recurring reviewer objections, by distinct-PR frequency

1. **Pre-existing-install behavior** (10 PRs): the first question on any
   change touching on-disk state, permissions, or migrations is "what
   happens to machines that already exist / on apt upgrade / when this
   migration replays in order". Fresh-instance testing does not answer it.
2. **Debian/channel divergence** (9 PRs): bookworm vs trixie differ in
   real behavior (sshd home-dir permission enforcement, postfix ownership
   warnings); cherry-picks break on the other channel. State combinations
   tested.
3. **Security posture** (5 PRs): two failure modes punished — scattering
   per-call hardening when the concern is general (fix the layer or open an
   issue, don't sprinkle), and loosening permissions without a disclaimer
   for what it repairs on existing boxes (permission-tightening migrations
   carry explicit user-disclaimer i18n keys for a reason).
4. **Ops timing assumptions** (5 PRs): fixes placed in conf_regen hooks are
   rejected as ineffective because regen runs on no schedule; service checks
   must use `systemctl is-active` against the effective (possibly
   instantiated) unit.
5. **i18n keys as product decisions** (4 PRs): reviewer-supplied
   ` ```suggestion ` blocks rewrite user-facing strings — treat wording
   feedback as authoritative, key ids stay lowercase_snake.

## Rejected-PR classes (closed, never merged)

- Drive-by tooling/format config PRs (lint configs, formatter application)
  even from core maintainers — these tooling choices are made centrally.
- Split-nearly-identical PRs (same author filed two KexAlgorithms PRs,
  both closed): one PR, or an issue/RFC first.
- Migration-ordering reworks (delay/re-sequence steps inside the migration
  chain) got close review and closed without merge; migrations are the
  most conservative surface in core.
- Feature requests implemented without upstream sign-off (reverse-proxy
  proxy_protocol, port-resource semantics) sit open then close — open the
  issue/RFC in YunoHost/issues first, land code after.

## Regression reports cluster on the environment axes the skill already
## flags

Closed 2026 regressions concentrate on: point-upgrade channels
(13.0.4→13.0.5 dyndns), Debian-version config formats (dovecot 2.4 sieve
paths), and auth-path multi-domain/topology behavior (postfix auth, portal
redirect loops). No regression this year was a pure logic bug on a single
freshly-installed box — the matrix dimensions in SKILL.md step 6 and the
architecture flows exist because that is where breakage lives.
