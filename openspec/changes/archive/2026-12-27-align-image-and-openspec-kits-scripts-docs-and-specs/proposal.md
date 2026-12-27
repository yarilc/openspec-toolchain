# Proposal

## Why

The audit of the image and OpenSpec kits against hull-core found operator-facing drift in this kit. The registration hint of `build.sh` and `build.ps1` omits `hull-opal` and lists the wrappers in another order than `README.md`. `README.md` line 7 counts 66 npm dependencies, while `bundle/package-lock.json` holds 65 besides OpenSpec; line 19 still says that `x86_64` was verified end to end only on `aarch64`, although `release-smoke.json` records an `x86_64` pass for `1.1.0`. Line 264 mentions mirror smoke tests, which this kit does not have. In `docs/validation.md`, the "Pre-fix reproduction" paragraph of `fix-windows-recipe-permissions` sits at line 198, inside the Kit pin refresh record. The spec lists the session smoke test among the operator documentation and lacks requirements that hull-core sets for every kit. Fixing this before the next patch release keeps the kit's text in line with the wrappers that `1.1.0` operators run.

## What Changes

- `build.sh` (`WRAPPERS`, line 26) and `build.ps1` (`$Wrappers`, line 46) name `hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`, the order of `README.md`, instead of `hull-core, hull-amber, hull-jade, hull-slate, hull-quartz or hull-cobalt`. Python and PowerShell host tests check the printed hint of each script.
- `README.md`:
  - line 7 counts "65 npm dependencies";
  - the `x86_64` row of the architecture table (line 19) ends with "Pinned; verified end to end";
  - the "Mirror smoke tests are manual checks outside this gate." sentence (line 264) is removed, and the rest of its paragraph stays.
- `docs/validation.md`: the "Pre-fix reproduction" paragraph moves back into the `fix-windows-recipe-permissions` record, under its own heading.
- `CHANGELOG.md`: a `### Fixed` list under `## [Unreleased]`.
- `docs/validation.md`: a new record of this change.
- Spec: "Registration hint names every Hull wrapper", "Operators install the kit from verified releases", "A kit outside a subdirectory stops with relocation guidance" are added; "Operator documentation" is modified.
- Nothing changes in `VERSION` (`1.1.0`), the `## [1.1.0]` and earlier sections of `CHANGELOG.md`, `recipes/`, `bundle/package-lock.json`, `tools/bundle.py`, `.github/`, `release.json`, `release-smoke.json` and `tests/smoke-openspec.sh`. The bundle, recipe and archive contents stay the same apart from the corrected text.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-toolchain`: adds "Registration hint names every Hull wrapper", "Operators install the kit from verified releases", "A kit outside a subdirectory stops with relocation guidance". "Operator documentation" replaces "upgrades, rollback and the session smoke test" with release upgrades and rollback and the `--hull-toolchain verify openspec` check.

## Impact

- Files: `build.sh`, `build.ps1`, `README.md`, `CHANGELOG.md`, `docs/validation.md`, `tests/test_build_sh.py`, `tests/test_readme.py` and `tests/build_ps1_tests.ps1`.
- Operators: the printed hint and `README.md` name every wrapper and the `hull` machine, and the recovery after a Podman Machine recreation matches what hull-core does. Registered toolchains need no action.
- Maintainers: the host tests fail when a script's wrapper list or the corrected README text drifts.
- No change to dependencies, pinned inputs, the release workflow or the kit version.
