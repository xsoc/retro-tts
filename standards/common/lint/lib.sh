# shellcheck shell=bash
# Shared helpers for every family's lint/run.sh and for security/scan.sh.
# Source it from bash; it works with the Mac's /bin/bash 3.2.

STANDARDS_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=../tools.env
. "$STANDARDS_ROOT/common/tools.env"

# A project's standards/ is a pinned copy that sync.sh --check compares file by
# file, so Python started from these scripts never writes bytecode into it.
export PYTHONDONTWRITEBYTECODE=1

# A project lists path prefixes every check skips in this file at its root.
readonly LINT_EXCLUDE_FILE=lint-exclude.txt

failed_steps=""

# step NAME COMMAND...: runs COMMAND and records NAME if it fails. Every step
# runs even after a failure, so one run shows everything to fix.
step() {
	local name=$1
	shift
	printf '\n-- %s\n' "$name"
	"$@" || failed_steps="$failed_steps
   $name"
}

# finish TITLE: fails, listing the failed steps, when any step failed.
finish() {
	if [ -n "$failed_steps" ]; then
		printf '\n-- %s FAILED:%s\n' "$1" "$failed_steps"
		return 1
	fi
	printf '\n-- %s passed\n' "$1"
}

# version_at_least FOUND WANTED: true when dotted version FOUND >= WANTED.
version_at_least() {
	local found=$1 wanted=$2 f w
	while [ -n "$wanted" ]; do
		f=${found%%.*}
		w=${wanted%%.*}
		[ "${f:-0}" -gt "$w" ] 2>/dev/null && return 0
		[ "${f:-0}" -lt "$w" ] 2>/dev/null && return 1
		[ "$found" = "${found#*.}" ] && found="" || found=${found#*.}
		[ "$wanted" = "${wanted#*.}" ] && wanted="" || wanted=${wanted#*.}
	done
	return 0
}

# require_tool NAME exact|min VERSION [VERSION_ARGS...]: fails with the
# install line from tools.env when NAME is missing or the wrong version.
require_tool() {
	local name=$1 mode=$2 wanted=$3 found
	shift 3
	[ $# -gt 0 ] || set -- --version
	if ! command -v "$name" >/dev/null 2>&1; then
		printf 'Missing %s (%s %s). See standards/common/tools.env for the install line.\n' "$name" "$mode" "$wanted" >&2
		return 1
	fi
	found=$("$name" "$@" 2>&1 | grep -Eo '[0-9]+\.[0-9]+(\.[0-9]+)?' | head -n 1)
	if [ "$mode" = exact ] && [ "$found" = "$wanted" ]; then return 0; fi
	if [ "$mode" = min ] && version_at_least "$found" "$wanted"; then return 0; fi
	printf '%s is %s; the standards need %s %s (standards/common/tools.env).\n' "$name" "${found:-unknown}" "$mode" "$wanted" >&2
	return 1
}

# project_files GLOB...: NUL-separated tracked and new files matching any GLOB,
# leaving out the standards copy and the project's lint-exclude.txt prefixes.
project_files() {
	local excludes=":!:standards/*" prefix
	set -- "$@" "$excludes"
	if [ -f "$LINT_EXCLUDE_FILE" ]; then
		while IFS= read -r prefix || [ -n "$prefix" ]; do
			prefix=${prefix%%#*}
			prefix=$(printf '%s' "$prefix" | tr -d '[:space:]')
			[ -n "$prefix" ] && set -- "$@" ":!:${prefix}*"
		done <"$LINT_EXCLUDE_FILE"
	fi
	git ls-files -z --cached --others --exclude-standard -- "$@"
}

# has_files GLOB...: true when project_files finds at least one file.
has_files() {
	[ -n "$(project_files "$@" | head -c 1)" ]
}

# on_files COMMAND... -- GLOB...: runs COMMAND with every matching file as
# arguments; passes when there are none.
on_files() {
	local command_args=()
	while [ $# -gt 0 ] && [ "$1" != "--" ]; do
		command_args+=("$1")
		shift
	done
	shift
	has_files "$@" || {
		echo "nothing to check"
		return 0
	}
	project_files "$@" | xargs -0 "${command_args[@]}"
}

# Python and shell tooling, which every repo has: the standard linter and
# formatter for each. Configs live beside this file.
lint_tooling() {
	local config_dir="$STANDARDS_ROOT/common/lint"
	step "Python tooling lint (ruff check)" on_files ruff check --quiet --config "$config_dir/ruff.toml" -- '*.py'
	step "Python tooling format (ruff format)" on_files ruff format --check --quiet --config "$config_dir/ruff.toml" -- '*.py'
	step "Shell format (shfmt)" on_files shfmt --diff -- '*.sh' '*.bash'
}

# run_project_lint FAMILY_DIR: the family's project-rule lint (comment rule,
# duplicated logic and any family check) over the whole project.
run_project_lint() {
	PYTHONPATH="$STANDARDS_ROOT/common/lint:$1/lint" python3 -m project_lint
}

# require_tooling_tools: the tools lint_tooling needs.
require_tooling_tools() {
	require_tool ruff exact "$EXACT_RUFF" &&
		require_tool shfmt min "$MIN_SHFMT"
}
