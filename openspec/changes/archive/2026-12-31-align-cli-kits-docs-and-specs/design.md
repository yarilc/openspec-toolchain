# Design

## Context

See `proposal.md` for the motivation. This change and the change of the same name in `bbrelay-toolchain` together carry out one unit. Every finding was checked against `main` at `65f8a28`. The line numbers below are those of that commit; the implementer finds each passage by its text.

| Finding | Evidence |
| --- | --- |
| Spec names `hull-core` | `openspec/specs/openspec-toolchain/spec.md:37-46` ("Recipes pass the hull-core recipe check": "from a hull-core checkout", "the kit's sibling `hull-core` directory", "a hull-core checkout that supports schema 3"). The tests look for `HULL_REFERENCE_DIR`, else the sibling `hull` (`tests/kit_support.py:295`, `tests/test_recipes.py:122`), as `README.md:227` says. `hull`'s `openspec/workspace-history/memory/open-items.md` lists these lines as an open item |
| Docstring | `build.sh:105` names `hull-core/setup/common.py:trusted()`, which is now `hull`'s `setup/common.py:221` |
| Example version | `tools/update-lock.sh:32`: "give the OpenSpec version, for example 2.3.0". Both recipes pin `2.4.1`. `hull`'s `tools/update-inputs.json` does not read this file |
| README lead | `README.md:3`: "the hull wrappers (`hull-core` and its sibling wrappers)" |
| Library location | `README.md:49` says that every wrapper shares one host toolchain library. On macOS and Windows the extracted toolchains live inside the `hull` machine, and normalized recipe snapshots stay on the host under `~/.config/hull/shared/toolchains/` and `%USERPROFILE%\.config\hull\shared\toolchains\` (`hull` `docs/templates/toolchains.md.tmpl:6`). The bundle stays where the build wrote it (`README.md:59`) |
| CA note | `README.md:54` names host CA trust in `--hull-setup` only. Windows setup offers it in `--hull-install` too (`mirrors.md.tmpl:173`, `windows.md.tmpl:91`). `tests/test_readme.py:32` refuses any backticked `--option` that is not a build option, except `--hull-toolchain` and `--hull-setup`, so `` `--hull-install` `` needs that set widened |
| Running machine | `README.md:114` ("with a running Podman Machine and a configured macOS wrapper") and `:137` ("a running Podman Machine with the WSL provider"). The wrappers start `hull` for a session and stop it after the last one (`hull` `docs/templates/macos.md.tmpl:92`, `windows.md.tmpl:4`, `18`) |
| Recreation | Windows has the note (`README.md:174`); macOS has none. After recreation, setup offers to restore the saved toolchains, or `--hull-toolchain restore` runs any time (`macos.md.tmpl:27`, `windows.md.tmpl:21`). The macOS state lives on the host (`README.md:42`) |
| Windows test block | `README.md:232-233`: `powershell … tests\build_ps1_tests.ps1`, then `pwsh … tests/build_ps1_tests.ps1`. The script also runs on PowerShell 7 on Linux (`tests/build_ps1_tests.ps1:1-2`), and CI runs it there. `tests/test_readme.py:54` requires the path `tests/build_ps1_tests.ps1` somewhere in the README |
| Release status | `docs/validation.md:252-286`, "Release v1.1.0 candidate (2026-12-21)", ends awaiting push, smoke runs and tag. `hull`'s `docs/validation/archive/hull-core.md`, "Kit release v1.1.0 (2026-12-21)", records the publication on `kit-ref-6` (`cff7736`): candidate `8371d6d073b7`, tagged commit `474e23c6779b`, CI run `50903580693`, release run `50904448167`, 12 files. The operator smoke tests passed on `x86_64` and `aarch64` under Hull `v1.2.0` |
| Stale follow-ups | "align-image-and-openspec-kits-scripts-docs-and-specs (2026-12-27)" (lines 48-51) still asks to merge and archive; that was `cc4b9ae` and `03d41f4`. "Kit pin refresh (2026-12-21)" (lines 243-250) still awaits push and the candidate. Its `tar@7.5.24` watch is still open in `hull`'s shared memory |
| Section order | The sections run 12-27, 12-08, 12-09, 12-09, 12-21, 12-21. The history of the file (`git log -- docs/validation.md`) gives the order of the same-day sections: "add-openspec-toolchain, task group 7" before "fix-windows-recipe-permissions" on 12-09, and the pin refresh before the candidate on 12-21. No document links to these headings |
| `kit-ref` adoptions | `9803711` (merged in `0e73d1b`, 2026-12-22) adopted `kit-ref-7`, `aa85232` (2026-12-26) `kit-ref-8`, and `2e44ca3` (merged in `65f8a28`, 2026-12-30) `kit-ref-9`, which also moved the tests to the `hull` checkout. Neither `CHANGELOG.md` nor `docs/validation.md` records them |
| Inventory | `python3 -I ../hull/tools/update-check.py inventory` exits 0 with empty "Inventory gaps" and "Copies that differ" |

## Goals / Non-Goals

**Goals:**

- Make the spec match the `hull` checkout that the tests use.
- Make the README match `hull`'s macOS and Windows guides.
- Put the records in date order, close their stale follow-ups and record the `kit-ref` adoptions.

**Non-Goals:**

- Changing the OpenSpec or Node.js pins, the bundle, the recipes, `VERSION` or the build output.
- Editing `.github/`, `tests/test_reference_copy.py`, `AGENTS.md`, `CLAUDE.md`, `release-smoke.json`, `recipes/` or `bundle/`.
- Renaming `hull-core` where it names the reference product, its command or its variables (`HULL_CORE_STATE_DIR`, `HULL_CORE_TOOLCHAINS`).
- Rewriting the history in older records beyond closing their status lines.

## Decisions

### D1. Rename the recipe check requirement

The delta renames "Recipes pass the hull-core recipe check" to "Recipes pass the hull recipe check" under `## RENAMED Requirements`. It then gives the whole block under the new name in `## MODIFIED Requirements`, with both scenario headers kept. A trial archive of the delta in a disposable clone placed the renamed block where the old one was. It kept every other requirement, and `openspec validate --all --strict` passed on the result; the clone was removed. The Purpose already says "hull wrappers" and needs no edit.

