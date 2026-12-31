# Validation record

## align-cli-kits-docs-and-specs (2026-12-31)

Maintenance change on branch `align-cli-kits-docs-and-specs`: it aligns the
spec, `build.sh`, `tools/update-lock.sh`, `README.md` and `tests/test_readme.py`
with the renamed `hull` monorepo and its platform guides, records the `kit-ref-7`
to `kit-ref-9` adoptions, records `v1.1.0` publication, closes stale
follow-ups and puts all sections newest first. The OpenSpec and Node.js pins,
the bundle, the recipes, `VERSION` (`1.1.0`) and the release archive file list
do not change.

### Environment

- Linux `aarch64`, Python 3.11.2, OpenSpec 2.4.1, rootless Podman without
  network for the test containers.
- Host unit tests ran in a fresh private `0700` directory under the workspace
  `.scratch/<topic>/`, with `TMPDIR`, `HULL_TEST_TMPDIR`,
  `OPENSPEC_TOOLCHAIN_TEST_TMPDIR`, `HULL_REFERENCE_DIR=<workspace>/hull` and
  `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`.
- PowerShell tests ran offline in `localhost/powershell:1.1.0` (PowerShell
  7.6.11, non-root `ubuntu` user, read-only kit, private `0700` tmpfs subdir);
  PSScriptAnalyzer 1.25.0 ran through `hull/tools/powershell.sh` with
  `HULL_POWERSHELL_IMAGE=localhost/powershell:1.1.0`.
- The test suites ran from prepared scripts that each wrote their own log;
  every result below was checked directly against its log.

### Changes

- `build.sh`: `check_trusted_dir` docstring names `hull/setup/common.py:trusted()`.
- `tools/update-lock.sh`: version error example names `2.4.1`.
- `README.md`: names the seven Hull products, the library and snapshot paths on
  macOS and Windows, host CA trust in `--hull-setup` and `--hull-install`, the
  `hull` Podman Machine (instead of a running machine), recreation steps on
  macOS and Windows, and `tests\build_ps1_tests.ps1` on both Windows test
  commands (plus `pwsh -NoProfile -File tests/build_ps1_tests.ps1` for Linux
  or macOS).
- `tests/test_readme.py`: accepts `--hull-install` as a wrapper option.
- `CHANGELOG.md`: two `### Changed` and three new `### Fixed` bullets added
  under `## [Unreleased]` (keeping the three existing `### Fixed` bullets).
- `docs/validation.md`: this section, the `kit-ref-9` adoption section (noting
  `kit-ref-7` and `kit-ref-8`), `v1.1.0` publication, closed follow-ups, and
  all sections ordered newest first.

### Verification

| Check | Result |
| --- | --- |
| Task 1.1: baseline on `main` | Unit suite: `Ran 80 tests in 19.907s`, `OK`, temp dir empty. PowerShell: `Passed: 12, failed: 0, skipped: 2` (Windows-only cases). Inventory: exit 0, empty "Inventory gaps" and "Copies that differ". |
| Task 2.1: docstring and example version | `bash -n build.sh tools/update-lock.sh` exit 0; `grep -n "hull-core/" build.sh` and `grep -n "2\.3\.0" tools/update-lock.sh` printed nothing; `bash tools/update-lock.sh 1.2` exited nonzero printing `give the OpenSpec version, for example 2.4.1`; `test_build_sh.py`: `Ran 16 tests in 11.664s`, `OK`. |
| Task 3.1 red: `tests/test_readme.py` | Before widening the option set, with `--hull-install` in `README.md`: `Ran 9 tests in 0.011s`, `FAILED (failures=1)` — `test_build_sh_options_are_documented` failed with `AssertionError: '--hull-install' not found ... : README documents an unknown option --hull-install`. |
| Task 3.2 green: `README.md` and `tests/test_readme.py` | `test_readme.py` passed (in full suite below); `tr '\n' ' ' < README.md \| grep -c 'running Podman Machine'` printed `0`; macOS and Windows sections both name `--hull-toolchain restore`; Windows test block uses `tests\build_ps1_tests.ps1` on both lines and README keeps `tests/build_ps1_tests.ps1` for Linux/macOS; Markdown check: `problems 0`. |
| Task 4.1: `CHANGELOG.md` | `package_kit.py --check-version` printed `openspec-toolchain 1.1.0`; `--extract-notes 1.1.0` matched `main`; diff touches `## [Unreleased]` only. |
| Task 4.2: `docs/validation.md` | Sections 2 to 8 restructured newest first; all original lines (apart from the renamed heading) preserved (`0 missing`); trailing blank line removed; Markdown check: `problems 0`. |
| Task 5.1: full suites | Unit suite: `Ran 80 tests in 20.091s`, `OK`, temp dir empty. PowerShell: `Passed: 12, failed: 0, skipped: 2` (Windows-only cases). |
| Task 5.2: ShellCheck and PSScriptAnalyzer | ShellCheck pinned image `docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514` is absent locally (`podman image exists` exited 1); `bash -n build.sh bundle/openspec tools/update-lock.sh tests/smoke-openspec.sh` exited 0 instead. PSScriptAnalyzer 1.25.0 (`hull/tools/powershell.sh` with `localhost/powershell:1.1.0`): exit 0, no findings. |
| Task 5.3: packaging | `package_kit.py --check-tag v1.1.0` printed `openspec-toolchain v1.1.0`; dry run packaged 12 files and `sha256sum -c SHA256SUMS` reported `OK` for both archives. |
| Task 5.3: names, parity and inventory | `legacy-names.py .`: exit 0, no output. `parity.py check block` (from `hull`): exit 0, `block: aligned` and `claude: aligned`. `update-check.py inventory` (from `hull`): exit 0, empty "Inventory gaps" and "Copies that differ". |
| Task 5.3: text, OpenSpec and scope | `git diff --check main` exit 0; `openspec validate align-cli-kits-docs-and-specs --strict`: valid; `openspec validate --all --strict`: `Totals: 3 passed, 0 failed (3 items)`, 0 errors and 0 warnings; `git diff --exit-code main -- VERSION .github/ tests/test_reference_copy.py AGENTS.md CLAUDE.md release-smoke.json recipes/ bundle/` exit 0. |
| Task 5.5: privacy checks | `python3 -I -B .github/scripts/privacy.py staged` before committing and `python3 -I .github/scripts/privacy.py check --ref HEAD` after committing: both exit 0. |
| Record privacy check | No workstation path, personal detail or model name; Markdown check passed. |

