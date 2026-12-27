# Design

## Context

See `proposal.md` for the motivation. The base is `main` at `5351c7e` with `VERSION` `1.1.0`.

Current state:

- `README.md` line 7 counts 66 npm dependencies, while `bundle/package-lock.json` holds 65 besides OpenSpec; line 19 still says that `x86_64` was verified end to end only on `aarch64`, although `release-smoke.json` records an `x86_64` pass for `1.1.0`. Line 264 mentions mirror smoke tests, which this kit does not have. In `docs/validation.md`, the "Pre-fix reproduction" paragraph of `fix-windows-recipe-permissions` sits at line 198, inside the Kit pin refresh record.
- The README already installs the kit from verified releases, upgrades and rolls back through releases, and checks an installation with `--hull-toolchain verify`. Both build scripts already refuse a kit without `tests/` when they would register from it (`build.sh` line 194, `build.ps1` line 219), and host tests cover that refusal.

hull-core sources that this design follows:

- `openspec/specs/toolchain-releases/spec.md`: "Operators install kits from verified releases" (line 186) and "A kit outside a subdirectory stops with relocation guidance" (line 227).
- `openspec/specs/toolchain-kit-windows-recipes/spec.md`: "Windows recipes are published read-only" (line 9).
- `docs/toolchains.md` line 24 and "Local images on macOS and Windows" (line 107): saved recipes, `restore`, and local images that must be rebuilt.
- `docs/windows.md` lines 33, 35, 151 and 166, and `docs/macos.md` lines 39 and 41: host locations of mirror profiles and recipe snapshots, and host CA trust in setup.

Check environment:

- Session: Linux `aarch64` (Debian 12 runtime image), Python 3.11.2, OpenSpec 2.4.1, a rootless Podman service without network for the test containers.
- Host unit tests: every file that `.github/scripts/package_kit.py --unit-tests` lists, each with `python3 -B -m unittest discover -v -s <dir> -p <file>`, with `TMPDIR`, `HULL_TEST_TMPDIR` and `OPENSPEC_TOOLCHAIN_TEST_TMPDIR` on one private `0700` directory on the workspace disk and `HULL_REFERENCE_DIR` set to the absolute path of `<workspace>/hull-core`; `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`. The directory holds no leftover entry afterwards.
- PowerShell tests: `pwsh -NoProfile -NonInteractive -File tests/build_ps1_tests.ps1` in `localhost/powershell:1.1.0` (PowerShell 7.6.11), offline, as a non-root user, with the kit mounted read-only and `HOME`, `TMPDIR`, `OPENSPEC_TOOLCHAIN_TEST_TMPDIR` and `HULL_TEST_TMPDIR` on a private tmpfs.
- PSScriptAnalyzer 1.25.0: `HULL_POWERSHELL_IMAGE=localhost/powershell:1.1.0 bash <workspace>/hull-core/tools/powershell.sh <kit>`.
- Markdown check: every relative link and anchor resolves, and every GFM table row has as many cells as its header (GFM splits cells at every unescaped `|`, also inside code spans).
- Unavailable here: the ShellCheck image, markdownlint, live image builds and Hull session smoke tests, Windows PowerShell 5.1, the Windows read-only attribute and a Podman Machine recreation.

## Goals / Non-Goals

**Goals:**

- Every operator-facing wrapper list and Windows Podman Machine command of this kit matches hull-core, with a host test that fails when it drifts.
- The spec states the release, relocation and README behavior that hull-core expects of every kit, without `hull-ref-1+`.

**Non-Goals:**

- No new release: `VERSION` stays `1.1.0` and released `CHANGELOG.md` sections stay as they are.
- No change to the image, recipes, pinned inputs, packaging, release workflow or `.github/` reference copies.
- No new Windows-only test infrastructure.

## Decisions

### D1. One wrapper list per script, checked in the printed hint

`build.sh` keeps `WRAPPERS` (line 26) and `build.ps1` keeps `$Wrappers` (line 46), now `hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate`. Both scripts print one registration hint with the wrapper list. Each test suite holds its own copy of the list and asserts it in the printed text, so a script that drifts fails its own suite.

Alternatives: a shared wrapper file would add a new packaged input to the release archive and to the archive file count that `package_kit.py` checks; reading the list from `README.md` in the tests would let the README and both scripts drift together.

### D2. Failing tests first

Every group adds its assertions before the edit and runs them on the unedited code, then makes the edit and runs them again. S2 shows that every new assertion fails on `main`; S3 shows that it passes with the edits, while the known session failures stay the same set.

### D3. Spec deltas follow hull-core and the README

