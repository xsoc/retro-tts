# Review rubric

Every pull request is scored against this rubric: by its author before asking for review, by the
red-team reviewer and by the judge. Everyone uses the same list, so the bar doesn't move between
rounds or between reviewers. Security has its own rubric, [security-rubric.md](security-rubric.md),
scored by the security reviewer in parallel. The grades and the process below cover both; the
security rubric never restates them.

A project may narrow how a rule is scored in `docs/rubric-local.md` (for example, which
state machines rule 4 covers). It may not add, drop or weaken a rule. A change to a rule is a pull
request to the shared standards, not a local edit.

## 1. The process

1. **Author.** Run `tools/check_all.sh` on the Mac and fix what it reports. The run's log is the
   check (rule 16). Open the PR with the issue it answers linked (rule 1), and say in the body which
   rules don't apply and why (for example "4: no state machine touched").
2. **Round 1: two reviews in parallel.**
   - The **red-team reviewer** scores the PR against every rule in §2, in one pass over the whole
     diff.
   - The **security reviewer** scores it against S1 to S6. A PR that touches no trust boundary and
     whose scanners are clean gets a short "no security surface" report saying why.

   Each finding names the rule, cites `file:line`, says what is wrong and what passing looks like,
   and carries a grade (§3).
3. **Judge.** A separate judge waits for both reports and reads them with the logged `check_all.sh`
   run. It merges findings that point at the same `file:line` and problem. For each finding it rules
   accept or reject and confirms or changes the grade, with one line of reasoning; rejecting a
   security finding always needs that line. It checks every acceptance
   criterion of the issue is covered by a test or a recorded manual check, reading the logged run
   (it never reruns). It spot-checks every "no security surface" report and can send it back for a
   full pass.
4. **Verdict.** One verdict per round, listing accepted findings under two headings, Red-team and
   Security. **Pass** = no accepted blocker from either review: merge. **Fail** = fix every accepted
   blocker and resubmit.
5. **Round 2 on: delta re-review.** Each review checks only that its own accepted blockers were
   fixed properly (at the root, rule 2) and that the fixing lines pass its rubric. A review with no
   accepted findings in round 1 runs again only if the fix touches its area. Nobody re-reviews
   untouched code or raises new findings on it. Nits never trigger another round.
6. **Escalate after two fails.** Rounds are counted per PR: one judge verdict is one round, whichever
   review failed it. A PR that fails two rounds doesn't go round again. Its thread sends it to the
   owner with the disagreement summarised: each open blocker, the author's position, the judge's
   position and the options. The owner's call settles it.
7. **Merge.** Squash-merge with the head SHA pinned, and the review record (§4) on the PR. The merge
   raises the build number; a PR never changes it. Until the shared merge script ships, merge by hand
   as [agent-guidance.md](agent-guidance.md) §4 says.

Should-fix findings are fixed in the same PR when cheap, or become a linked issue; either way they
don't block. Nits are the author's choice.

**The pinned copy.** A PR that changes anything under a project's `standards/` fails with a
blocker unless it is a bump PR: one that only moves the pin with `standards/sync.sh --bump`, so
`VERSION`, `MANIFEST` and the copy all match the new tag, and changes nothing else. A change to
the `source:` line of `standards/VERSION` is a blocker in every PR, bump PRs included.

## 2. The rules

Each rule is pass, fail or n/a. A fail cites `file:line`. "Lint" marks rules that
`tools/check_all.sh` checks mechanically (§5); the reviewer still owns the judgement.

| # | Area | Rule |
| --- | --- | --- |
| 1 | Correctness | Does what the linked issue asks: no more, no less. |
| 2 | Correctness | Fixes the root cause: no workarounds, special cases or suppressed warnings. A suppression that is truly needed links the issue that explains it. *(Lint for the link)* |
| 3 | Correctness | Edge cases and error paths are handled explicitly. |
| 4 | Correctness | State machines match their TLA+ model, which checks clean. |
| 5 | Design | One job per class, scene or module; signals (events) go up, calls go down. |
| 6 | Design | No duplicated logic. *(Lint)* |
| 7 | Design | Public APIs match the technical design; contract changes are approved before the code. |
| 8 | Design | Extensible without edits: new content arrives as data or new nodes, not new branches. |
| 9 | Code quality | Statically typed; names describe themselves. |
| 10 | Code quality | No inline magic numbers; tunables are named in one place. *(Lint)* |
| 11 | Code quality | No comment justifies a hack, a fix that misses the root cause, a dodgy fix or poor code. A comment about a bug or a missing feature that the code works around links a real, open issue or upstream bug. A note on how the engine or a format works by design needs no link. Other explanatory comments are fine. *(Lint)* |
| 12 | Code quality | No dead code, debug leftovers, or TODOs that aren't on the roadmap or tied to an existing issue. *(Lint for TODOs)* |
| 13 | Code quality | No needless allocations, or per-frame work that could be event-driven. |
| 14 | Tests | New behaviour has tests that would fail without it. A bug fix starts with a failing test that reproduces the bug. |
| 15 | Tests | Tests are deterministic, headless and muted. A flaky test gets an issue and is fixed at the root, never retried or muted to get green. |
| 16 | Tests | `tools/check_all.sh` passes on the Mac, shown by its logged run for the PR's head commit. |
| 17 | Process | One concern per PR. |
| 18 | Process | Findings are graded blocker / should-fix / nit; only blockers fail; nits never trigger another round. Exception: findings against the security rubric are not graded; every accepted one is a blocker. |

