# Standard development rules

The owner's standing rules for every project. Family conventions in
`standards/<family>/conventions.md` add the platform-specific ones; a project's own `AGENTS.md`
adds only what is true of that project.

## Code

1. **Maintainability comes first.** Code is reusable, modular and extensible: code a senior engineer
   would be proud of. No slop, hacks, inelegant patches, needless inefficiency or anti-patterns.
2. **Fix the root cause.** Never patch around a problem. A comment never justifies a hack, a fix
   that misses the root cause, a dodgy fix or poor code. A comment about a bug or a missing
   feature that the code works around, in the engine, a tool or the project itself, links an open
   issue or upstream bug. A note on how the engine or a format works by design needs no link.
   Other explanatory comments are welcome. Agents never report bugs to a dependency's maintainers
   themselves (see [agent guidance](agent-guidance.md) section 8): with no upstream issue, the
   comment links the project's own issue.
3. **No TODO without a home.** A TODO names its issue or its roadmap item.
4. **No magic numbers.** Tunables are named once, in a constant, an export or a data file. The
   agent picks sensible starting values; the owner tunes them later.
5. **Follow the platform's own standards and best practices** (see the family conventions).
6. **Design before code.** Each project has a plan, specs, architecture, program design, APIs, file
   formats and folder layout, set up for several agents working at once. A change to a public
   contract is approved before the code.
7. **Model state machines in TLA+** and check that every state machine is handled correctly.
8. **Build scripts for repeated tasks** (running tests, compiling, exporting), so nobody types the
   steps by hand twice.

## Decisions

9. **Every design decision goes to the owner as one multiple-choice question**, with a
   recommendation. One at a time; the rest wait until each is settled. New decisions are recorded
   with [templates/decision-record.md](templates/decision-record.md).

## Work

10. **One thread per request, issue, feature or bug,** unless a follow-up comes straight away and
    belongs to a recent thread.
11. **One concern per pull request.**
12. **Every PR goes through review before it merges:** red-team review and security review in
    parallel, then a judge, as [rubric.md](rubric.md) says. Merge only on a pass. No push to `main`
    and no merge without it.
13. **The build number** is shown on every screen; double-clicking it opens the debug menu. The
    merge raises it by one for every merged PR; a PR never changes it. Release builds keep a
    player-safe debug menu (build info, bug report, crash log); cheats and editors exist in dev
    builds only.
14. **Logs rotate under a size limit, and release builds log nothing until asked.** A log file
    rotates when it reaches 1 MiB, and only the newest 5 files are kept, so logs never pass 5 MiB.
    Each project names these two values once, in its logging settings, as `LOG_FILE_MAX_BYTES` and
    `LOG_FILES_KEPT`. Dev builds log from start-up. Release builds start with logging off; the
    debug menu has a Logging switch that turns it on, keeps the choice until it's switched off,
    and shows where the files are. Every game's debug menu has a report button that copies the
    build, engine, OS, seed and, while logging is on, the recent log lines. A crash still leaves a
    local crash log, kept within the same limits, whether logging is on or off. Nothing leaves the
    device.
15. **At most three projects build features at once;** the rest get bug and security fixes only.
    The owner chooses the active set.

## Testing

16. **Test and validate on the Mac.** `tools/check_all.sh` on the Mac is the gate; its logged run is
    the evidence. Hosted CI is off on private repos (it usually fails from spent budgets) and kept on
    the public ones.
17. **Run automatic tests on the Mac muted and in the background** wherever possible, so they don't
    disturb the owner's work.
18. **Every bug fix starts with a failing test** that reproduces it. A flaky test gets an issue and a
    root-cause fix; it is never retried or muted to get green.
19. **Each issue's acceptance criteria map to the tests that prove them.** Manual checks carry a
    screenshot or recording; criteria about feel wait for the owner's playtest.
20. **Every reader of outside data is fuzzed** (save files, config, mods, network messages, imported
    files): 2,000 cases per reader on every check, plus a long run before each release.

## Repos

21. **Squash-merge only;** merged branches are deleted.
22. **Big binary files (art, audio, video) go in Git LFS.**
23. **Other people's code and assets are listed in `NOTICES.md`** with their licence and pinned
    version, using [templates/notices.md](templates/notices.md); vendored folders record their
    upstream version. This covers other people's licences only: no licence or copyright is ever
    assigned to the owner's own work unless the owner says so.
24. **Never put the owner's name or personal details anywhere public:** commits, PR titles and
    bodies, code, comments, docs, assets or design docs. Refer to "the owner".
25. **Shared rules live in the shared standards repo,** copied into each project's `standards/`
    folder at a pinned version. Never edit the copy: change the shared repo, then bump the pin.