### Unavailable in this session

- **ShellCheck image:** the pinned ShellCheck 0.12.0 image is not cached locally and tests ran offline; `bash -n` on all four shell scripts passed instead.
- **Windows PowerShell 5.1, recreated Podman Machine on macOS or Windows, and hosted CI on `x86_64`:** require a Windows/macOS host or a push.

### Follow-up

- The verifier checks the branch. The archiver syncs the delta into `openspec/specs/`, archives the change and merges locally with `--no-ff`. Nothing is pushed until the maintainer asks.

## kit-ref-9 adoption and hull rename (2026-12-30)

Maintenance update on branch `adopt-kit-ref-9-and-sync-hull-rename` (edit
commit `2e44ca3`, merged into `main` as `65f8a28` on 2026-12-30). It follows
the monorepo's rename from `hull-core` to `hull`. Earlier shared-file updates
were `kit-ref-7` (commit `9803711`, merged into `main` as `0e73d1b` on
2026-12-22) and `kit-ref-8` (commit `aa85232`, 2026-12-26).

### Changes

- `kit-ref-9` (`2e44ca3`, `git show --stat`: 8 files, 72 insertions,
  44 deletions): propagated `kit-ref-9` (`hull` commit `ca79dca2`) to
  `.github/scripts/package_kit.py`, `.github/workflows/ci.yml`,
  `.github/workflows/release.yml` and `tests/test_reference_copy.py`; synced the
  `AGENTS.md` family workspace block; updated `README.md`,
  `tests/kit_support.py` and `tests/test_recipes.py` for the `hull` checkout
  (assembling `hull-core` in temporary storage for the monorepo
  cross-validation tests).
- `kit-ref-8` (`aa85232`, `git show --stat`: 2 files, 5 insertions,
  3 deletions): `.github/scripts/privacy.py` and
  `tests/test_reference_copy.py`.
- `kit-ref-7` (`9803711`, `git show --stat`: 2 files, 10 insertions,
  4 deletions): `.github/scripts/privacy.py` and
  `tests/test_reference_copy.py`.

### Verification

This record holds no check results of these adoptions. The commit message of
`2e44ca3` summarizes the checks that ran for `kit-ref-9`:

- `tests/test_reference_copy.py`: `Ran 2 tests`, OK (0 skips).
- Unit suite (`OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`): `Ran 80 tests`, OK
  (0 skips).
- `package_kit.py --check-version` and `git diff --check main`: exit 0.

### Follow-up

- `hull`'s shared memory records the eleven toolchain kits pushed at
  `kit-ref-9`. This record holds no hosted CI result for those pushes.

## align-image-and-openspec-kits-scripts-docs-and-specs (2026-12-27)

### Environment

- Linux `aarch64`, Python 3.11.2, OpenSpec 2.4.1, rootless Podman without network for the test containers.
- Host unit tests ran in a fresh private `0700` directory under the workspace `.scratch/<topic>/`, with `TMPDIR`, `HULL_TEST_TMPDIR`, `OPENSPEC_TOOLCHAIN_TEST_TMPDIR`, `HULL_REFERENCE_DIR=<workspace>/hull-core` and `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`.
- PowerShell tests ran offline in `localhost/powershell:1.1.0` (PowerShell 7.6.11, non-root user, read-only kit, private tmpfs); PSScriptAnalyzer 1.25.0 ran through `hull-core/tools/powershell.sh`.

### Changes

- `build.sh` and `build.ps1`: the wrapper list names the seven wrappers in README order.
- `README.md`: the bundle count is 65 npm dependencies, the `x86_64` architecture row is pinned and verified end to end, and the mirror-smoke sentence was removed.
- `tests/test_build_sh.py`, `tests/test_readme.py` and `tests/build_ps1_tests.ps1`: wrapper-list assertions, lockfile/smoke-record README test and banner hint assertion.
- `docs/validation.md`: moved the "Pre-fix reproduction" paragraph, unchanged, under a new `### Pre-fix reproduction` heading in the `fix-windows-recipe-permissions` record before "Follow-up results (recorded 2026-12-22)"; added this record.
- Removed the ignored `.github/scripts/__pycache__/` directory from the working checkout.
- `CHANGELOG.md`: three `### Fixed` entries under `## [Unreleased]`.

### Verification

