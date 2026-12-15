Review record
PR: #<number>   Head: <40-character SHA>   Round: <n>
Role: red-team | security | audit | judge
Verdict: pass | fail | no security surface
Findings:
- rule <N> · <blocker | should-fix | nit> · <file:line>

<!--
Then one block per finding:
rule N · grade · file:line · what is wrong · what passing looks like

The judge's record lists every finding from both reviews under two headings, Red-team and
Security, each ending "accepted" or "rejected: <one-line reason>", then:
Acceptance criteria: each criterion and the test or recorded check that covers it.

A release-candidate audit (rubric.md §7) writes "PR: none", the audited commit as Head and
"Round: 1". Its judge lists every auditor's findings under one heading, Audit, each ending
"accepted" or "rejected: <one-line reason>", and has no acceptance-criteria block.
-->
