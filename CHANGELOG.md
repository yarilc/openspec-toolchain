# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
