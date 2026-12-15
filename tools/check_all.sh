#!/usr/bin/env bash
# The gate every PR passes before review: run from anywhere in the repo.
#   tools/check_all.sh
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

standards/sync.sh --check
