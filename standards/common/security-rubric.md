# Security rubric

The security reviewer scores every pull request against rules S1 to S6, in its own review that runs
alongside the red-team review. Grades, findings, rounds, delta re-reviews, escalation and the review
record are defined only in [rubric.md](rubric.md); this file never restates them. Findings here are
not graded: every one the judge accepts is a blocker.

Each rule is pass, fail or n/a, with `file:line` for a fail. A finding is a breach of a rule in code
the PR adds, changes or makes reachable. Taste and "could be even safer" ideas that break no rule
are not findings and stay out of the report.

## 1. The rules

| # | Rule |
| --- | --- |
| S1 | **No secrets in the repo.** No keys, tokens, passwords, signing material, keystores, `.env` files, export encryption keys or service credentials in any commit on the branch. They come from the Keychain, the environment or CI secrets. A secret that was ever pushed counts even if a later commit deletes it. |
| S2 | **Untrusted input is checked at the boundary and fails closed.** Every file the user or another person can supply, network payload, link-cable byte, URL or deep link, clipboard paste and cross-device message is checked for schema, size, ranges and paths (no escaping the app's own folders) before anything uses it. Each outside input has a row in the project's input map (`docs/input-map.md`); a PR that adds an input without a row fails S2. |
| S3 | **Data never becomes code.** Untrusted data is never loaded in a form that can run code or build arbitrary objects (details per family). |
| S4 | **Network and platform defaults are safe.** HTTPS only with certificate checks on; no blanket transport exceptions; least-privilege permissions and entitlements; release builds ship without debug, remote-debug or cheat access. |
| S5 | **Dependencies are pinned, sourced and clean.** Every third-party package or vendored folder has a pinned version, comes from its official source, is listed in `NOTICES.md` with its licence, and has no known high or critical advisory. Adding one still needs a decision record. |
| S6 | **Personal data stays where the person put it.** No personal data in logs, crash reports, exports, test fixtures or commits beyond what the feature needs. User data leaves the device only when the person sends it. |

The scanners in `standards/common/security/scan.sh` check the mechanical parts of S1, S3, S4 and S5;
the reviewer covers the rest.

## 2. The review

- Open the report with one line naming the trust boundaries the diff touches, or "none".
- A diff that touches no trust boundary, with clean scanners, gets a short **no security surface**
  report saying why, with S1 to S6 marked n/a. The judge spot-checks these.
- From round 2, read the fix diff in full only when the fix touches a trust boundary.

## 3. Checklist for every repo

- Rules S1 to S6 against the diff.
- Shell scripts: unquoted variables, `eval`, `curl | sh`, temporary files in shared paths.
- Python tooling: `subprocess(..., shell=True)`, `pickle`, `yaml.load`, `eval` or `exec`, unchecked
  downloads.
- GitHub Actions: `pull_request_target`, untrusted event text in `run:`, actions not pinned to a
  commit SHA, over-broad `permissions:`.

Each family adds its own checklist in `standards/<family>/security.md`.

## 4. Problems that were already there

Before the security scan goes live in a repo, one cleanup PR clears every scanner finding in the
existing code, and switches the scan on in the same PR, so there is no baseline file. After that, a
problem the reviewer finds in code the PR didn't add, change or make reachable is not a finding
against the PR: the reviewer files it as an issue labelled `security`. If the PR touches that code
or makes it reachable, it is in scope and blocks.

## 5. Suppressions

Every `.gitleaksignore` entry, `osv-scanner.toml` ignore, `# nosec` and `lint-allow:` links an open
issue. The scan and the lint check the link is there; the judge confirms the issue is real and open.

## 6. Releases

A whole-codebase security review runs when a repo adopts these standards (network code first) and
before each outside release. Any open `security` issue blocks a release.
