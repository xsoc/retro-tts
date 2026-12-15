#!/usr/bin/env bash
# Security scanners for check_all.sh (security rubric rules S1, S3, S4, S5):
# gitleaks, shellcheck, bandit, zizmor and osv-scanner for every project,
# then the family's own checks (standards/<family>/security/scan.sh).
# Every scanner runs even after a failure; the script fails at the end and
# lists the scanners that failed. Headless and quiet.
#   standards/common/security/scan.sh FAMILY     # from the project root
#   SECURITY_BASE=<ref>   compare the branch with this ref (default origin/main)
#   OSV_OFFLINE=1         check dependencies against the cached advisory database
set -uo pipefail
security_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=../lint/lib.sh
. "$security_dir/../lint/lib.sh"

family=${1:-}
case "$family" in
godot | gbc-c | apps) ;;
*)
	echo "usage: standards/common/security/scan.sh godot|gbc-c|apps" >&2
	exit 2
	;;
esac
base=${SECURITY_BASE:-origin/main}

# Secrets in the branch's commits. Without a merge base (a shallow clone),
# every reachable commit is scanned.
secrets_in_commits() {
	local range=HEAD
	if git rev-parse --verify --quiet "$base" >/dev/null && git merge-base "$base" HEAD >/dev/null 2>&1; then
		range="$(git merge-base "$base" HEAD)..HEAD"
	else
		echo "no merge base with $base: scanning every reachable commit"
	fi
	gitleaks git . --no-banner --redact --log-level warn --config "$security_dir/gitleaks.toml" --log-opts="$range"
}

# Secrets not yet committed: staged and unstaged changes, then new files git
# doesn't ignore. Ignored files (a local .env) are never scanned.
secrets_not_committed() {
	local status=0 file
	gitleaks git . --no-banner --redact --log-level warn --config "$security_dir/gitleaks.toml" --pre-commit || status=1
	gitleaks git . --no-banner --redact --log-level warn --config "$security_dir/gitleaks.toml" --staged || status=1
	while IFS= read -r -d '' file; do
		gitleaks dir "$file" --no-banner --redact --log-level warn --config "$security_dir/gitleaks.toml" || status=1
	done < <(git ls-files -z --others --exclude-standard -- ':!:standards/*')
	return $status
}

# Known-vulnerable dependencies (rule S5). osv-scanner exits 128 when there
# is no lockfile, which means nothing to check.
dependencies() {
	# Online runs refresh the cached database, so an offline run has one.
	local args=(scan source -r . --offline-vulnerabilities) output code
	if [ "${OSV_OFFLINE:-0}" = 1 ]; then
		echo "offline: using the cached advisory database"
		osv_database_age
	else
		args+=(--download-offline-databases)
	fi
	[ -f osv-scanner.toml ] && args+=(--config osv-scanner.toml)
	output=$(osv-scanner "${args[@]}" 2>&1)
	code=$?
	if [ $code -eq 128 ]; then
		echo "no dependency lockfiles"
		return 0
	fi
	[ $code -eq 0 ] || printf '%s\n' "$output"
	return $code
}

# Prints when the cached advisory database was last downloaded.
osv_database_age() {
	local cache=${OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY:-}
	if [ -z "$cache" ]; then
		cache="$HOME/Library/Caches/osv-scanner"
		[ -d "$cache" ] || cache="${XDG_CACHE_HOME:-$HOME/.cache}/osv-scanner"
	fi
	python3 - "$cache" <<'PY'
import os, sys, time
cache = sys.argv[1]
times = [os.path.getmtime(os.path.join(d, f)) for d, _, fs in os.walk(cache) for f in fs]
if times:
    print("advisory database downloaded " + time.strftime("%Y-%m-%d %H:%M", time.localtime(max(times))))
else:
    print("no cached advisory database yet; run this scan once while online")
PY
}

require_tool gitleaks min "$MIN_GITLEAKS" version &&
	require_tool shellcheck min "$MIN_SHELLCHECK" &&
	require_tool osv-scanner min "$MIN_OSV_SCANNER" &&
	require_tool bandit exact "$EXACT_BANDIT" &&
	require_tool zizmor exact "$EXACT_ZIZMOR" || exit 1

step "Secrets in the branch's commits (gitleaks)" secrets_in_commits
step "Secrets not yet committed (gitleaks)" secrets_not_committed
step "Scanner ignores link an issue" python3 "$security_dir/check_ignores.py"
step "Shell scripts (shellcheck)" on_files shellcheck -S warning -- '*.sh' '*.bash'
step "Python tooling (bandit)" on_files bandit -q -ll -c "$security_dir/bandit.yaml" -- '*.py'
if [ -d .github/workflows ]; then
	step "GitHub Actions (zizmor)" zizmor --offline --quiet .github/workflows
fi
step "Known-vulnerable dependencies (osv-scanner)" dependencies
family_scan="$security_dir/../../$family/security/scan.sh"
if [ -f "$family_scan" ]; then
	# shellcheck source=/dev/null
	. "$family_scan"
fi
finish "Security"
