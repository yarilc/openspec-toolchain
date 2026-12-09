#!/usr/bin/env bash
# Maintainer procedure: regenerate bundle/package-lock.json for an OpenSpec
# version and check the kit's assembler against npm (design D8).
#
# Usage: tools/update-lock.sh VERSION [--ca-bundle FILE]
#
# Needs network access, npm and python3. Everything runs in a private
# temporary directory with a private npm cache:
#   1. write package.json for @fission-ai/openspec VERSION;
#   2. npm install --package-lock-only --ignore-scripts;
#   3. npm ci --ignore-scripts --omit=dev --no-bin-links on that lockfile;
#   4. assemble the bundle with tools/bundle.py (no committed SHA-256 check);
#   5. compare both trees file by file, by content and executable bit;
#   6. print the bundle SHA-256.
# bundle/ is updated only when the trees match. Copy the printed SHA-256 into
# both recipes (and their version), then run the unit tests.
set -Eeuo pipefail

die() { printf 'update-lock.sh: %s\n' "$*" >&2; exit 1; }

kit=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
version=''
ca_args=()
while (($#)); do
    case "$1" in
        --ca-bundle) (($# >= 2)) || die '--ca-bundle needs a file'; ca_args=(--ca-bundle "$2"); shift 2 ;;
        -h|--help) sed -n '2,/^[^#]/s/^# \{0,1\}//p' "${BASH_SOURCE[0]}"; exit 0 ;;
        -*) die "unknown option: $1" ;;
        *) [[ -z "$version" ]] || die 'give one version'; version=$1; shift ;;
    esac
done
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die 'give the OpenSpec version, for example 2.3.0'
command -v npm >/dev/null || die 'npm is not installed'
command -v python3 >/dev/null || die 'python3 is not installed'

work=$(mktemp -d "${TMPDIR:-/tmp}/openspec-update-lock.XXXXXX")
cleanup() { chmod -R u+w -- "$work" 2>/dev/null || true; rm -rf -- "$work"; }
trap cleanup EXIT

project=$work/project
mkdir -p "$project"
export npm_config_cache=$work/npm-cache npm_config_update_notifier=false \
    npm_config_audit=false npm_config_fund=false
python3 -I - "$project/package.json" "$version" <<'PY'
import json, sys
path, version = sys.argv[1:]
data = {'name': 'openspec-toolchain-bundle', 'private': True,
        'dependencies': {'@fission-ai/openspec': version}}
with open(path, 'w', encoding='utf-8', newline='\n') as handle:
    handle.write(json.dumps(data, indent=2) + '\n')
PY

(cd "$project" && npm install --package-lock-only --ignore-scripts) >&2
cp -- "$project/package-lock.json" "$work/package-lock.json"
(cd "$project" && npm ci --ignore-scripts --omit=dev --no-bin-links) >&2

sha256=$(python3 -I "$kit/tools/bundle.py" assemble --no-verify \
    --lockfile "$work/package-lock.json" --output "$work/bundle.tar" "${ca_args[@]}")
python3 -I "$kit/tools/bundle.py" compare "$work/bundle.tar" "$project" \
    || die 'the assembled tree differs from npm ci; bundle/ is unchanged'

cp -- "$project/package.json" "$kit/bundle/.package.json.new"
cp -- "$work/package-lock.json" "$kit/bundle/.package-lock.json.new"
mv -f -- "$kit/bundle/.package.json.new" "$kit/bundle/package.json"
mv -f -- "$kit/bundle/.package-lock.json.new" "$kit/bundle/package-lock.json"

printf 'OpenSpec %s: no difference from npm ci.\n' "$version"
printf 'Bundle SHA-256: %s\n' "$sha256"
printf 'Copy it into recipes/openspec.x86_64.json and recipes/openspec.aarch64.json.\n'
