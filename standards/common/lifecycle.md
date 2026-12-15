# Project lifecycle

From pitch to after launch. Every public post, store account, fee, submission and upload is the
owner's step; agents prepare and draft.

## 1. Pitch and prototype

Every project has a one-page pitch ([templates/pitch.md](templates/pitch.md)): hook, audience,
comparable titles and the difference, platforms, price, rough size, biggest risk, and what the
prototype must show. A new game builds a rough playable core loop first; the owner decides
continue, change or shelve. The name and trademark check happens here.

## 2. Stages

One ladder for every project: **prototype, vertical slice, alpha, beta, release candidate, launch.**

- Each project records its current stage and the stage's exit criteria in its design doc
  ([templates/design-doc.md](templates/design-doc.md)).
- The owner plays and signs off every stage exit before the next stage starts.
- At most three projects build features at once ([dev-rules.md](dev-rules.md) rule 15).

| Stage | Also starts here |
| --- | --- |
| Vertical slice | coming-soon store page and a short trailer cut from the slice; a devlog draft every 2 weeks for the owner to post |
| Alpha | target languages chosen, with fonts for each script in the shared theme; wishlist target set by the owner; launch checklist items due from alpha (§5) |
| Beta | closed beta with invited testers (TestFlight, Steam Playtest or a private itch.io page); text frozen, fixes only; real-device check at exit (§3); the owner decides on a demo or Steam Next Fest |
| Release candidate | real-device check (§3); a native speaker plays through each language; whole-codebase security review; whole-codebase audit against the review rubric ([rubric.md](rubric.md) §7) |
| Launch | launch date picked by the owner once the wishlist target is reached |

Beta exit needs no open tester blocker, and release-candidate exit no open `audit` issue
([rubric.md](rubric.md) §7). Tester reports come through the bug button and crash log and become
issues.

## 3. Real devices

The design doc lists the platforms and a minimum spec. At beta exit and release candidate, the
release build gets a short check on real hardware for every platform: boot, 10 minutes of play, save
and load, controller, fullscreen, quit. Mac checks are automated; Windows runs on the owner's PC
when it is connected; iPhone and Android are checked by the owner or closed-beta testers. Results go
into the stage sign-off.

## 4. Translation

Agents draft translations from the translation files with a context note per line. A native speaker
plays through each language at release candidate, and fixes become issues. Store text is translated
through the launch checklist. Paying professional translators is the owner's call.

## 5. Launch checklist

Counted back from launch; the full list is [templates/launch-checklist.md](templates/launch-checklist.md).

- At the pitch: name and trademark check.
- From the vertical slice: coming-soon store page (a Steam page at least 2 weeks before release at
  the latest) and trailer.
- From alpha: store art, privacy policy, age rating, price and regions, store text, press kit and
  support contact.

## 6. Releases

From the first build that goes to anyone outside (testers or a store), each such build gets a
version tag and release notes made from merged PR titles. The exported release build is booted and
checked nightly and before each release. Any open `security` or `audit` issue blocks a release.

## 7. After launch

- Hotfixes merge to `main` through normal review, then are built from the release tag on a release
  branch.
- A support contact per game; players send the crash log through the bug button.
- Urgent fixes any time; planned patches every 2 weeks for the first 2 months, then monthly.
- Store reviews read weekly, with replies drafted for the owner to post.
- A 30-day look back: crashes, reviews, sales and what to change in the cycle.
