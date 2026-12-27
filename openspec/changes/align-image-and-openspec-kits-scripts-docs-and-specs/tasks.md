# Tasks

## 1. Baseline

- [x] 1.1 Create branch `align-image-and-openspec-kits-scripts-docs-and-specs` from `main` at `5351c7e`, run the checks of design "Check environment" on it, and verify that the results match the "Base `main`" column of design S1-S3 and the known session failures by name.

## 2. Registration hint names every Hull wrapper

- [x] 2.1 Add the Python assertions: `tests/test_build_sh.py`: a `WRAPPERS` constant before `HOST_ARCH`; the existing `any sandbox wrapper` assertion of `test_default_build_installs_bundle_and_recipe` names the list. Run the file and verify that the new assertions fail on the old list.
- [x] 2.2 Add the PowerShell assertions: `tests/build_ps1_tests.ps1`: `$expectedWrappers` and the hint in 'Default x86_64 build installs the bundle and writes the recipe with its path'. Run `tests/build_ps1_tests.ps1` and verify that they fail with "registration hint does not name all seven Hull wrappers".
- [x] 2.3 Set `WRAPPERS` in `build.sh` (line 26) and `$Wrappers` in `build.ps1` (line 46) to `hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`; verify that 2.1 and 2.2 pass, that `bash -n build.sh` passes and that PSScriptAnalyzer 1.25.0 reports 0 findings on `build.ps1` and `tests/build_ps1_tests.ps1`.

## 3. README matches hull-core

- [x] 3.1 Add the README test: `ReadmeTests.test_bundle_count_and_architecture_status_match_the_lockfile_and_smoke_record` in `tests/test_readme.py`: the count in `README.md` equals the `bundle/package-lock.json` packages other than the root and `node_modules/@fission-ai/openspec`; every architecture in `release-smoke.json` has a row ending with `| Pinned; verified end to end |`; "Mirror smoke tests" is gone. Run it and verify that it fails on the current `README.md`.
- [x] 3.2 Edit `README.md` as in the design appendix: line 7 counts "65 npm dependencies"; the `x86_64` row of the architecture table (line 19) ends with "Pinned; verified end to end"; the "Mirror smoke tests are manual checks outside this gate." sentence (line 264) is removed, and the rest of its paragraph stays. Verify that 3.1 passes and that the Markdown check reports no broken link, anchor or table row in `README.md`.

## 4. Repository hygiene

- [x] 4.1 Move the "Pre-fix reproduction (operator, Windows 11, profile anonymized)" paragraph from line 198 of `docs/validation.md` to a new `### Pre-fix reproduction` heading in the `fix-windows-recipe-permissions` record, before "Follow-up results (recorded 2026-12-22)", with its text unchanged; verify with `git diff main -- docs/validation.md` that only the heading is new and the paragraph moved, and that the Markdown check passes.
- [x] 4.2 Remove the ignored `.github/scripts/__pycache__/` directory of the working checkout; verify that it is gone and that `git status --short --ignored .github/` lists nothing under it.

## 5. Changelog

- [x] 5.1 Add `### Fixed` under `## [Unreleased]` in `CHANGELOG.md` with the entries of the design appendix; verify that `package_kit.py --check-version` prints `openspec-toolchain 1.1.0`, that `--extract-notes 1.1.0` prints the unchanged `1.1.0` notes, and that `test_release.py` passes.

## 6. Integration checks and validation record

- [x] 6.1 Run every check of design "Check environment" on the branch; verify the "Spike (all edits)" column of design S1-S3: the known session failures are the same names as in 1.1, and no other test fails.
- [x] 6.2 Run `package_kit.py --check-version`, `--check-tag v1.1.0`, `--extract-notes 1.1.0` and `--tag v1.1.0 --output-dir <scratch>`, then `sha256sum -c SHA256SUMS` in the output directory; verify both archives pass and hold 12 files.
- [x] 6.3 Verify the scope: `git diff --exit-code main -- VERSION recipes/ bundle/package-lock.json tools/bundle.py .github/ release.json release-smoke.json tests/smoke-openspec.sh` exits 0, and `git diff --stat main` lists only the files of `proposal.md` "Impact" and this change directory.
- [x] 6.4 Run `git diff --check main`, a CRLF and BOM check on `git diff --name-only main`, the Markdown check on `README.md`, `CHANGELOG.md`, `AGENTS.md` and `docs/validation.md`, `python3 -I <workspace>/hull-core/tools/legacy-names.py <kit>`, and `python3 -I tools/update-check.py inventory --repo openspec-toolchain` from hull-core; verify that each reports no finding.
- [x] 6.5 Run `openspec validate align-image-and-openspec-kits-scripts-docs-and-specs --strict`, `openspec validate --all --strict`, and on a copy of `openspec/` `openspec archive align-image-and-openspec-kits-scripts-docs-and-specs --yes` followed by `openspec validate --all --strict`; verify 0 errors and 0 warnings each time.
- [x] 6.6 Add a validation record for this change to `docs/validation.md` (design D6) with the environment, the changes, every check of this group and of groups 1-5 with its result, the unavailable checks of design "Check environment" with their reasons, and the follow-up. Verify that it names no workstation path and no AI model, and that the Markdown check passes.
- [x] 6.7 Before each commit run `python3 -I .github/scripts/privacy.py staged`, and before handing over run `python3 -I .github/scripts/privacy.py check --ref align-image-and-openspec-kits-scripts-docs-and-specs`; verify that both pass.

## Requirement coverage

- "Registration hint names every Hull wrapper": tasks 2.1-2.3.
- "Operators install the kit from verified releases": existing README sections; 3.2 and the MODIFIED requirements keep smoke tests that need a clone out of the operator steps; 6.1.
- "A kit outside a subdirectory stops with relocation guidance": existing behavior and host tests; 6.1.
- "Operator documentation" (modified): tasks 3.2 and 6.5.

## Workflow follow-up

- Merge the branch locally into `main`; push only when the user asks, then confirm hosted CI `verify` on `x86_64`.
- Archive the change after review, and verify `openspec validate --all --strict` on the archived result.