### D2. Docstring and example version

- **`build.sh:105`:** "Mirror hull/setup/common.py:trusted() before creating or writing files."
- **`tools/update-lock.sh:32`:** "give the OpenSpec version, for example 2.4.1".

Alternative, rejected: a neutral example such as `X.Y.Z`. The script's regular expression wants digits, and a real version shows the expected form. The example can go stale again at the next pin; the pin steps of the README (step 2) name the files that change with the version, and this one is a message, not a pin.

### D3. README

- **Lead (line 3):** "…into the shared sandbox toolchain library of the seven Hull products."
- **Library (line 49):** "Every Hull product (`hull-core`, …, `hull-slate`) shares one toolchain library." It then says:
  - the extracted toolchains live on the host on Linux and standalone WSL2, and inside the `hull` Podman Machine on macOS and Windows;
  - there, the wrappers keep each registered recipe on the host under `~/.config/hull/shared/toolchains/` or `%USERPROFILE%\.config\hull\shared\toolchains\`, for `--hull-toolchain restore`.

  The rest of the paragraph stays.
- **CA (line 54):** "…and enable host CA trust in `--hull-setup`, or `--hull-install` on Windows, for `add`".
- **macOS:**
  - The lead (line 114) reads "From a native macOS terminal, with the `hull` Podman Machine that a wrapper's `--hull-setup` creates (it may be stopped: the wrappers start and stop it), …".
  - After line 133, a new paragraph says that after the machine is recreated the operator accepts the restore that `--hull-setup` offers, or runs `hull-core --hull-toolchain restore`. That reads the bundle again from the same path, and the toolchain state under `~/.config/hull/shared/` survives.
- **Windows:**
  - The prerequisites (line 137) read "`podman.exe` with WSL, and the `hull` Podman Machine that a wrapper's `--hull-install` or `--hull-setup` creates (it may be stopped)".
  - The recreation note (line 174) gains the setup restore offer, with the same wording as macOS.
- **PowerShell tests (lines 232-233):** the block holds the Windows commands for Windows PowerShell 5.1 and PowerShell 7, both with `tests\build_ps1_tests.ps1`. A sentence after it gives `pwsh -NoProfile -File tests/build_ps1_tests.ps1` for PowerShell 7 on Linux or macOS, which keeps the path that `tests/test_readme.py` checks.

### D4. README test accepts --hull-install

In `tests/test_readme.py:32`, the set of wrapper options left out of the build option check becomes `{'--hull-toolchain', '--hull-setup', '--hull-install'}`. The check still refuses any other unknown option.

### D5. Records and changelog

`CHANGELOG.md` keeps `## [1.1.0]` and the earlier sections as they are. Under `## [Unreleased]`, the existing `### Fixed` bullets stay, and two kinds of bullets are added:

- `### Changed`: the shared release files moved from `kit-ref-6` to `kit-ref-9` (through `kit-ref-7` and `kit-ref-8`), and the recipe check tests now use a `hull` checkout (`HULL_REFERENCE_DIR`, else the sibling `hull`).
- `### Fixed`: the bullets of this change.

`docs/validation.md` runs newest first:

1. `## align-cli-kits-docs-and-specs (<date>)`: this change's checks.
2. `## kit-ref-9 adoption and hull rename (2026-12-30)`. It names `2e44ca3` and its merge `65f8a28`, with the files of `git show --stat 2e44ca3`, and notes the earlier `kit-ref-7` (`9803711`, merged in `0e73d1b`) and `kit-ref-8` (`aa85232`) adoptions. It notes that `hull`'s shared memory records the kits pushed at `kit-ref-9`, and that this repository holds no check results of these adoptions.
3. `## align-image-and-openspec-kits-scripts-docs-and-specs (2026-12-27)`: its follow-up says that the branch was merged (`cc4b9ae`), archived (`03d41f4`) and pushed with `kit-ref-9`.
4. `## Release v1.1.0 (2026-12-21)`: the former candidate section. Its history stays, a `### Publication` list gives the facts of the `hull` record, and its follow-up says that the smoke runs, the push and the tag are done.
5. `## Kit pin refresh (2026-12-21)`: its follow-up says that the refresh shipped in `v1.1.0`, and that the `tar@7.5.24` watch stays open in `hull`'s shared memory.
6. The `fix-windows-recipe-permissions` section (2026-12-09), with its 2026-12-22 follow-up results.
7. The `add-openspec-toolchain`, task group 7 section (2026-12-09).
8. The `add-openspec-toolchain` section (2026-12-08).

Sections 6 to 8 move whole: no line of them changes.

### D6. Test environment

Run the checks with these settings:

- set `TMPDIR`, `HULL_TEST_TMPDIR` and `OPENSPEC_TOOLCHAIN_TEST_TMPDIR` to a new private `0700` directory under the workspace `.scratch/<topic>/`;
- set `HULL_REFERENCE_DIR` to the absolute path of the sibling `hull` checkout, and `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`.

Then run `python3 -I -B -m unittest discover -s tests -v`. Run `tests/build_ps1_tests.ps1` and PSScriptAnalyzer through `bash ../hull/tools/powershell.sh .`, or with PowerShell 7 from `localhost/powershell:1.1.0`, as the earlier records did.

## Risks / Trade-offs

- [The reordered record loses a line] → Sections move whole. The task compares the multiset of lines before and after, apart from the added and the closed lines.
- [Widening the README option check hides a real unknown option] → Only `--hull-install` is added; any other option still fails.
- [The rename loses a scenario at archive time] → The trial archive of D1 kept every scenario. The verifier repeats `openspec validate --all --strict` after the archive.