## 3. Grades and findings

- **Blocker:** the PR fails a rule, and the judge accepts the finding. Only blockers fail a PR.
- **Should-fix:** an improvement that breaks no rule but would leave the code clearly better. Fixed
  now if cheap, else a linked issue.
- **Nit:** taste or polish. Never blocks, never triggers a round.

Findings against the security rubric are not graded: every one the judge accepts is a blocker.

A finding reads: `rule N · grade · file:line · what is wrong · what passing looks like`. The judge
rejects a finding without a rule number or a location.

## 4. The review record

Every review and every verdict starts with this header, so the weekly audit can read it:

```text
Review record
PR: #<number>   Head: <40-character SHA>   Round: <n>
Role: red-team | security | audit | judge
Verdict: pass | fail | no security surface
Findings:
- rule <N> · <grade> · <file:line>
```

A release-candidate audit record (§7) has no PR and no rounds: it writes `PR: none`, `Head:` the
audited commit and `Round: 1`.

The judge's record lists every finding from both reviews with `accepted` or `rejected` after it, and
the acceptance criteria it checked. The template is
[templates/review-record.md](templates/review-record.md). A merge needs a judge record with
`Verdict: pass` for the head SHA being merged.

## 5. What the lint checks

`tools/check_all.sh` runs `standards/<family>/lint/run.sh` over the whole project, not only the
lines a branch changes: each repo is brought up to these standards once, then any slip fails. It
runs the family's standard linter and formatter (gdlint and gdformat, clang-tidy and clang-format,
SwiftLint and swift-format), ruff and shfmt for tooling, and the shared project lint for what no
standard linter covers. Tool versions are pinned in [tools.env](tools.env).

- **Rule 2, suppressions.** A linter suppression (`@warning_ignore`, `# noqa`, `# nosec`,
  `NOLINT`, `swiftlint:disable`, `shellcheck disable=`, `lint-allow:` and the like) links its issue
  on the same line or in the comment block right above it.
- **Rule 6, duplication.** Six significant lines (at least 160 characters, whitespace ignored) that
  also appear elsewhere in the same language. Share one helper.
- **Rule 10, magic numbers.** Any number literal in code other than 0, 1, 2 and 0.5 (and their
  float forms, and their negatives). Name tunables in one place instead: a constant, an export, or a
  data file. Godot checks this in the shared lint, which skips `const`, `enum`, `@export` and
  `static var` lines and test folders; C uses clang-tidy's `readability-magic-numbers`; Swift uses
  SwiftLint's `no_magic_numbers`.
