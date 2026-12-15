# Security checklist: Godot games

Adds to [../common/security-rubric.md](../common/security-rubric.md) §3.

- **Saves and settings:** JSON or `ConfigFile` only, with a version field, a check of every field, a
  size limit and an atomic write (write a temporary file, then rename). Never `ResourceSaver` or
  `ResourceLoader` for saves.
- **S3:** no `load()` or `ResourceLoader.load()` of `.tres`, `.res`, `.tscn` or `.scn` from outside
  `res://` (a text resource can embed a script that runs on load); no `str_to_var` or
  `bytes_to_var_with_objects` on untrusted bytes; no `Expression` on untrusted text;
  `OS.execute` and `OS.create_process` never take user text; `OS.shell_open` only with allow-listed
  schemes.
- **Mods and shared content:** data-only formats (JSON, PNG, OGG) through one validator.
- **Network:** `HTTPRequest` over HTTPS with TLS checks, timeouts and body-size limits; multiplayer
  RPCs check the sender's authority and validate arguments.
- **Exports:** no secrets in `export_presets.cfg` (passwords and keys come from the Keychain or the
  environment at export time); every preset's `exclude_filter` holds
  [security/export-exclude.txt](security/export-exclude.txt) plus the project's own editor and
  debug-only folders; cheats and editors exist in dev builds only.

`security/godot_security.py` flags the S3 calls when the path or program can't be shown safe, saved
secrets in presets and missing export exclusions. Dynamic paths it can't prove are the reviewer's to
judge.
