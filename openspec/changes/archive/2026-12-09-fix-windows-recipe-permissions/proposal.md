# Proposal

## Why

On Windows 11, `build.ps1` can report success and print a registration command for a recipe that Hull rejects because WSL DrvFS exposes it as writable by group and others. Marking the generated JSON read-only let the operator register OpenSpec 2.3.0 with `hull-opal` and pass the session smoke test.

## What Changes

- Set the Windows read-only attribute on the generated recipe JSON before reporting a successful build.
- Allow a rebuild to replace an already read-only recipe atomically and leave the published recipe read-only.
- Cover first builds, rebuilds, and failed replacement in the PowerShell tests. Document the expected registration flow on Windows.

## Capabilities

### New Capabilities

### Modified Capabilities

- `openspec-toolchain` requires Windows builds to publish read-only recipes that pass the Hull permission check on default DrvFS, including after a rebuild.

## Impact

The change affects recipe publication in `build.ps1`, its PowerShell tests, and the Windows instructions in `README.md`. It keeps the existing recipe and bundle paths so Hull can continue to find the bundle during restore.
