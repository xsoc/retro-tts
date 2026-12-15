# Godot conventions

Platform rules for every Godot game. They add to [../common/dev-rules.md](../common/dev-rules.md).
The project's `AGENTS.md` names its own autoloads, scenes and paths.

## 1. Engine and tools

- **Godot 4.8 stable** for every project and on the Mac; 4.7.2 is no longer used. An engine upgrade
  is its own PR and goes through review like any other.
- **Typed GDScript everywhere** (rule 9). gdlint and gdformat (gdtoolkit, version pinned in
  [../common/tools.env](../common/tools.env)) run from `standards/godot/lint/run.sh` with this
  folder's `gdlintrc` and `gdformatrc`.

## 2. Architecture

- **Everything is a scene or a node.** One job per scene or class; behaviour is composed from child
  nodes rather than deep inheritance.
- **Signals go up, calls go down.** A node calls its children and emits signals to its parent; it
  never reaches up the tree or across to a sibling. Game-wide events go through one event-bus
  autoload with typed signals.
- **New content arrives as data or new nodes** (rule 8): resources, JSON or scenes, not new
  branches in code.
- **Tunables** live in a `const` near the top of the script, a shared constants script, an `@export`
  for per-scene values, or a data file (rule 10).
- One class per file; the file and the scene share the class's name in snake_case. `class_name` is
  global: search the repo and open PRs before adding one.

## 3. UI

All UI is built on the project's shared UI framework:

- responsive and scalable, themeable from one theme, translation-ready, with word wrap everywhere;
- touch, keyboard, mouse and controller; scrolling by controller, mouse wheel, touch and keyboard
  wherever content can overflow;
- the controller type (Xbox, PlayStation, Nintendo) is detected and input hints show matching icons;
- the accessibility baseline: text size setting and contrast, colour never the only signal, full
  remapping with hold-or-toggle, captions for sounds that matter to play, screen shake and flash
  settings. Checked by screenshot tests at large text sizes with a contrast check, and a test that
  every action can be remapped.

**Fullscreen:** Godot's own toggle (Alt+Enter; Ctrl+Cmd+F on the Mac) stays on, and any fullscreen
setting mirrors the real window mode.

**Build number and debug menu:** the build number shows on every screen; double-clicking it opens the
debug menu. Release builds keep a player-safe debug menu (build info, bug report, crash log, the
Logging switch).

**Logging:** one `Log` autoload owns the log files in `user://logs/`, rotates them by size with
`LOG_FILE_MAX_BYTES` and `LOG_FILES_KEPT` ([dev rule 14](../common/dev-rules.md)), and registers a
`Logger` with `OS.add_logger()` so engine errors land in the same files. Godot's own file logging
(`debug/file_logging/enable_file_logging`) is turned off, because it rotates by count only. In a
release export the autoload starts switched off and the debug menu's Logging switch turns it on;
the choice is saved with the game's settings.

## 4. Tests

The baseline for every game ([test-baseline.md](test-baseline.md)): versioned saves with upgrade
tests, a determinism replay, UI screenshot tests, a speed check, and fuzzing of every outside-data
reader. Tests run headless and muted.

## 5. Conflict hotspots

Several agents work at once, and Godot's text formats merge badly. Declare these in the PR body's
first line (`Touches: project.godot (input map)`) and keep edits to them small.

- **`project.godot`:** change only the keys the task needs; never reorder or reformat sections.
  Conflicts are almost always "keep both sides" (both input actions, both autoloads), then check for
  duplicate keys. Don't change the engine version, renderer, stretch or snapping settings unless that
  is the PR's whole purpose. Layer names are an append-only registry; never renumber a layer.
- **Autoloads:** only those the design doc lists. Order in `project.godot` is start-up order. Add
  event-bus signals in sorted position, typed, and search the repo before renaming or removing one.
- **Sorted lists** (input actions, signals, groups, enums you append to): insert in order rather than
  at the end, so parallel additions don't collide.
- **UIDs:** commit the `*.uid` and `*.import` sidecar files. Never invent or hand-edit a `uid=` value,
  and never copy a `.tscn` or `.tres` to make a new one: the copy keeps the old UID. Use an
  inherited scene or Duplicate in the editor. Move or rename resources in the editor, or move their
  sidecars with them and search for the old `res://` path.
- **Conflicts inside `.tscn` and `.tres`:** keep `ext_resource` and `sub_resource` ids unique and
  every reference pointing at an entry that exists. If the node tree itself conflicts, take `main`'s
  version and re-apply your change.
- **Incidental re-saves:** opening a scene can rewrite unrelated lines. Check `git diff` and revert
  what isn't part of the task.
- **Never commit** `.godot/`, or export presets holding credentials or signing details.

## 6. Exports

Release presets exclude the paths in [security/export-exclude.txt](security/export-exclude.txt) plus
the project's own editor and debug-only folders, and hold no passwords or keys. The exported release
build is booted and checked nightly and before each release.
