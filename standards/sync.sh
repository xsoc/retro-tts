#!/usr/bin/env bash
# Keeps a project's read-only copy of the shared standards in step with its pin.
#
#   standards/sync.sh --check     offline: the copy matches its MANIFEST (run by check_all.sh)
#   standards/sync.sh --verify    online: runs the pinned commit's own sync.sh from upstream
#                                 against this copy (see --verify DIR)
#   sync.sh --verify DIR          online: MANIFEST and the copy in DIR match the pinned commit;
#                                 run by a sync.sh fetched from upstream, never by DIR's own
#   standards/sync.sh --bump      move the pin to the newest vX.Y.Z tag and copy it
#   standards/sync.sh --bump TAG  move the pin to TAG and copy it
#   standards/sync.sh             copy the pinned version again (undoes edits to the copy)
#
# standards/VERSION holds the pin, one "key: value" line each: source, family,
# tag, commit. standards/MANIFEST holds one "sha256  path" line per copied file.
# The source is always OFFICIAL_SOURCE; any other is refused in every mode.
# Exit codes: 0 done, 1 refused or differs, 3 upstream unreachable (--verify
# and syncs), so a caller can tell an offline run from a tampered copy.
# Works with the Mac's /bin/bash 3.2.
set -euo pipefail

readonly OFFICIAL_SOURCE="https://github.com/xsoc/shared-standards"
readonly EXIT_UNREACHABLE=3