The ADDED requirements ("Registration hint names every Hull wrapper", "Operators install the kit from verified releases", "A kit outside a subdirectory stops with relocation guidance") restate hull-core's `toolchain-releases` requirements "Operators install kits from verified releases" (line 186) and "A kit outside a subdirectory stops with relocation guidance" (line 227) for this kit, plus the kit-specific README behavior. The MODIFIED requirements copy the main block with every scenario and change only:
- "Operator documentation" replaces "upgrades, rollback and the session smoke test" with release upgrades and rollback and the `--hull-toolchain verify openspec` check.

Operator requirements check an installation with `--hull-toolchain verify`; smoke tests that need a clone stay in the maintainer section. Every requirement text stays at or under 500 characters, which `openspec validate --strict` checks.

### D4. Count and status come from the lockfile and the smoke record

`bundle/package-lock.json` lists 66 packages besides the root; one is `node_modules/@fission-ai/openspec`, so the bundle holds 65 dependencies. `tests/test_bundle.py` keeps asserting 66 packages, which is unaffected. `release-smoke.json` records `x86_64` and `aarch64` passes on 2026-12-21. The README test derives both facts from those files, so a later lockfile or smoke update fails the test instead of leaving a stale number.

### D5. Move the reproduction paragraph under its own heading

Commit `77a1cfa` placed the "Pre-fix reproduction (operator, Windows 11, profile anonymized)" paragraph at the end of "Deferred to after closure" in the `fix-windows-recipe-permissions` record; a later edit left it after the Kit pin refresh follow-up (line 198). It moves back into the `fix-windows-recipe-permissions` record as `### Pre-fix reproduction`, before "Follow-up results (recorded 2026-12-22)", with its text unchanged. The ignored `.github/scripts/__pycache__/` directory of the working checkout is removed during the work; it is not tracked, so the diff does not show it.

### D6. Validation record

A new section of `docs/validation.md` follows the layout of the earlier records: environment, changes, a verification table, unavailable checks and follow-up. It names the reference checkout as `<workspace>/hull-core`, gives no workstation path and names no AI model, and records each unavailable check with its reason.

## Spikes

The spike cloned the kit at `5351c7e` three times into a private scratch directory: base, red (test edits only) and spike (all edits). Each tree ran the checks of "Check environment"; a separate run checked each report against its log.

S1-S3. Host tests on the three trees:

| Check | Base `main` | Red (tests only) | Spike (all edits) |
| --- | --- | --- | --- |
| `tests/test_build_sh.py` | 16 run: OK | 16 run: 1 failure (the hint assertion) | 16 run: OK |
| `tests/test_readme.py` | 8 run: OK | 9 run: 1 failure (the new test) | 9 run: OK |
| `test_bundle.py`, `test_recipes.py`, `test_reference_copy.py`, `test_release.py`, `test_release_payload.py`, `test_smoke.py` | 37, 9, 2, 1, 1 and 5: OK | 37, 9, 2, 1, 1 and 5: OK | 37, 9, 2, 1, 1 and 5: OK |
| `tests/build_ps1_tests.ps1` | 12 passed, 0 failed, 2 skipped (Windows only) | 11 passed, 1 failed (the hint assertion), 2 skipped | 12 passed, 0 failed, 2 skipped |

Known session failures on `main`: None: every base check passes in this session.

S4. On the spike: `bash -n build.sh` passes; `package_kit.py --check-version`, `--check-tag v1.1.0`, `--extract-notes 1.1.0` and `--tag v1.1.0 --output-dir <scratch>` pass, and `sha256sum -c` accepts both archives (12 files); `git diff --check main` passes; the changed files have no CRLF and no BOM; PSScriptAnalyzer reports 0 findings; the Markdown check (relative links, anchors, GFM cell counts) reports no error in `README.md`, `CHANGELOG.md`, `AGENTS.md` and `docs/validation.md`; `legacy-names.py` reports nothing; `update-check.py inventory --repo openspec-toolchain` reports no gap and no copy that differs on `main`; on the spike workspace it stops because the shared Node pin also reads `node-toolchain`, which that workspace lacks, and this change touches none of the kit's pinned inputs.

S5. `bundle/package-lock.json` has 66 non-root packages, one of them OpenSpec; `release-smoke.json` has `x86_64` and `aarch64` passes for `1.1.0`. Moving the paragraph changes only `docs/validation.md`, and its Markdown check passes.

S6. The spec deltas of this change pass `openspec validate align-image-and-openspec-kits-scripts-docs-and-specs --strict` and `openspec validate --all --strict`; archiving a copy of `openspec/` with `openspec archive align-image-and-openspec-kits-scripts-docs-and-specs --yes` and validating it again reports 0 errors and 0 warnings.

