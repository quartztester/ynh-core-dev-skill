# Validation questions — answer for any change, any repo

Not a list of known pitfalls: a fixed set of questions. The agent's job on
every change is to answer each with evidence gathered in the current
session, and to state which cells were skipped. "I observed no
failure" is not an answer — an untested cell is unknown, not passing. Fill
gaps by testing; never by widening the claim (a change verified at one
point of the space is verified at that point only). Feed the answers (or the
skip list) into the PR body so reviewers see the gaps too.

1. **Flow.** Which end-to-end flow(s) from architecture.md does this code
   sit inside? Did you exercise the flow through every actor in it, not
   just your repo in isolation? Behaviors involving more than one actor
   (redirects, auth, retries, progress events) fail in the handoff between
   two emitters — a single-hop test cannot see it; test two hops.

2. **Input space.** List every input that decides what this code does —
   request params, host/URL, cookies, storage flags, API responses,
   settings, absent/malformed/stale variants. Each needs at least two
   observed values, including the degenerate one. Two lines of enumeration
   here beats twenty scenarios that all exercise the same cell.

3. **Machine state.** Which box did you observe: fresh install vs box
   carrying pre-existing state vs mid/post-migration? Which Debian
   release(s)? Which domain topology (single vs multi-domain; host being
   visited ≠ main/portal host)? A change verified on one point of this
   space is verified at one point, not in general — reviewers and bug
   reporters live on the other points.

4. **Consumers.** Who reads what you changed? The architecture.md
   contract table lists the edges (actionsmap→frontends, helpers→core
   Python→apps, LDAP→mail/portal, events→admin UI). Grep the org for real
   callers; treat anything app-facing or URL-facing as public API.

5. **Reproduction.** Can you show the old behavior failing AND the new one
   passing, same machine, this session? If a report describes an
   environment you don't have, rebuild *their* environment before saying
   "cannot reproduce" — reports state their topology in words.

6. **Adjacent hazards.** Anything you notice on the code path you changed
   — even a hazard you correctly leave unfixed for scope discipline — is a
   test cell, not a footnote. Looping/handoff hazards in particular: if
   your review comment can describe the loop, you can write its test.

7. **Cited claims.** Every factual claim the change or its PR/commit text
   makes (paths, flags, file names, behavior) must have a source you read
   now, this session. Claims without a fresh source are hypotheses — say
   so in words instead of asserting.

---
Evidence for why these seven, not more: 2026 mining of YunoHost core
reviews/PRs/issues (recover the dated snapshot with
`git show 1a36a76:references/review-patterns.md`; the throwaway gh-api
mining scripts were not committed) — the year's reverted PRs, top reviewer
objections, and every filed regression reduce to skipped cells in questions
2–3, missed handoffs in 1, unenumerated consumers in 4, and ungrounded
claims. The specifics rotated; the question shapes did not.
