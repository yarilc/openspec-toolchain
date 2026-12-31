# Tasks

Work on the branch `align-cli-kits-docs-and-specs`. The same unit changes `bbrelay-toolchain` through its own change of this name. Leave these alone: `VERSION` (`1.1.0`), `.github/`, `tests/test_reference_copy.py`, `AGENTS.md`, `CLAUDE.md`, `release-smoke.json`, `recipes/` and `bundle/`.

Run tests with the environment of design D6. Line numbers name passages on `main` at `65f8a28`; find each passage by its text.

## 1. Baseline

- [x] 1.1 On `main`, with the environment of design D6, run the unit suite and the PowerShell tests, and record each result. Verify that `python3 -I ../hull/tools/update-check.py inventory` exits 0 with empty "Inventory gaps" and "Copies that differ".

## 2. Docstring and example version

- [x] 2.1 Make the two edits of design D2. Verify:
  - `bash -n build.sh tools/update-lock.sh` exits 0;
  - `grep -n "hull-core/" build.sh` and `grep -n "2\.3\.0" tools/update-lock.sh` print nothing;
  - `tools/update-lock.sh 1.2` exits nonzero with the new example, before it needs npm or network;
  - `tests/test_build_sh.py` passes.

## 3. README

- [x] 3.1 Widen the option set in `tests/test_readme.py` as design D4 says, and add `` `--hull-install` `` to the CA prerequisite (design D3). Verify that `tests/test_readme.py` passes. Then confirm that the wider set is needed: with only the test edit reverted, `test_build_sh_options_are_documented` fails naming `--hull-install`. Restore the edit afterwards.
- [x] 3.2 Make the other `README.md` edits of design D3. Verify:
  - `python3 -I -B -m unittest discover -s tests -p test_readme.py -v` passes;
  - `tr '\n' ' ' < README.md | grep -c 'running Podman Machine'` prints `0` (the phrase can wrap across lines);
  - the macOS and Windows sections both name `--hull-toolchain restore`;
  - the Windows test block uses `tests\build_ps1_tests.ps1` on both lines, and the README still names `tests/build_ps1_tests.ps1` for `pwsh` on Linux or macOS;
  - a Markdown check of `README.md` (relative links, anchors, GFM table rows) reports no problem.

## 4. Records

- [x] 4.1 Add the bullets of design D5 under `## [Unreleased]` in `CHANGELOG.md`, keeping the existing `### Fixed` bullets. Verify that `python3 -I -B .github/scripts/package_kit.py --check-version` prints `openspec-toolchain 1.1.0`, that `--extract-notes 1.1.0` prints the unchanged `1.1.0` notes, and that `git diff main -- CHANGELOG.md` touches only `## [Unreleased]`.
- [x] 4.2 Restructure `docs/validation.md` as design D5 says: sections 2 to 8 now, and section 1 in task 5.4. Take the publication facts from `hull`'s `docs/validation/archive/hull-core.md`, section "Kit release v1.1.0 (2026-12-21)". Take the adoption facts from `git show --stat` of `2e44ca3`, `aa85232` and `9803711`. Verify:
  - the `## ` headings run newest first, in the order of design D5;
  - the sorted lines of the old file, apart from the renamed heading and the closed follow-up lines, all appear in the new file;
  - a Markdown check passes.

## 5. Integration

- [x] 5.1 Run the unit suite and the PowerShell tests again with the environment of design D6. Verify the baseline results, and that the temporary directory is empty afterwards.
- [x] 5.2 Run `bash ../hull/tools/shellcheck.sh .` and `bash ../hull/tools/powershell.sh .` where their pinned images are present. Verify 0 findings, or record the check as unavailable with the reason and run `bash -n build.sh bundle/openspec tools/update-lock.sh tests/smoke-openspec.sh` instead.
- [x] 5.3 Run these checks, and verify that each exits 0:
  - `python3 -I -B .github/scripts/package_kit.py --check-tag "v$(cat VERSION)"`, then the packaging dry run with `sha256sum -c SHA256SUMS`;
  - `python3 -I ../hull/tools/legacy-names.py .`, which prints nothing;
  - `python3 -I ../hull/tools/parity.py check block` (from `hull`), which reports this kit aligned;
  - `python3 -I ../hull/tools/update-check.py inventory`, with empty "Inventory gaps" and "Copies that differ";
  - `git diff --check main`;
  - `openspec validate align-cli-kits-docs-and-specs --strict` and `openspec validate --all --strict`, with 0 errors and 0 warnings;
  - `git diff --exit-code main -- VERSION .github/ tests/test_reference_copy.py AGENTS.md CLAUDE.md release-smoke.json recipes/ bundle/`.
- [x] 5.4 Write section 1 of design D5 in `docs/validation.md`: every check of groups 1 to 5 with its result, the failing run of task 3.1, and each unavailable check with its reason. Write no workstation path, personal detail or model name.
- [x] 5.5 Before each commit, run `python3 -I -B .github/scripts/privacy.py staged`. After the last commit, run `python3 -I .github/scripts/privacy.py check --ref HEAD`. Verify that both exit 0, and record the results.

## Workflow follow-up

- The verifier checks the branch. The archiver syncs the delta into `openspec/specs/`, archives the change and merges with `--no-ff` locally. Nothing is pushed until the user asks; hosted CI then runs the `x86_64` cases.
- Checks that need a Windows host with Windows PowerShell 5.1, or a recreated Podman Machine on macOS or Windows, run after closure.
- Once this change is merged, `hull`'s shared memory can close its open item on kit specs naming `hull-core`, through a `hull` commit outside this unit.
