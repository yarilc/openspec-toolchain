# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- The shared release files (`.github/scripts/`, `.github/workflows/` and
  `tests/test_reference_copy.py`) moved from `kit-ref-6` to `kit-ref-9`
  (through `kit-ref-7` and `kit-ref-8`), following the monorepo's rename from
  `hull-core` to `hull`.
- The recipe check tests now use a `hull` checkout (`HULL_REFERENCE_DIR`, or
  else the sibling `hull`).

### Fixed

- The registration hint of `build.sh` and `build.ps1` names every Hull
  wrapper, `hull-opal` included, in the order of `README.md`.
- `README.md` counts the 65 npm dependencies that the bundle holds besides
  OpenSpec, and states that the `x86_64` toolchain is verified end to end, as
  `release-smoke.json` records for `1.1.0`.
- `README.md` no longer mentions mirror smoke tests: the kit has none.
- `README.md` names the seven Hull products, the library and snapshot paths on
  macOS and Windows, host CA trust in `--hull-setup` and `--hull-install`, the
  `hull` Podman Machine (instead of a running machine), the recreation steps
  on macOS and Windows, and `tests\build_ps1_tests.ps1` on both Windows test
  commands (plus `pwsh` on Linux or macOS).
- `tests/test_readme.py` accepts `--hull-install` as a wrapper option.
- The `check_trusted_dir` docstring in `build.sh` and the spec requirement
  name `hull` instead of `hull-core`, and the example version in
  `tools/update-lock.sh` is `2.4.1`.

## [1.1.0] - 2026-12-21

### Changed

- Updated the bundled `@fission-ai/openspec` CLI from `2.3.0` (bundle SHA-256 `42f0fcf7ade9...`) to `2.4.1` (bundle SHA-256 `54c122cee8cf9346644608961824e10d09f94e576a0ebced8e2ad40127beebcb`; transitive updates `skills` `1.9.0` to `1.9.1` and `brace-expansion` `5.1.4` to `5.1.6`).
- The README installs, upgrades and rolls back the kit from its verified GitHub Release, extracted under `~/kits/` or `C:\Kits\`, instead of a clone of `main`. Cloning, smoke tests and host unit tests moved to the section "Maintainers: working from a clone".
- When the kit has no `tests/` directory to register from, `build.sh` and `build.ps1` now tell the operator to move the kit into a subdirectory such as `~/kits/` or `C:\Kits\`, instead of cloning it again.
- The release packaging (hull-core `kit-ref-4`) refuses a README whose release archive names or download paths name another version than `VERSION`, or that names no archive of `VERSION`.

### Fixed

- The `build.ps1` test "A rebuild replaces the recipe" compares the recipe directory's file names in ordinal order, so it also passes on Windows PowerShell 5.1, whose culture-sensitive sort placed the hyphen differently.

### Pinned components

- OpenSpec `2.4.1` (`@fission-ai/openspec`, offline bundle SHA-256 `54c122cee8cf9346644608961824e10d09f94e576a0ebced8e2ad40127beebcb`)
- Node.js `24.24.0` runtime under `node/` (SHA-256 pinned for `x86_64` and `aarch64`)

## [1.0.1] - 2026-12-13

### Fixed

- The release archives now include `tools/bundle.py`, the bundle assembler that `build.sh` and `build.ps1` load. The v1.0.0 archives omitted it, so building from them failed with `No module named 'bundle'`. The v1.0.0 Git tag was not affected.

## [1.0.0] - 2026-12-11

### Added

First stable release. Pinned components:

- OpenSpec 2.3.0 (offline bundle)
- Node.js 24.24.0 runtime under `node/` (SHA-256 pinned)

### Release process

- Published as a GitHub Release with reproducible source archives, `SHA256SUMS` and build provenance attestations, gated by kit CI and the operator smoke record `release-smoke.json` (x86_64 and aarch64).
