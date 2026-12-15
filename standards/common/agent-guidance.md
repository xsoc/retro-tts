# Agent guidance

How every agent works in a project, so several can work at once without colliding. The project's
`AGENTS.md` gives its own commands, paths and hotspots.

## 1. Lifecycle of a change

```text
claim → branch from fresh main → small commits → draft PR → check_all.sh on the Mac
      → red-team + security review → judge pass → rebase → re-check → squash-merge → delete branch
```

1. **Claim the work** (§2).
2. **Branch from the latest `main`:** `git fetch origin main && git switch -c <type>/<topic> origin/main`
   (types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`). Use the harness's branch name if it
   gives one. Branches live hours, not days.
3. **Commit in small, coherent steps** with imperative messages.
4. **Open the PR early as a draft** from [templates/pull_request.md](templates/pull_request.md):
   what changed, the issue it closes, how it was checked. The draft is also the claim.
5. **Check, review, merge** (§3, §4).
6. After a merge, start new work from the new `main`; never stack onto a merged branch.

## 2. Claiming work

- Before starting, look at open PRs (drafts too) and issues labelled `in-progress`. If one covers
  the task or touches the same files, don't start a parallel version: pick other work, or comment
  there if you were asked to do this one.
- **To claim:** open a draft PR straight away whose title states the scope, link the issue
  (`Closes #N`), add `in-progress` to the issue and comment with the branch name.
- **Declare hotspot files** (the family conventions list them) in the PR body's first line:
  `Touches: <file> (<what>)`. If another open PR declares the same hotspot, wait for it or keep your
  edit tiny and rebase right after it lands.
- **Release a claim you abandon:** close the draft with a comment and remove `in-progress`. A draft
  with no commits for 24 hours may be taken over: comment first, then branch from `main`. Never push
  to someone else's branch.
- Never claim with a committed lock file; committing it needs a merge, which is the race it would
  prevent.

## 3. Review

Scored against [rubric.md](rubric.md) and [security-rubric.md](security-rubric.md). The author
sends the PR link to the coordinator when `check_all.sh` passes on the Mac, and waits for the
judge's verdict. Every review and verdict starts with the review record header
([templates/review-record.md](templates/review-record.md)).

## 4. Merging and merge races

`main` moves while you work. To merge:

```sh
git fetch origin main
git rebase origin/main        # resolve conflicts, keep your intent
tools/check_all.sh            # again, if the rebase pulled in anything relevant
git push --force-with-lease   # only ever on your own branch
```

- **Squash-merge** with a clean title and summary; `main` gets one commit per PR.
- **Pin the head SHA** (the merge API's `sha` with the full 40-character SHA from
  `git rev-parse HEAD`), so the merge fails rather than merging something unchecked.
- The judge's pass covers one head SHA. A rebase that changes code the review read needs a delta
  re-review; a clean rebase needs only the re-check.
- If the merge is refused because `main` or the head moved: fetch, rebase, re-check, push, try
  again. After three lost races in a row, wait a few minutes.
- **Never** force-push `main`, rewrite another branch's history, merge with a failing check, or merge
  another agent's PR.
- After merging: delete the branch, make sure the issue closed, remove `in-progress`. Something
  future agents need to know goes into the project's `AGENTS.md` in a follow-up PR.

## 5. Build numbers in reports

The owner wants the build number in every update. Report the build number of **your squash commit
on `main`**, as the merge printed it or the project's build-number script reports it for that SHA.
Never count commits yourself: cloud clones are shallow, and the count comes out wrong.

## 6. If `main` is broken

- If your merge broke `main`, **revert first, fix second**: a PR that reverts your squash commit,
  reviewed like any other, then redo the change properly.
- If someone else's merge broke `main` and blocks you, open a revert PR that links the offending PR
  and explains the failure. Don't stack other fixes onto it.

## 7. Privacy and licences

- Never put the owner's name or personal details in commits, PRs, code, comments, docs or assets.
  Use the git identity already configured, and write "the owner".
- Never add a licence or copyright notice to the owner's work unless the owner asks.

## 8. Bugs in dependencies

- Assume a dependency (the engine, a library, a tool) does not accept AI contributions unless it
  says explicitly that it does.
- When you find a bug in one, report it to the owner: what breaks, how to reproduce it, and the
  existing upstream issue if one is already open. Never offer to report it to the maintainers, and
  never open an upstream issue, pull request or discussion yourself.
- When code works around the bug and no upstream issue exists, its comment links the project's
  own issue that tracks the bug ([dev rule 2](dev-rules.md)).

## 9. Changing these rules

The files under `standards/` are a pinned copy and `check_all.sh` fails if they are edited. Propose
a change as a PR to the shared standards repo; projects pick it up through their own pin bump.