| Check | Result |
| --- | --- |
| Task 1.1 baseline on `main` | `tests/test_build_sh.py` `16` OK; `test_bundle.py` `37` OK; `test_readme.py` `8` OK; `test_recipes.py` `9` OK; `test_reference_copy.py` `2` OK; `test_release.py` `1` OK; `test_release_payload.py` `1` OK; `test_smoke.py` `5` OK; PowerShell: `Passed: 12, failed: 0, skipped: 2`; no known session failures. |
| Task 2.1 red: wrapper-list Python assertion | `tests/test_build_sh.py`: `Ran 16 tests`, `FAILED (failures=1)`; `test_default_build_installs_bundle_and_recipe` failed on the old list. |
| Task 2.2 red: wrapper-list PowerShell assertion | `Passed: 11, failed: 1, skipped: 2`; `Default x86_64 build installs the bundle and writes the recipe with its path` failed with `registration hint does not name all seven Hull wrappers`. |
| Task 2.3 green: wrapper list in both scripts | `tests/test_build_sh.py`: `Ran 16 tests`, `OK`; PowerShell: `Passed: 12, failed: 0, skipped: 2`; `grep -c hull-opal` reported 1 in each script; `bash -n build.sh` exit 0; PSScriptAnalyzer 1.25.0 exit 0 with 0 findings. |
| Task 3.1 red: lockfile and smoke-record README test | `tests/test_readme.py`: `Ran 9 tests`, `FAILED (failures=1)`; `test_bundle_count_and_architecture_status_match_the_lockfile_and_smoke_record` failed. |
| Task 3.2 green: README edits | `tests/test_readme.py`: `Ran 9 tests`, `OK`; Markdown check on `README.md`: `checked 1 files; problems 0`. |
| Task 4.1: validation paragraph move | `git diff main -- docs/validation.md` adds only `### Pre-fix reproduction` and moves the paragraph unchanged (4 insertions, 2 deletions); Markdown check on `docs/validation.md`: `checked 1 files; problems 0`. |
| Task 4.2: ignored cache removal | `.github/scripts/__pycache__/` removed; `git status --short --ignored .github/` prints nothing. |
| Task 5.1: changelog and release metadata | `package_kit.py --check-version` printed `openspec-toolchain 1.1.0`; `--extract-notes 1.1.0` matched the unchanged `1.1.0` notes; `test_release.py`: `Ran 1 test`, `OK`; `git diff main -- CHANGELOG.md` adds only the `### Fixed` entries between `## [Unreleased]` and `## [1.1.0]`. |
| Task 6.1: full checks on the branch | Host suite: `tests/test_build_sh.py` `16` OK; `test_bundle.py` `37` OK; `test_readme.py` `9` OK; `test_recipes.py` `9` OK; `test_reference_copy.py` `2` OK; `test_release.py` `1` OK; `test_release_payload.py` `1` OK; `test_smoke.py` `5` OK; temp directory empty. PowerShell: `Passed: 12, failed: 0, skipped: 2` (the two Windows-only cases); PSScriptAnalyzer 0 findings; `bash -n build.sh` exit 0. |
| Task 6.2: `package_kit.py` checks and dry run | `--check-version` printed `openspec-toolchain 1.1.0`; `--check-tag v1.1.0` printed `openspec-toolchain v1.1.0`; `--extract-notes 1.1.0` matched the unchanged notes; dry run printed `Packaged openspec-toolchain-v1.1.0.tar.gz and openspec-toolchain-v1.1.0.zip (12 files)`; `sha256sum -c SHA256SUMS` reported both `OK`. Dry-run digests: tar `9b773beeac04ecf2bab34cabbf5aa33076f5cbbf57e5ac3c9dc443082bafa3cf`, zip `bd5d8bf97ab3ba619a6f166bc3020898fd8b2daa2a5114b16421244102fd491a`. |
| Task 6.3: scope | `git diff --exit-code main -- VERSION recipes/ bundle/package-lock.json tools/bundle.py .github/ release.json release-smoke.json tests/smoke-openspec.sh` exited 0; `git diff --stat main` lists only `build.sh`, `build.ps1`, `README.md`, `CHANGELOG.md`, `docs/validation.md`, `tests/test_build_sh.py`, `tests/test_readme.py`, `tests/build_ps1_tests.ps1` and the change directory. |
| Task 6.4: text and inventory checks | `git diff --check main` exit 0; CRLF/BOM scan on changed files reported 0 problems; Markdown check on `README.md`, `CHANGELOG.md`, `AGENTS.md` and `docs/validation.md`: `checked 4 files; problems 0`; `legacy-names.py` exit 0 with no output; `update-check.py inventory --repo openspec-toolchain` exit 0 with empty `Inventory gaps` and `Copies that differ`. |
| Task 6.5: OpenSpec validation and archive simulation | `openspec validate align-image-and-openspec-kits-scripts-docs-and-specs --strict`: valid, exit 0; `openspec validate --all --strict`: `Totals: 3 passed, 0 failed (3 items)`, 0 errors and 0 warnings; scratch archive applied `+ 3 added, ~ 1 modified`; post-archive `openspec validate --all --strict`: `Totals: 2 passed, 0 failed (2 items)`, 0 errors and 0 warnings. |
| Record privacy check | The new validation record contains no workstation path, personal detail or model name; the Markdown check passed on it. |
| Task 6.7: privacy checks | `python3 -I .github/scripts/privacy.py staged` exit 0 before each commit; `python3 -I .github/scripts/privacy.py check --ref refs/heads/align-image-and-openspec-kits-scripts-docs-and-specs` exit 0 on implementation commit `d6cbbbd697d3a7e856a1751e83d5829fd765ec92` and on the final record commit. |

### Unavailable in this session

