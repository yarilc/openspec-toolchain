# Proposal

## Why

OpenSpec 2.4.1 is an admitted update that makes scripted skill updates safer and includes the 2.4.0 improvements to presets and dedicated stores.

## What Changes

- Move the standalone OpenSpec bundle from OpenSpec 2.3.0 to OpenSpec 2.4.1, subject to the update admission policy.
- Regenerate `bundle/package.json` and `bundle/package-lock.json` with `tools/update-lock.sh 2.4.1`, and update both recipes to the resulting bundle digest and version.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-bundle` — Verify lockfile and reproducible bundle output report OpenSpec 2.4.1.
- `openspec-toolchain` — Version both installed recipes and the offline OpenSpec command at 2.4.1.

## Impact

- Affected repository — `openspec-toolchain`. `tools/update-lock.sh` compares the assembled bundle to npm without lifecycle scripts. Each recipe pins the same bundle and a separate architecture-specific Node runtime.
- Confirm both architecture kit release smokes with the generated archive and record them under the existing kit release procedure.