# The copy this run works on: DIR for --verify DIR, otherwise the folder
# holding this script.
if [ "${1:-}" = --verify ] && [ $# -eq 2 ]; then
	STANDARDS_DIR="$(cd -- "$2" && pwd)" || {
		printf 'standards: no folder %s\n' "$2" >&2
		exit 1
	}
else
	STANDARDS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi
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

# unreachable MESSAGE: upstream couldn't be reached; exits EXIT_UNREACHABLE.
unreachable() {
	printf 'standards: %s\n' "$*" >&2
	exit "$EXIT_UNREACHABLE"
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

# sha256_of FILE: the file's SHA-256 alone. The name is printed by the caller,
# because sha256sum escapes names that hold a backslash.
sha256_of() {
	if command -v sha256sum >/dev/null 2>&1; then sha256sum <"$1"; else shasum -a 256 <"$1"; fi | cut -d ' ' -f 1
}

readonly NEWLINE='
'

# make_work_dir: a scratch folder, removed when the script exits.
make_work_dir() {
	[ -n "$work_dir" ] || work_dir="$(mktemp -d)"
}

# hash_tree DIR: one "sha256  path" line per file under DIR, sorted by path.
# The pinned version holds only regular files whose names fit on one line.
hash_tree() {
	(
		cd "$1"
		find . \( -type f -o -type l \) -print0 | LC_ALL=C sort -z |
			while IFS= read -r -d '' file; do
				file=${file#./}
				case "$file" in *"$NEWLINE"*) die "the pinned version holds a file name with a newline" ;; esac
				[ ! -L "$file" ] || die "the pinned version holds a symlink: $file"
				printf '%s  %s\n' "$(sha256_of "$file")" "$file"
			done
	)
}

in_work_tree() {
	[ "$(git -C "$STANDARDS_DIR" rev-parse --is-inside-work-tree 2>/dev/null)" = true ]
}

# git_ignored [--no-index]: of the paths on stdin, one per line and relative
# to standards/, prints those the project's git ignores, one per line.
# Without --no-index a tracked path is never ignored. git reads and writes
# them NUL-separated, so a name ending in a carriage return (Finder's Icon
# file) or holding a quote or non-ASCII letter comes back unchanged.
git_ignored() {
	local status=0
	tr '\n' '\0' | git -C "$STANDARDS_DIR" check-ignore -z "$@" --stdin | tr '\0' '\n' || status=$?
	[ "$status" -le 1 ] || die "git check-ignore failed in $STANDARDS_DIR"
}

# check_copy [--quiet]: every file MANIFEST lists is a regular file with its pinned
# hash, and every other file in standards/ is one the project's git ignores
# (Finder's .DS_Store, say). Outside a git work tree no extra file is allowed.
check_copy() {
	[ -f "$MANIFEST_FILE" ] || die "standards/MANIFEST is missing; run standards/sync.sh to restore the copy"
	local tag line file problems listed on_disk
	tag="$(required_pin_value tag)"
	make_work_dir
	problems="$work_dir/problems"
	listed="$work_dir/listed"
	on_disk="$work_dir/on_disk"
	: >"$problems"
	: >"$listed"
	: >"$on_disk"

	while IFS= read -r line || [ -n "$line" ]; do
		file=${line#*  }
		printf '%s\n' "$file" >>"$listed"
		if [ -L "$STANDARDS_DIR/$file" ] || [ ! -f "$STANDARDS_DIR/$file" ]; then
			printf '  missing or not a regular file: %s\n' "$file" >>"$problems"
		elif [ "$(sha256_of "$STANDARDS_DIR/$file")" != "${line%%  *}" ]; then
			printf '  edited: %s\n' "$file" >>"$problems"
		fi
	done <"$MANIFEST_FILE"
	[ -s "$listed" ] || die "standards/MANIFEST is empty; run standards/sync.sh to restore the copy"

	(cd "$STANDARDS_DIR" && find . \( -type f -o -type l \) -print0) |
		while IFS= read -r -d '' file; do
			file=${file#./}
			case "$file" in
			VERSION | MANIFEST) ;;
			*"$NEWLINE"*) printf '  not in the pin: a file whose name holds a newline\n' >>"$problems" ;;
			*) printf '%s\n' "$file" >>"$on_disk" ;;
			esac
		done
	LC_ALL=C sort -o "$listed" "$listed"
	LC_ALL=C sort -o "$on_disk" "$on_disk"
	LC_ALL=C comm -13 "$listed" "$on_disk" >"$work_dir/extra"
	if in_work_tree; then
		git_ignored <"$work_dir/extra" | LC_ALL=C sort >"$work_dir/ignored"
		LC_ALL=C comm -23 "$work_dir/extra" "$work_dir/ignored" >"$work_dir/unexcused"
	else
		cp "$work_dir/extra" "$work_dir/unexcused"
	fi
	sed 's/^/  not in the pin: /' "$work_dir/unexcused" >>"$problems"

	if [ -s "$problems" ]; then
		cat "$problems" >&2
		die "the copy differs from pin $tag; change the shared repo instead, or run standards/sync.sh to restore it"
	fi
	[ "${1:-}" = --quiet ] ||
		printf 'standards: copy matches its MANIFEST for pin %s (%s); --verify checks it upstream\n' \
			"$tag" "$(required_pin_value family)"
}

latest_tag() {
	git ls-remote --tags --refs -- "$1" 'v*' | sed 's|.*refs/tags/||' | grep -E "$TAG_PATTERN" |
		sort -t . -k 1.2,1n -k 2,2n -k 3,3n | tail -n 1
}

# fetch_tag SOURCE FAMILY TAG [EXPECTED_COMMIT]: clones TAG into a scratch
# folder, puts the files a project copies in $work_dir/pin and their hashes in
# $work_dir/manifest, and sets fetched_commit. A fresh clone holds only the
# files git tracks at the tag. With EXPECTED_COMMIT, refuses a tag that now
# points somewhere else.
fetched_commit=""
fetch_tag() {
	local source=$1 family=$2 tag=$3 expected=${4:-} refs
	make_work_dir
	refs="$(git ls-remote --tags --refs -- "$source")" || unreachable "can't reach $source"
	case "$NEWLINE$refs$NEWLINE" in
	*"	refs/tags/$tag$NEWLINE"*) ;;
	*) die "$source has no tag $tag" ;;
	esac
	git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$tag" -- "$source" "$work_dir/src" ||
		unreachable "can't fetch $tag from $source"
	fetched_commit="$(git -C "$work_dir/src" rev-parse HEAD)"
	if [ -n "$expected" ] && [ "$fetched_commit" != "$expected" ]; then
		die "tag $tag now points at ${fetched_commit:0:12}, not the pinned ${expected:0:12}; ask the owner before trusting it"
	fi
	[ -d "$work_dir/src/common" ] && [ -d "$work_dir/src/$family" ] || die "tag $tag has no common/ or $family/ folder"

	mkdir "$work_dir/pin"
	cp -R "$work_dir/src/common" "$work_dir/src/$family" "$work_dir/src/sync.sh" "$work_dir/pin/"
	hash_tree "$work_dir/pin" >"$work_dir/manifest"
	[ -s "$work_dir/manifest" ] || die "tag $tag has no files to pin"
}

