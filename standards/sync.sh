#!/usr/bin/env bash
# Keeps a project's read-only copy of the shared standards in step with its pin.
#
#   standards/sync.sh --check     offline: the copy matches its pin (run by check_all.sh)
#   standards/sync.sh --bump      move the pin to the newest vX.Y.Z tag and copy it
#   standards/sync.sh --bump TAG  move the pin to TAG and copy it
#   standards/sync.sh             copy the pinned version again (undoes edits to the copy)
#
# standards/VERSION holds the pin, one "key: value" line each: source, family,
# tag, commit. standards/MANIFEST holds one "sha256  path" line per copied file.
# Works with the Mac's /bin/bash 3.2.
set -euo pipefail

STANDARDS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly STANDARDS_DIR
readonly VERSION_FILE="$STANDARDS_DIR/VERSION"
readonly MANIFEST_FILE="$STANDARDS_DIR/MANIFEST"
readonly FAMILIES="godot gbc-c apps"
readonly TAG_PATTERN='^v[0-9]+\.[0-9]+\.[0-9]+$'

work_dir=""
cleanup() {
	if [ -n "$work_dir" ]; then rm -rf -- "$work_dir"; fi
}
trap cleanup EXIT

die() {
	printf 'standards: %s\n' "$*" >&2
	exit 1
}

# pin_value KEY: the value of KEY in VERSION, or nothing.
pin_value() {
	sed -n "s/^$1: *//p" "$VERSION_FILE" | head -n 1
}

required_pin_value() {
	local value
	value="$(pin_value "$1")"
	[ -n "$value" ] || die "standards/VERSION has no '$1:' line"
	printf '%s\n' "$value"
}

sha256_of() {
	if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1"; else shasum -a 256 "$1"; fi
}

# One "sha256  path" line per copied file, sorted by path.
manifest_lines() {
	(
		cd "$STANDARDS_DIR"
		find . -type f ! -path ./VERSION ! -path ./MANIFEST | sed 's|^\./||' | LC_ALL=C sort |
			while IFS= read -r file; do sha256_of "$file"; done
	)
}

check_copy() {
	[ -f "$MANIFEST_FILE" ] || die "standards/MANIFEST is missing; run standards/sync.sh to restore the copy"
	local tag expected actual
	tag="$(required_pin_value tag)"
	expected="$(cat "$MANIFEST_FILE")"
	actual="$(manifest_lines)"
	if [ "$expected" != "$actual" ]; then
		diff <(printf '%s\n' "$expected") <(printf '%s\n' "$actual") >&2 || true
		die "the copy differs from pin $tag; change the shared repo instead, or run standards/sync.sh to restore it"
	fi
	printf 'standards: copy matches pin %s (%s)\n' "$tag" "$(required_pin_value family)"
}

latest_tag() {
	git ls-remote --tags --refs "$1" 'v*' | sed 's|.*refs/tags/||' | grep -E "$TAG_PATTERN" |
		sort -t . -k 1.2,1n -k 2,2n -k 3,3n | tail -n 1
}

# copy_tag SOURCE FAMILY TAG [EXPECTED_COMMIT]: replaces the copy with TAG.
# With EXPECTED_COMMIT, refuses a tag that now points somewhere else.
copy_tag() {
	local source=$1 family=$2 tag=$3 expected=${4:-} commit
	work_dir="$(mktemp -d)"
	git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$tag" "$source" "$work_dir/src" ||
		die "can't fetch $tag from $source"
	commit="$(git -C "$work_dir/src" rev-parse HEAD)"
	if [ -n "$expected" ] && [ "$commit" != "$expected" ]; then
		die "tag $tag now points at ${commit:0:12}, not the pinned ${expected:0:12}; ask the owner before trusting it"
	fi
	[ -d "$work_dir/src/common" ] && [ -d "$work_dir/src/$family" ] || die "tag $tag has no common/ or $family/ folder"

	find "$STANDARDS_DIR" -mindepth 1 -maxdepth 1 ! -name VERSION ! -name sync.sh -exec rm -rf -- {} +
	cp -R "$work_dir/src/common" "$work_dir/src/$family" "$STANDARDS_DIR/"
	# Replace this running script by rename, so bash keeps reading the old file.
	cp "$work_dir/src/sync.sh" "$STANDARDS_DIR/sync.sh.new"
	chmod +x "$STANDARDS_DIR/sync.sh.new"
	mv -f -- "$STANDARDS_DIR/sync.sh.new" "$STANDARDS_DIR/sync.sh"
	printf 'source: %s\nfamily: %s\ntag: %s\ncommit: %s\n' "$source" "$family" "$tag" "$commit" >"$VERSION_FILE"
	manifest_lines >"$MANIFEST_FILE"
	printf 'standards: copied %s (%s) at %s\n' "$tag" "$family" "${commit:0:12}"
}

main() {
	[ -f "$VERSION_FILE" ] || die "no standards/VERSION; create it with 'source:' and 'family:' lines first"
	local source family old_tag new_tag
	source="$(required_pin_value source)"
	family="$(required_pin_value family)"
	case " $FAMILIES " in
	*" $family "*) ;;
	*) die "family '$family' isn't one of: $FAMILIES" ;;
	esac

	case "${1:-}" in
	--check)
		[ $# -eq 1 ] || die "--check takes no arguments"
		check_copy
		;;
	--bump)
		[ $# -le 2 ] || die "--bump takes at most one tag"
		old_tag="$(pin_value tag)"
		new_tag="${2:-$(latest_tag "$source")}"
		[ -n "$new_tag" ] || die "no vX.Y.Z tags found at $source"
		printf '%s\n' "$new_tag" | grep -Eq "$TAG_PATTERN" || die "'$new_tag' isn't a vX.Y.Z tag"
		if [ "$new_tag" = "$old_tag" ]; then
			printf 'standards: already on %s\n' "$new_tag"
			return 0
		fi
		copy_tag "$source" "$family" "$new_tag"
		printf 'standards: pin moved %s -> %s; open it as its own PR, reviewed under %s\n' \
			"${old_tag:-none}" "$new_tag" "${old_tag:-the rules it replaces}"
		;;
	"")
		copy_tag "$source" "$family" "$(required_pin_value tag)" "$(required_pin_value commit)"
		;;
	*) die "unknown option '$1' (use --check, --bump [TAG] or nothing)" ;;
	esac
}

main "$@"
