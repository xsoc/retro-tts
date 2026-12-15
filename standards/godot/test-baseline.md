# Godot test baseline

Every Godot game has these, run headless and muted by `tools/check_all.sh` on the Mac unless noted.

| Test | What it proves |
| --- | --- |
| **Versioned saves with upgrade tests** | Every save carries a version field. A fixture save from each past version loads and upgrades to the current one. |
| **Determinism replay** | A recorded input sequence with a fixed seed reaches the same end state every run. |
| **UI screenshot tests** | Key screens at several screen sizes, at large text sizes with a contrast check, and with long fake translations, so clipping and overflow show up. Run on the Mac. |
| **Remapping test** | Every input action can be remapped, with hold-or-toggle where the design doc asks for it. |
| **Speed check** | Frame time on the Mac stays within the project's budget for its heaviest scenes. |
| **Fuzzing** | Every reader in `docs/input-map.md` gets 2,000 generated cases on every check, plus a long run before each release. |

Nightly on the Mac, muted and while idle: long fuzz runs, soak tests, full replays, the release boot
check and speed checks. Failures go into the morning brief.