- **ShellCheck image:** the pinned image `docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514` is not present in the session engine (`podman image exists` exited 1); `bash -n build.sh` passed instead.
- **markdownlint:** markdownlint is not installed in this session; the relative-link, anchor and GFM table-cell check replaced it and found no problem.
- **Live image builds and Hull session smoke tests:** no live image build or live Hull session with a registered kit is available in this session; the images, recipes and smoke scripts were not changed.
- **Windows PowerShell 5.1, the Windows read-only attribute and a Podman Machine recreation:** these checks need a Windows host, Windows PowerShell 5.1 and a recreated Podman Machine on Windows or macOS; the Linux run covers only the non-Windows paths, and the two Windows-only PowerShell cases were skipped.

### Follow-up

Done since this section was written: the change was archived (`03d41f4`), merged locally into `main` (`cc4b9ae`) on 2026-12-27, and pushed with `kit-ref-9` (see "kit-ref-9 adoption and hull rename"). The bullets below were open when this section was written.

- Merge the branch locally into `main`; push only when the user asks, then confirm hosted CI `verify` on `x86_64`.
- Archive the change after review, and verify `openspec validate --all --strict` on the archived result.

## Release v1.1.0 (2026-12-21)

Release candidate preparation on branch `prepare-v1.1.0` (edit commit
`3fb90ea`). The previous pin refresh on `main` (`d4a16a516c60`) passed hosted
GitHub Actions `ci.yml` (`verify`, run `50848639439`, attempt 1).

### Changes

- Bumped `VERSION` from `1.0.1` to `1.1.0`, promoted `## [Unreleased]` in
  `CHANGELOG.md` to `## [1.1.0] - 2026-12-21` with pinned components, and
  updated `README.md` and `tests/build_ps1_tests.ps1` to `1.1.0`.
- Left `release-smoke.json` unchanged pending operator smoke runs on `x86_64`
  and `aarch64` against the merged candidate commit.

### Verification

Unit tests and metadata/packaging checks ran in a `Gemini Hydrogen` subagent
from a prepared script with its own scratch directory and log; every result
was verified directly against the log.

| Check | Result |
| --- | --- |
| `package_kit.py --check-version`, `--check-tag v1.1.0`, `--extract-notes 1.1.0`, `--report-smoke` | Pass (`openspec-toolchain 1.1.0`, `v1.1.0`; `--report-smoke` notes `release-smoke.json` does not yet record `1.1.0`) |
| Reproducible packaging dry-run (`v1.1.0` x2 + `sha256sum -c` + `cmp SHA256SUMS`, 12 files) | Pass |
| Host unit tests (with `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`: `test_build_sh` 16, `test_bundle` 37, `test_readme` 8, `test_recipes` 9, `test_reference_copy` 2, `test_release` 1, `test_release_payload` 1, `test_smoke` 5) | Pass: 79 tests, OK (0 skipped) |
| PSScriptAnalyzer 1.25.0 (0 findings) and `tests/build_ps1_tests.ps1` (PowerShell 7.6.11 on Linux) | Pass: 12 passed, 0 failed, 2 skipped (Windows-only) |
| `openspec validate --all --strict`, `legacy-names.py`, CRLF check, `git diff --check`, `privacy.py` | Pass |

### Publication

Facts of `hull`'s record "Kit release v1.1.0 (2026-12-21)" in `docs/validation/archive/hull-core.md` (on `kit-ref-6`, `cff7736`):