- **Rule 11, comments.** Two kinds are flagged:
  - a comment that excuses code ("hacky", "kludge", "quick fix", "band-aid", "dodgy", "for some
    reason", "not sure why", "good enough", "fix later", "just in case", …). A link doesn't save it:
    fix the cause. `XXX` and `HACK:` at the start of a comment are flagged the same way.
  - a comment about a bug or a missing feature that the code works around, without a link to its
    issue or upstream bug (`#123`, `owner/repo#123`, `GH-123` or a URL) in its comment block, or in
    the comment block right above the code it explains. Bug words ("workaround", "stopgap", "for
    now", "known issue", "engine bug", "temporarily disabled", "until Godot supports", …) always
    need the link. Gap words ("not supported", "doesn't support", "missing feature", "not yet
    implemented", …) need it unless the block says the behaviour is "by design". A note on how the
    engine or a format works, with neither kind of word, needs no link.

  The lint only checks that a link is there. The judge confirms the issue is real and still open,
  that a comment about a bug or gap isn't dressed up as a design note to skip the link, and that
  the comment explains a genuine bug or gap rather than justifying a shortcut.
- **Rule 12, TODOs.** `TODO` or `FIXME` names its issue or roadmap item: `TODO(#123)`,
  `TODO(owner/repo#123)`, `TODO(https://…)` or `TODO(roadmap: item)`. The judge confirms the issue is
  open or the roadmap item is still unbuilt.

A genuine exception to a lint check takes `lint-allow: <check> #<issue>` on the line or in the
comment block above it; the reviewer judges it. Paths the lint skips (generated or third-party code)
are listed in `lint-exclude.txt` at the project root, and reviewers check every entry.

If a check flags something that is right, change the check in a shared-standards PR rather than
adding flags around it.

## 6. Weekly audit

A weekly audit reviews the past week's PRs, reviews and verdicts and posts a summary: rounds to pass
and first-pass rate; which reviewer failed each round; blockers by rule and grade; judge overrules
per reviewer; escalations and why; open-to-merge time and where the passing check ran; escapes (bugs
traced to merged PRs, and which reviewer should have caught them); merges with no review record
(target 0). Release-candidate audit records (`PR: none`, §7) stay out of these per-PR figures and
are listed on their own line. Changes to this rubric come out of that report and need the owner's
approval.

## 7. Release-candidate audit

Review reads one diff at a time, so drift that builds up across many PRs gets past it: the same
logic written twice in different shapes, code that nothing calls any more, parts that no longer
match the design doc, and links to issues that have since closed. Once per project, the whole
codebase is audited against §2.

1. **When.** On the commit that the first release-candidate build is cut from, alongside the
   whole-codebase security review ([security-rubric.md](security-rubric.md) §6). Before the audit
   starts, the session that cuts that build runs `tools/check_all.sh` on the Mac on that commit and
   keeps its log, as for a PR head. The report goes into the owner's release-candidate sign-off
   ([lifecycle.md](lifecycle.md) §2).
2. **Who.** An auditor session started only for the audit, which wrote none of the code and carries
   no context from the project's working sessions, then a separate judge. If the codebase is too
   big for one pass, split it by folder, never by rule: each auditor scores its folders against
   every rule, and one of them also checks across folders for rule 6 (duplicated logic), rule 7
   (the design doc), rule 12 (code nothing uses) and rule 4 (models that no longer match their
   code). Each auditor posts its own record; one judge gives one verdict over all of them.
3. **What.** Every source file, scene, test and tool script, and the design doc, scored against
   rules 2 to 15. The pinned `standards/` copy and the paths in `lint-exclude.txt` are out of
   scope, since no project PR can change them; the auditor only checks that each excluded path is
   really third-party or generated (§5). Rule 16 is read from the log of step 1: a missing or
   failing run is a rule 16 blocker. Rules 1 and 17 judge a single PR and are n/a; rule 18 sets
   the grades. Beyond what the lint catches, the auditor looks for:
   - logic duplicated in different shapes (rule 6);
   - code, scenes, settings and exports that nothing uses (rule 12);
   - behaviour that doesn't match the design doc, and parts of the design doc the code no longer
     follows (rule 7);
   - links in comments, TODOs, suppressions and `lint-exclude.txt` that point at closed issues
     (rules 2, 11 and 12);
   - state machines with no TLA+ model, or a model the code no longer matches (rule 4);
   - behaviour with no test that would fail without it (rule 14).

   Findings use the format in §3. Problems under S1 to S6 belong to the security review: the
   auditor passes any it notices to that review and lists them in its report.
4. **Judge.** As in §1 step 3, the judge accepts or rejects each finding and confirms or changes
   its grade, with one line of reasoning. `Verdict: pass` means no accepted blocker. The audit has
   no rounds: findings are fixed through issues.
5. **Findings become issues.** Each accepted blocker becomes an issue labelled `audit`, and each
   accepted should-fix an issue labelled `should-fix`. Nits stay in the report. Each issue is fixed
   by an ordinary reviewed PR and closes when it merges; nothing is audited again. An open `audit`
   issue blocks the release-candidate exit, and blocks any release just as an open `security` issue
   does.
6. **Record.** Each auditor's report and the judge's verdict start with the §4 header in its audit
   form: `PR: none`, `Head:` the audited commit, `Round: 1`, and `Role: audit` or `judge`. All of
   them are posted on one issue titled "Release-candidate audit", which closes once every accepted
   finding has its issue.