## Risks / Trade-offs

- [The session is `aarch64`, and known failures can hide a regression in the same cases] → Compare failing test names with the S1 list; any new name is a regression. Hosted CI on `x86_64` stays the reference.
- [Windows-only behavior (read-only attribute, PowerShell 5.1, Podman Machine recreation) cannot run here] → The validation record lists it as unavailable; the README text follows hull-core's documented behavior.

## Migration Plan

Nothing to migrate. The next patch release carries the corrected text; operators who registered `1.1.0` need no action. Rollback is a revert of the merge commit.

## Appendix: spike text

The spike edits of the documentation, as `git diff -U1 main`. The tests in `tasks.md` check this text; the implementation may reword it only together with those tests.

````diff
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -9,2 +9,11 @@ and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0

+### Fixed
+
+- The registration hint of `build.sh` and `build.ps1` names every Hull
+  wrapper, `hull-opal` included, in the order of `README.md`.
+- `README.md` counts the 65 npm dependencies that the bundle holds besides
+  OpenSpec, and states that the `x86_64` toolchain is verified end to end, as
+  `release-smoke.json` records for `1.1.0`.
+- `README.md` no longer mentions mirror smoke tests: the kit has none.
+
 ## [1.1.0] - 2026-12-21
--- a/README.md
+++ b/README.md
@@ -6,3 +6,3 @@ The toolchain combines:
 - the official `nodejs.org` Node.js `24.24.0` Linux archive for the session architecture, placed at `node/` and kept off `PATH`, so OpenSpec does not depend on the runtime image's Node.js;
-- the **OpenSpec bundle**: one uncompressed tar archive with OpenSpec and its 66 npm dependencies under `lib/openspec/`, and the launcher `bin/openspec`.
+- the **OpenSpec bundle**: one uncompressed tar archive with OpenSpec and its 65 npm dependencies under `lib/openspec/`, and the launcher `bin/openspec`.

@@ -18,3 +18,3 @@ The bundle is built on your host from the committed npm lockfile `bundle/package
 | --- | --- | --- | --- |
-| `x86_64` (`amd64`) | `recipes/openspec.x86_64.json` | `node-v24.24.0-linux-x64.tar.xz` | Pinned; verified with `check` (end to end on `aarch64` only so far) |
+| `x86_64` (`amd64`) | `recipes/openspec.x86_64.json` | `node-v24.24.0-linux-x64.tar.xz` | Pinned; verified end to end |
 | `aarch64` (`arm64`) | `recipes/openspec.aarch64.json` | `node-v24.24.0-linux-arm64.tar.xz` | Pinned; verified end to end |
@@ -263,4 +263,3 @@ release workflow publishes nothing unless that record confirms the tagged
 version on both architectures with no other change since the tested commit.
-Mirror smoke tests are manual checks outside this gate. The shared release
-files come from hull-core; see its `docs/propagation.md`, section "Toolchain
-kits".
+The shared release files come from hull-core; see its `docs/propagation.md`,
+section "Toolchain kits".
--- a/docs/validation.md
+++ b/docs/validation.md
@@ -120,2 +120,6 @@ Per the operator's decision, Windows host verification is not part of this chang

+### Pre-fix reproduction
+
+Pre-fix reproduction (operator, Windows 11, profile anonymized): before the JSON was marked read-only, `hull-opal --hull-toolchain add` failed with `Toolchain recipe must be owned by caller or root and not group/other writable: /mnt/c/Users/operator/AppData/Local/openspec-toolchain/openspec-2.3.0.json`. After setting `(Get-Item -LiteralPath $recipe).IsReadOnly = $true` by hand, `check` reported "Toolchain recipe openspec 2.3.0 passes the check" and `add` installed the toolchain. This is the manual workaround that the updated `build.ps1` replaces, not verification of the automated build.
+
 ### Follow-up results (recorded 2026-12-22)
@@ -197,4 +201,2 @@ log.

-Pre-fix reproduction (operator, Windows 11, profile anonymized): before the JSON was marked read-only, `hull-opal --hull-toolchain add` failed with `Toolchain recipe must be owned by caller or root and not group/other writable: /mnt/c/Users/operator/AppData/Local/openspec-toolchain/openspec-2.3.0.json`. After setting `(Get-Item -LiteralPath $recipe).IsReadOnly = $true` by hand, `check` reported "Toolchain recipe openspec 2.3.0 passes the check" and `add` installed the toolchain. This is the manual workaround that the updated `build.ps1` replaces, not verification of the automated build.
-
 ## Release v1.1.0 candidate (2026-12-21)
````