- **Candidate:** `8371d6d073b7`, the commit that the operator smoke ran on.
- **Tagged commit:** `474e23c6779b`, the merge of `release-smoke.json`, the only file changed after the candidate.
- **Smoke:** on 2026-12-21 the operator confirmed every required offline smoke test of the ten updated toolchains, this kit included, on `x86_64` (Windows 11 with WSL, Podman Machine) and `aarch64` (Apple Silicon macOS, Podman Machine) under Hull `v1.2.0`.
- **Hosted CI:** `ci.yml` on the tagged commit, run `50903580693` (`verify`, attempt 1).
- **Release:** `release.yml` run `50904448167` (attempt 1) published [v1.1.0](https://github.com/yarilc/openspec-toolchain/releases/tag/v1.1.0) with 12 files.
- **Published assets:** the session checked the asset names, the tag, the release notes, the checksums and a byte-identical rebuild on 2026-12-21; the operator then verified the attestation signatures with `tools/verify-published-release.py --kit v1.1.0` for all ten kits.

### Follow-up

Done on 2026-12-21: the operator smoke runs, the `release-smoke.json` record, the push, hosted CI and the `v1.1.0` tag (see "Publication"). The bullets below were open when this section was written.

- Merged locally into `main`, awaiting push and hosted CI `verify` on the
  candidate commit.
- Operator smoke runs on `x86_64` and `aarch64` (`tests/smoke-openspec.sh`
  for OpenSpec `2.4.1` under Hull `v1.2.0`), then record only
  `release-smoke.json`, push, verify CI, and tag `v1.1.0`.
## Kit pin refresh (2026-12-21)

Maintenance update on branch `refresh-kit-pins` (edit commit `015f98e`),
applying the admitted OpenSpec CLI update from the family-wide
"Kit update check (2026-12-21)" in `hull-core` `docs/validation.md`. Removed
the superseded OpenSpec plan `openspec/changes/upgrade-openspec-bundle` per
`define-two-cycle-process`.

### Environment

- Hull session on Linux `aarch64` (Debian 12 runtime image), Python 3.11.2,
  Node.js 24.24.0 / npm, OpenSpec 2.3.0, with network access enabled for
  `tools/update-lock.sh 2.4.1` and bundle assembly.
- PowerShell checks ran offline in `localhost/powershell:1.0.0` (PowerShell
  7.6.11 LTS, PSScriptAnalyzer 1.25.0).
- ShellCheck 0.12.0 ran offline via `hull-core/tools/shellcheck.sh`
  (`docker.io/koalaman/shellcheck@sha256:f619045892a01fc24fca1f0e496db18fc4f8db6f71bd691d3042ad33bfac6514`,
  `linux/amd64` under emulation).
- `hull-core` reference: sibling checkout (`HULL_REFERENCE_DIR`) with
  `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`.

### Admission

Check time: `2026-12-21T16:19Z` (36-hour threshold: `2026-12-20T04:19Z`).

| Input | Previous pin | Releases after the pin (publication time, source) | Excluded (condition, source read) | Decision | Pending (candidate at) |
| --- | --- | --- | --- | --- | --- |
| `@fission-ai/openspec` bundle (`bundle/package-lock.json`) | `2.3.0` (bundle SHA-256 `42f0fcf7ade9`) | `2.4.0` (12-11T22:54Z), `2.4.1` (12-12T21:06Z); npm `time`, later than GitHub | none; GitHub release notes read (`2.4.0` presets and dedicated store checkouts; `2.4.1` protects edited global skills in non-interactive runs and persists `skillsScope: project`). Transitive changes in the 66-package lockfile: `skills` `1.9.0` -> `1.9.1` (11-27T05:08Z) and `brace-expansion` `5.1.4` -> `5.1.6` (12-17T09:29Z). OSV reports only the known `tar@7.5.24` 22 advisories outside the family's use (`skills` 1.9.1 still allows `tar ^7.5.22`) | admit `2.4.1` (bundle SHA-256 `54c122cee8cf9346644608961824e10d09f94e576a0ebced8e2ad40127beebcb`) | none |
| Bundled Node.js 24 (`recipes/openspec.{x86_64,aarch64}.json`) | `v24.24.0` | none (`nodejs.org/dist/index.json`) | none | keep | none |

### Main spec lines updated in place

- `openspec/specs/openspec-bundle/spec.md`: lines 10, 14, 52, 82 (`2.3.0` -> `2.4.1`).
- `openspec/specs/openspec-toolchain/spec.md`: lines 10, 53, 111 (`2.3.0` -> `2.4.1`).

### Verification

Unit tests ran in a `Gemini Hydrogen` subagent from a prepared script with its
own scratch directory and log; the report was verified directly against the
log.

| Check | Result |
| --- | --- |
| `bash tools/update-lock.sh 2.4.1` | Pass: "The bundle tree matches the npm tree. OpenSpec 2.4.1: no difference from npm ci."; 66 packages, bundle SHA-256 `54c122cee8cf9346644608961824e10d09f94e576a0ebced8e2ad40127beebcb` |
| `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1 HULL_REFERENCE_DIR=<workspace>/hull-core python3 -B -m unittest discover -v -s tests -p 'test_*.py'` | Pass: 79 tests, OK (0 skipped) |
| Real `./build.sh` bundle assembly + offline `bash tests/smoke-openspec.sh` against assembled `aarch64` toolchain root | Pass: SHA-256 `54c122cee8cf9346644608961824e10d09f94e576a0ebced8e2ad40127beebcb`; `OpenSpec smoke test passed (openspec 2.4.1).` |
| `hull-core/tools/shellcheck.sh` + ShellCheck 0.12.0 on `bundle/openspec` (warning level) | Pass: 0 findings |
| PSScriptAnalyzer 1.25.0 (warning/error) on `build.ps1` and `tests/build_ps1_tests.ps1` | Pass: 0 findings |
| `tests/build_ps1_tests.ps1` (PowerShell 7.6.11 on Linux) | Pass: 12 passed, 0 failed, 2 skipped (Windows-only read-only and UNC cases) |
| `openspec validate --all --strict` | Pass: 2 passed, 0 failed |
| Reproducible packaging dry-run (`package_kit.py` twice + `sha256sum -c` + `cmp SHA256SUMS`), `--check-version`, `--check-tag` | Pass |
| `legacy-names.py`, CRLF check, `git diff --cached --check`, `privacy.py identity`, `privacy.py staged` | Pass |

### Unavailable in this session

- **Windows PowerShell 5.1, `x86_64` end-to-end toolchain root, and host `--hull-toolchain add`:**
  session is `aarch64` without a Windows host or host wrapper CLI.

### Follow-up

Done since this section was written: the refresh shipped in `v1.1.0` (see "Release v1.1.0"). The `tar@7.5.24` watch stays open in `hull`'s shared memory. The bullets below were open when this section was written.

- Merged locally into `main`, awaiting push by the user and confirmation of
  hosted CI `verify` on the pushed commit.
- Watch remains open in `hull-core` shared memory for an upstream OpenSpec
  release moving to `skills >= 1.11.0` (`tar >= 8.1.5`).
- Candidate `v1.1.0` packaging and operator smokes on `x86_64` and `aarch64`
  when the user starts the next kit release.

## `fix-windows-recipe-permissions` (2026-12-09)

### Environment

- A hull session on Linux `aarch64` (Python 3.11.2), with the same workspace and temporary-directory setup as above: `OPENSPEC_TOOLCHAIN_TEST_TMPDIR` pointed to a private `0700` directory on the workspace disk, because `/tmp` is not executable here.
- PowerShell came from the operator's `localhost/powershell:1.0.0` toolchain image (PowerShell 7.6.11 LTS, PSScriptAnalyzer 1.24.0) on Ubuntu 24.04, run offline. The kit was mounted at `/mnt/kits/openspec-toolchain`; mounting it at `/` breaks the existing test's register-directory heuristic, not the build.
- hull-core reference: the sibling `HULL_REFERENCE_DIR=<workspace>/hull-core` checkout, with `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`.

### Results

| Check | Task | Result |
| --- | --- | --- |
| `tests/build_ps1_tests.ps1` on PowerShell 7.6.11 on Linux | 2.1 | Pass: 11 passed, 0 failed, 2 skipped. Both skips are Windows-only cases: the new failed replacement of a read-only recipe and the existing UNC path refusal. The rebuild case now builds `aarch64` over the first `x86_64` build and asserts the recipe text was replaced; the first build, rebuild and `-NoRegisterHint` cases check the read-only attribute on Windows. |
| PSScriptAnalyzer 1.24.0 at warning level on `build.ps1` and `tests/build_ps1_tests.ps1` | 2.1 | Pass: no findings in either file. |
| Shared publication path | 2.1 | Pass: `build.sh` (`tools/bundle.py install` plus `write_atomic`) and `build.ps1` (staged file plus `File.Move`/`File.Replace`) both publish the same `openspec-2.3.0.json` at the same recipe directory, with the bundle path substituted, LF and UTF-8 without BOM. The change only adds the Windows attribute step around that path; `tests/test_build_sh.py`, `tests/test_recipes.py` and `tests/build_ps1_tests.ps1` cover both publications. |
| `python3 -m unittest discover -s tests -v` with the maintainer gate and sibling hull-core | 2.1 | Pass: `Ran 72 tests`, `OK`, no skips. |
| `python3 -m unittest discover -s tests -p test_readme.py` | 1.3 | Pass: 6 tests. |
| `openspec validate --all --strict` and `openspec validate fix-windows-recipe-permissions --strict` | 2.1 | Pass: 3 items passed, 0 failed; the change is valid. |
| `git diff --check` | 2.1 | Pass: no whitespace errors. |

### Deferred to after closure

Per the operator's decision, Windows host verification is not part of this change and will be run after closure:

- **Windows PowerShell 5.1 and PowerShell 7 on Windows**: `tests/build_ps1_tests.ps1`, including the read-only attribute assertions and the failed-replacement regression. Both cases are `-WindowsOnly` and were skipped in this Linux session; File.Replace and DrvFS attribute projection cannot be reproduced here.
- **Windows 11 end to end**: a build and rebuild in one recipe directory with bundle reuse, `hull-opal --hull-toolchain check` and `add` on the generated recipe as-is, and `bash tests/smoke-openspec.sh` in a new session.

### Pre-fix reproduction

Pre-fix reproduction (operator, Windows 11, profile anonymized): before the JSON was marked read-only, `hull-opal --hull-toolchain add` failed with `Toolchain recipe must be owned by caller or root and not group/other writable: /mnt/c/Users/operator/AppData/Local/openspec-toolchain/openspec-2.3.0.json`. After setting `(Get-Item -LiteralPath $recipe).IsReadOnly = $true` by hand, `check` reported "Toolchain recipe openspec 2.3.0 passes the check" and `add` installed the toolchain. This is the manual workaround that the updated `build.ps1` replaces, not verification of the automated build.

### Follow-up results (recorded 2026-12-22)

The deferred Windows checks ran later, during family-wide work. `hull-core` `docs/validation.md` holds their results:

- **`tests/build_ps1_tests.ps1` on Windows**: all 13 cases passed on PowerShell 7.7 at the published `main` `de1a81e`, including the read-only replacement and UNC cases. On Windows PowerShell 5.1 (`5.1.26100.9818`), all 14 cases passed at `5c2f277`, which fixed the ordering of the rebuild test's file list. Record: "Kit installation from releases (`install-kits-from-releases`, 2026-12-13)".
- **Registration on Windows**: in the operator's Windows `x86_64` run of 2026-12-11, this kit's recipe registered, while three other kits' recipes were refused. Record: "Read-only Windows recipes in the toolchain kits (`fix-kit-windows-recipe-permissions`, 2026-12-11)".
- **Smoke test**: `tests/smoke-openspec.sh` passed for `v1.1.0` on Windows 11 `x86_64` with WSL (`release-smoke.json`). Record: "Kit release v1.1.0 smoke record (2026-12-21)".

Not run on Windows: a rebuild that reuses the bundle in the same recipe directory. The `build.ps1` tests use a `tools/bundle.py` stub that never reuses. The reuse itself is in `tools/bundle.py`, the same code on every host, and `test_rebuild_reuses_the_bundle_without_downloads` in `tests/test_build_sh.py` covers it on Linux. This closes the follow-up.

## `add-openspec-toolchain`, task group 7 (2026-12-09)

Same session environment as above. hull-core reference: `main` at merge `07eebfb`.

### Operator run on macOS (before group 7)

On an Apple Silicon Mac with the `hull` Podman Machine and a hull-core wrapper from `main`:
- `build.sh` assembled the bundle with SHA-256 `42f0fcf7ade9a4b03a0549b76d2290703d8c8969653e57660296e3fb8ca6feac`, the committed value;
- `hull-core --hull-toolchain add` downloaded Node.js `24.23.0` linux-arm64, installed the toolchain and printed both notes;
- `add` printed the two state mounts from `~/.config/hull/shared/.config/hull-toolchain-state/openspec/`, so the bundle path under `~/.config/openspec-toolchain` was visible in the machine.

In a session, `openspec init` then reported "7 skills in ~/.agents/skills/ for every project on this machine" and the completion tip. In the shared state mode the session home is a tmpfs, so those skills were lost when the session ended. This is the defect group 7 fixes.

### Results

| Check | Task | Result |
| --- | --- | --- |
| `tests/test_recipes.py` asserts `OPENSPEC_NO_COMPLETIONS=1`, `OPENSPEC_NO_UPDATE_CHECK=1`, `OPENSPEC_SKILLS_SCOPE=project` and `OPENSPEC_TELEMETRY=0` | 7.1 | Pass (in the full suite below). Both recipes still name bundle SHA-256 `42f0fcf7…6feac`. |
| hull-core `setup/toolchains.py check` on both recipes, from a directory outside the recipes | 7.1 | Pass: "Toolchain recipe openspec 2.3.0 passes the check." for both. |
| `tests/test_smoke.py`: the smoke test fails when `OPENSPEC_SKILLS_SCOPE` is `global` or `OPENSPEC_NO_COMPLETIONS` is unset | 7.2 | Pass (in the full suite below). |
| ShellCheck 0.11.0 (the hull-core pin) at warning level on `build.sh`, `bundle/openspec`, `tools/update-lock.sh` and `tests/smoke-openspec.sh` | 7.2 | Pass: no findings. The image is `linux/amd64` and ran under emulation on the `arm64` engine. |
| `tests/test_readme.py` | 7.3 | Pass (in the full suite below). |
| A toolchain root built from a fresh `tools/bundle.py assemble` (SHA-256 `42f0fcf7…6feac`) and Node.js `24.23.0` linux-arm64 (SHA-256 `2887a787…297d7b`); `openspec init --tools claude,codex` in a new Git project with an empty `HOME`, with the four recipe variables | 7.4 | Pass: "7 skills in .agents/skills/ (also in .claude/skills/)". 7 `SKILL.md` files are in the project; `HOME` holds only `.local/share/openspec`. |
| The same command without `OPENSPEC_SKILLS_SCOPE` | 7.4 | Reproduces the cause: "7 skills in ~/.agents/skills/ for every project on this machine". `HOME` holds `.agents/skills`, `.agents/.skill-lock.json` and `.claude/skills`; the project has no skills. |
| Completion tip | 7.4 | No tip in either run. The tip is deferred when there is no terminal, so these runs cannot show it. OpenSpec 2.3.0 `dist/core/completion-tip.js` suppresses it when `OPENSPEC_NO_COMPLETIONS === '1'`. An attempt under `script` waited for interactive input and was stopped. |
| Full unit suite: `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1 HULL_REFERENCE_DIR=<hull-core main> python3 -m unittest discover -s tests -v`, Python 3.11.2 | 7.5 | Pass: `Ran 72 tests`, `OK`, no skips. |
| `openspec validate --all --strict` and `git diff --check` | 7.5 | Pass: 1 passed, 0 failed; no whitespace errors. |

### Operator run on macOS (after group 7)

On the same Mac and wrapper, on 2026-12-09:
- `build.sh` rewrote the recipe with the two new variables and reused the installed bundle; the printed `add` registered it again;
- in a new session, `bash tests/smoke-openspec.sh` passed: "✓ spec/greeting", "Totals: 1 passed, 0 failed (1 items)", "OpenSpec smoke test passed (openspec 2.3.0).";
- `openspec init`, run again in the project set up before group 7, wrote the skills into the project, as expected (operator's report).

### Unavailable in this session

- The completion tip on a real terminal without `OPENSPEC_NO_COMPLETIONS`, as a control: not run. With the variable set, the operator's terminal run of `init` was reported as expected, without a separate note on the tip.

## `add-openspec-toolchain` (2026-12-08)

### Environment

- A hull session on Linux `aarch64` (Debian 12 runtime image, glibc 2.36), Python 3.11.2, GNU tar, with network access granted for the purpose.
- The session's file systems:
  - the workspace is `virtiofs`, a disk on the host, with `exec`;
  - `/tmp` and the home are `tmpfs` mounted `noexec`. Tests that run programs therefore used `OPENSPEC_TOOLCHAIN_TEST_TMPDIR` on the workspace.
- Containers ran on the session's remote Podman engine (`arm64`).
- hull-core reference: `main` at merge `07eebfb` (`move-openspec-to-toolchain`, schema 3), used through `HULL_REFERENCE_DIR`.

### Results

| Check | Task | Result |
| --- | --- | --- |
| `git check-attr eol -- bundle/openspec build.ps1` | 1.1 | Pass: `lf` for both. |
| Lockfile generated with `npm install --package-lock-only --ignore-scripts` and a private cache | 1.2 | Pass: lockfile version 3, 66 packages, all `https://registry.npmjs.org/` with sha512 integrity; one nested path, `node_modules/ora/node_modules/chalk`. |
| Assembler unit tests (`tests/test_bundle.py`) | 2.1–2.6 | Pass: 37 tests (lockfile restrictions, downloads against a local HTTPS server with a test CA, mapping, tar writer, launcher, SHA-256 comparison, tree comparison). |
| `tools/update-lock.sh 2.3.0` | 2.7 | Pass: "The bundle tree matches the npm tree. OpenSpec 2.3.0: no difference from npm ci." Bundle SHA-256 `42f0fcf7ade9a4b03a0549b76d2290703d8c8969653e57660296e3fb8ca6feac`. The regenerated lockfile was byte-identical to the committed one. |
| Real bundle with `build.sh`, from empty state, into a directory on `virtiofs` (disk) | 2.8 | Pass: `42f0fcf7ade9a4b03a0549b76d2290703d8c8969653e57660296e3fb8ca6feac`, 17,838,080 bytes. |
| Real bundle with `tools/bundle.py assemble`, from empty state, into a `tmpfs` directory | 2.8 | Pass: same SHA-256. |
| Real bundle on other Python versions and file systems: `python:3.9-slim-bookworm` (3.9.25) and `python:3.13-slim-bookworm` (3.13.18), each into the container's own `/tmp` | 2.8 | Pass: same SHA-256 in both. |
| Recipe content tests (`tests/test_recipes.py`) | 3.1 | Pass. |
| hull-core `setup/toolchains.py check` on both committed recipes, and refusal of a reserved state path | 3.2 | Pass: both recipes pass and report the two state mounts; `.config/hull-core` as state is refused. |
| Reference discovery and maintainer gate, on fake checkouts | 3.2 | Pass: the override comes before the sibling; a missing checkout skips, or fails under `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`; a checkout without `setup/family-paths.json` is unsupported. |
| End to end in the session image: Node.js `24.23.0` linux-arm64 (SHA-256 checked) extracted at `node/` with the bundle into one root, offline, empty `HOME` | 3.3 | Pass: `bin/openspec --version` printed `2.3.0`; `openspec validate --all` on a sample project passed (1 passed, 0 failed); `node/bin/node --version` printed `v24.23.0`; `HOME` stayed empty. |
| The same root as a fake `/toolchains/openspec`, with `bash tests/smoke-openspec.sh` | 3.3, 5.1 | Pass: "OpenSpec smoke test passed (openspec 2.3.0)"; no temporary file left. |
| `build.sh` tests (`tests/test_build_sh.py`) with a local fixture registry | 4.1 | Pass: 15 tests, including `check` on the generated recipe for both architectures. |
| `build.ps1` tests (`tests/build_ps1_tests.ps1`) on PowerShell 7.4.22 | 4.2 | Pass: 11 passed, 0 failed, 1 skipped (the UNC path case runs on Windows only). |
| PSScriptAnalyzer 1.24.0 at warning level on `build.ps1` and `tests/build_ps1_tests.ps1` | 4.2 | Pass: no findings (after renaming two test helpers). |
| `build.ps1` with the real assembler: PowerShell 7.4.22 linux-arm64 (release tarball, SHA-256 `ef95973facf60cf735f6d8caef3383394b9e8200cbd078d6068f7e14ca6b9078`) in `python:3.11-slim-bookworm` | 4.2 | Pass: the bundle has SHA-256 `42f0fcf7…6feac`; the recipe names it; a second run reused it. |
| ShellCheck 0.11.0 (`docker.io/koalaman/shellcheck@sha256:b9389b73c8f26f710a7171cb7d8848a34a9c1e07a7865e727c9ec4ce99f9a83f`, the hull-core pin) at warning level on `build.sh`, `bundle/openspec`, `tools/update-lock.sh` and `tests/smoke-openspec.sh` | 4.3 | Pass: no findings. |
| Smoke test tests (`tests/test_smoke.py`) against a fake `/toolchains` root | 5.1 | Pass: 5 tests (passing session, missing toolchain, `openspec` from elsewhere, settings and state, cleanup after a failure). |
| README checks (`tests/test_readme.py`) | 5.2 | Pass: 6 tests. |
| Full unit suite: `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1 HULL_REFERENCE_DIR=<hull-core main> python3 -m unittest discover -s tests -v`, Python 3.11.2 | 6.1 | Pass: `Ran 72 tests`, `OK`, no skips. |
| The same suite in `python@sha256:37bef657e63aacf134065c4cb4eacdd335a696cb674401d5269d11245a8ac22b` (3.9.25), as uid 1000 | 6.1 | Pass: `Ran 72 tests`, `OK`, no skips. A first run as root failed as expected, because `build.sh` refuses root. |
| The maintainer gate without a checkout (kit copy with no sibling `hull-core`) | 3.2 | Pass: the two `check` tests skip, naming the missing checkout; with `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` they fail with the same reason. |
| `openspec validate --all --strict` and `git diff --check` (on every new file) | 6.2 | Pass: 1 passed, 0 failed; no whitespace errors. |

### PowerShell image

hull-core's `tools/powershell.sh` builds its image from `mcr.microsoft.com/powershell@sha256:663a1728…`, which is `linux/amd64` only. On this `arm64` engine it ran under qemu emulation and PowerShell crashed while the image was built (`System.AccessViolationException`, exit status 134). The checks above therefore ran on:
- an image built the same way, with the same PSScriptAnalyzer 1.24.0 package (SHA-256 `e86c97d44bb1bc8a1de35e753b85ea1d938f6f9f881639a181507e079bca4556`, checked before and inside the build without network), from `mcr.microsoft.com/dotnet/sdk@sha256:bfb56fb4735f561097c08e529d0cd5fd0e18bf3ae1aacce27c0f20682e9623a1` (`dotnet/sdk:8.0`, multi-architecture, PowerShell 7.4.22);
- for the run with the real assembler, the PowerShell 7.4.22 release tarball, because the PowerShell images have no Python.

### Unavailable in this session

- **Windows PowerShell 5.1** and PowerShell 7 on Windows, including the UNC path case and `py -3` from the Python launcher: no Windows host.
- **The `x86_64` toolchain end to end** (task 3.3): the session is `aarch64`. The `x86_64` recipe passed `check`, and its Node.js SHA-256 matches `SHASUMS256.txt` of `v24.23.0`.
- **Registration with a hull wrapper**: `--hull-toolchain add` needs a wrapper built from the first hull-core release after `hull-ref-12`, which is not tagged yet. This is follow-up after closure.
- **macOS** in this session: no macOS host. The operator's run on macOS is recorded under the 2026-12-09 entry below.
