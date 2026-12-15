#!/usr/bin/env bash
# Godot family lint for check_all.sh: gdlint, gdformat, ruff, shfmt and the
# family's project-rule lint. Headless and quiet; every step runs, and the
# script fails at the end listing the steps that failed.
#   standards/godot/lint/run.sh        # from the project root
set -uo pipefail
family_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../../common/lint/lib.sh
. "$family_dir/../common/lint/lib.sh"

# gd_check TOOL ARGS...: runs a gdtoolkit tool over the project's GDScript.
# gdlint and gdformat read their config from the working folder, so the
# tool runs from this folder with absolute file paths.
gd_check() {
	local root=$PWD files=() file
	while IFS= read -r -d '' file; do
		files+=("$root/$file")
	done < <(project_files '*.gd' ':!:addons/*' ':!:.godot/*')
	if [ ${#files[@]} -eq 0 ]; then
		echo "nothing to check"
		return 0
	fi
	(cd "$family_dir/lint" && "$@" "${files[@]}")
}

require_tool gdlint exact "$EXACT_GDTOOLKIT" && require_tool gdformat exact "$EXACT_GDTOOLKIT" && require_tooling_tools || exit 1
step "GDScript lint (gdlint)" gd_check gdlint
step "GDScript format (gdformat)" gd_check gdformat --check
lint_tooling
step "Project rules (comment rule, duplication, magic numbers)" run_project_lint "$family_dir"
finish "Godot lint"
