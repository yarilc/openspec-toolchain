#!/usr/bin/env bash
# Offline smoke test for the openspec toolchain inside a sandbox session.
#
# Run inside a sandbox session started after --hull-toolchain add of the
# generated recipe, from any directory:
#   bash tests/smoke-openspec.sh
#
# It checks that openspec comes from the toolchain and prints the recipe's
# version, that the session settings are set, that both state paths are
# writable directories, and that openspec validate --all passes on a temporary
# sample project. It removes its temporary files.
set -Eeuo pipefail

fail() {
    printf 'openspec-toolchain smoke test: %s\n' "$*" >&2
    exit 1
}

work=''
cleanup() {
    local status=$?
    if [[ -n "$work" && -e "$work" ]]; then
        chmod -R u+w -- "$work" 2>/dev/null || true
        rm -rf -- "$work"
    fi
    if ((status == 0)); then
        printf 'OpenSpec smoke test passed (openspec %s).\n' "${expected_version:-unknown}"
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

kit=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
toolchains_root=${HULL_TOOLCHAINS_MOUNT:-/toolchains}
toolchain=$toolchains_root/openspec

[[ -d "$toolchain" ]] \
    || fail "the openspec toolchain is not in this session ($toolchain not found); build and register it on the host as README.md describes, then start a new session."

expected_version=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["version"])' \
    "$kit/recipes/openspec.x86_64.json") || fail "cannot read the expected version from $kit/recipes."

openspec_bin=$(command -v openspec 2>/dev/null || true)
[[ -n "$openspec_bin" ]] || fail "openspec is not on PATH; the recipe is a default toolchain, so start a new session after --hull-toolchain add."
[[ "$openspec_bin" == "$toolchain/bin/openspec" ]] \
    || fail "expected openspec at $toolchain/bin/openspec, got: $openspec_bin"

version=$(openspec --version 2>&1) || fail 'openspec --version failed.'
[[ "$version" == "$expected_version" ]] || fail "expected openspec $expected_version, got: $version"

[[ "${OPENSPEC_NO_UPDATE_CHECK:-}" == 1 ]] \
    || fail "expected OPENSPEC_NO_UPDATE_CHECK=1, got: ${OPENSPEC_NO_UPDATE_CHECK:-<unset>}"
[[ "${OPENSPEC_TELEMETRY:-}" == 0 ]] \
    || fail "expected OPENSPEC_TELEMETRY=0, got: ${OPENSPEC_TELEMETRY:-<unset>}"
[[ "${OPENSPEC_SKILLS_SCOPE:-}" == project ]] \
    || fail "expected OPENSPEC_SKILLS_SCOPE=project, got: ${OPENSPEC_SKILLS_SCOPE:-<unset>}"
[[ "${OPENSPEC_NO_COMPLETIONS:-}" == 1 ]] \
    || fail "expected OPENSPEC_NO_COMPLETIONS=1, got: ${OPENSPEC_NO_COMPLETIONS:-<unset>}"

for state in .config/openspec .local/share/openspec; do
    dir=$HOME/$state
    [[ -d "$dir" ]] || fail "the toolchain state path $dir is not a directory."
    probe=$(mktemp "$dir/.openspec-smoke.XXXXXX" 2>/dev/null) || fail "the toolchain state path $dir is not writable."
    rm -f -- "$probe"
done

work=$(mktemp -d "${TMPDIR:-/tmp}/openspec-smoke.XXXXXX") || fail 'cannot create a temporary directory.'
mkdir -p "$work/openspec/specs/greeting" "$work/openspec/changes"
printf 'schema: spec-driven\n' > "$work/openspec/config.yaml"
cat > "$work/openspec/specs/greeting/spec.md" <<'SPEC'
# greeting Specification

## Purpose
Prints a greeting for the openspec toolchain smoke test.

## Requirements
### Requirement: Greeting
The tool SHALL print a greeting.

#### Scenario: Greeting printed
- **WHEN** the tool runs
- **THEN** it prints a greeting
SPEC

(cd "$work" && openspec validate --all) || fail 'openspec validate --all failed on the sample project.'