# verify_pin: MANIFEST is the pinned commit's own, and the copy matches it,
# its sync.sh included. Catches a copy edited together with its MANIFEST,
# which --check can't see. Trustworthy only when this script came from
# upstream, not from the copy (verify_with_pinned_script, or README's
# verify_standards_pin).
verify_pin() {
	local tag commit
	tag="$(required_pin_value tag)"
	commit="$(required_pin_value commit)"
	[ -f "$MANIFEST_FILE" ] || die "standards/MANIFEST is missing; run standards/sync.sh to restore the copy"
	fetch_tag "$OFFICIAL_SOURCE" "$(required_pin_value family)" "$tag" "$commit"
	if ! cmp -s "$work_dir/manifest" "$MANIFEST_FILE"; then
		diff -- "$work_dir/manifest" "$MANIFEST_FILE" | sed -n 's/^[<>] /  /p' >&2 || true
		die "standards/MANIFEST doesn't match pin $tag at ${commit:0:12}; run standards/sync.sh to restore the copy"
	fi
	check_copy --quiet
	printf 'standards: copy matches pin %s (%s) at %s upstream\n' "$tag" "$(required_pin_value family)" "${commit:0:12}"
}

# verify_with_pinned_script: fetches the pinned commit and runs its own
# sync.sh against this copy, so the result doesn't rest on this script.
verify_with_pinned_script() {
	fetch_tag "$OFFICIAL_SOURCE" "$(required_pin_value family)" "$(required_pin_value tag)" "$(required_pin_value commit)"
	local status=0
	bash "$work_dir/src/sync.sh" --verify "$STANDARDS_DIR" || status=$?
	return "$status"
}

# copy_tag SOURCE FAMILY TAG [EXPECTED_COMMIT]: replaces the copy with TAG.
copy_tag() {
	local source=$1 family=$2 tag=$3 commit
	fetch_tag "$@"
	commit=$fetched_commit
	if in_work_tree; then
		sed 's/^[0-9a-f]*  //' "$work_dir/manifest" | git_ignored --no-index >"$work_dir/ignored"
		if [ -s "$work_dir/ignored" ]; then
			sed 's/^/  /' "$work_dir/ignored" >&2
			die "the project's git ignores these pinned files; narrow its ignore rules so the copy can be committed"
		fi
	fi

	find "$STANDARDS_DIR" -mindepth 1 -maxdepth 1 ! -name VERSION ! -name sync.sh -exec rm -rf -- {} +
	cp -R "$work_dir/pin/common" "$work_dir/pin/$family" "$STANDARDS_DIR/"
	# Replace this running script by rename, so bash keeps reading the old file.
	cp "$work_dir/pin/sync.sh" "$STANDARDS_DIR/sync.sh.new"
	chmod +x "$STANDARDS_DIR/sync.sh.new"
	mv -f -- "$STANDARDS_DIR/sync.sh.new" "$STANDARDS_DIR/sync.sh"
	printf 'source: %s\nfamily: %s\ntag: %s\ncommit: %s\n' "$source" "$family" "$tag" "$commit" >"$VERSION_FILE"
	cp "$work_dir/manifest" "$MANIFEST_FILE"
	printf 'standards: copied %s (%s) at %s\n' "$tag" "$family" "${commit:0:12}"
}

main() {
	[ -f "$VERSION_FILE" ] || die "no standards/VERSION; create it with 'source:' and 'family:' lines first"
	local source family old_tag new_tag
	source="$(required_pin_value source)"
	[ "$source" = "$OFFICIAL_SOURCE" ] ||
		die "source '$source' isn't the official $OFFICIAL_SOURCE; only the owner changes where standards come from"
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
	--verify)
		[ $# -le 2 ] || die "--verify takes at most one folder"
		if [ $# -eq 2 ]; then verify_pin; else verify_with_pinned_script; fi
		;;
	--bump)
		[ $# -le 2 ] || die "--bump takes at most one tag"
		old_tag="$(pin_value tag)"
		new_tag="${2:-$(latest_tag "$source")}"
		[ -n "$new_tag" ] || die "no vX.Y.Z tags found at $source"
		[[ $new_tag =~ $TAG_PATTERN ]] || die "'$new_tag' isn't a vX.Y.Z tag"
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
	*) die "unknown option '$1' (use --check, --verify [DIR], --bump [TAG] or nothing)" ;;
	esac
}

main "$@"
