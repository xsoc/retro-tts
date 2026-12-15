# Godot family security checks, sourced by standards/common/security/scan.sh
# after the common scanners: data-to-code calls, loads from outside res://,
# secrets in export presets and the shared export exclusion list.
# shellcheck shell=bash
godot_security() {
	PYTHONPATH="$STANDARDS_ROOT/common/lint:$STANDARDS_ROOT/godot/lint" \
		python3 "$STANDARDS_ROOT/godot/security/godot_security.py"
}
step "Godot data-to-code and export presets" godot_security
