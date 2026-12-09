# Tasks

## 1. Repository scaffolding

- [x] 1.1 Add `.gitattributes` with `eol=lf` for `*.sh`, `*.py`, `*.ps1`, `*.json`, `*.md` and `bundle/openspec`, and `.gitignore` for `__pycache__/`, `*.pyc`, `.agents` and `.claude`, like `node-toolchain`. Verify with `git check-attr eol -- bundle/openspec build.ps1`, which reports `lf`.
- [x] 1.2 Commit `bundle/package.json` and `bundle/package-lock.json` for `@fission-ai/openspec` `2.3.0`, generated with `npm install --package-lock-only --ignore-scripts` and a private npm cache. Verify that the lockfile lists 66 packages, all `https://registry.npmjs.org/` with sha512 integrity.

## 2. Bundle assembler (`openspec-bundle`)

- [x] 2.1 Implement the lockfile reader in `tools/bundle.py`, standard library only, Python 3.9 or later, with the entry restrictions of the "Unsupported lockfile entries stop the build" requirement (design D1). Verify with unit tests in `tests/test_bundle.py`, using synthetic lockfiles, covering:
  - `os`, `cpu` and `libc` entries;
  - optional, development, peer and link entries;
  - `hasInstallScript`;
  - a missing or non-sha512 integrity value;
  - an `http://` or foreign-host URL.
- [x] 2.2 Implement the downloads (design D10):
  - HTTPS only, with no redirect to `http://`, the system trust store or `--ca-bundle`, and in-memory tarballs;
  - a sha512 check before parsing;
  - failure messages naming the package.

  Verify with unit tests that use a local HTTPS test server and a test CA for integrity mismatches, redirects and CA bundles.
- [x] 2.3 Implement the streaming mapping (design D2): strip the top directory, place files under `lib/openspec/<lockfile path>`, and refuse absolute paths, `..`, links, devices and duplicates. Verify with unit tests on synthetic `.tgz` packages, including a nested `node_modules` path and a top directory that is not `package/`.
- [x] 2.4 Implement the deterministic tar writer (design D3): ustar headers with pax `path` records written by the kit, sorted entries, synthesized directories and normalized metadata. Verify with unit tests that:
  - the same input gives the same bytes;
  - input order and host modes do not change the output;
  - a path longer than 100 bytes round-trips through `tarfile`;
  - the Python `tarfile` reader and GNU `tar -tvf` list the expected entries.
- [x] 2.5 Add the launcher `bundle/openspec` (design D6) and include it as `bin/openspec`, mode `0755`. Verify with a unit test that runs it in a temporary root, with a stub `node/bin/node` on an executable mount, and checks the arguments and the script path it passes.
- [x] 2.6 Compare the assembled SHA-256 with the value in the committed recipes before writing to the destination; on a mismatch, report both values and write nothing. Verify with a unit test.
- [x] 2.7 Write `tools/update-lock.sh` (design D8). Verify by running it for `2.3.0` with network access: it reports no difference from `npm ci --ignore-scripts --omit=dev --no-bin-links` and prints the bundle SHA-256. Record the run in `docs/validation.md`.
- [x] 2.8 Assemble the real bundle twice from empty state, once with `build.sh` into a disk-backed directory and once into a `tmpfs` directory. Verify that both SHA-256 values match each other and the value committed in the recipes; record them in `docs/validation.md`.

## 3. Recipes (`openspec-toolchain`)

- [x] 3.1 Write `recipes/openspec.x86_64.json` and `recipes/openspec.aarch64.json` as in the "Dual-architecture schema 3 recipes" and "Recipe session settings" requirements, with the bundle placeholder path (design D4) and the SHA-256 from 2.8. Verify with `tests/test_recipes.py`, which checks the URLs, the Node.js SHA-256 values, the targets, the env, the state, the check, the default and the absence of `registries` and `requires`, and that both recipes name the same bundle SHA-256.
- [x] 3.2 Add the recipe check against hull-core (design D9) to `tests/test_recipes.py`:
  - checkout discovery through `HULL_REFERENCE_DIR` or `../hull-core`;
  - a schema 3 support probe;
  - skip, or failure under `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`.

  Verify with the hull-core `main` checkout: `check` passes for both recipes. Without a checkout the tests skip, and under the variable they fail.
- [x] 3.3 Verify the toolchain end to end in this session's runtime image:
  - extract Node.js 24.23.0 for the host architecture and the built bundle into one root on an executable mount;
  - run `bin/openspec --version` (`2.3.0`) and `openspec validate --all` on a sample project offline, with an empty `HOME`.

  Record the result in `docs/validation.md`, and the other architecture as unavailable in the session.

## 4. Build scripts

- [x] 4.1 Write `build.sh`, following the structure of `node-toolchain`:
  - architecture detection and `--arch`, `--recipe-dir`, `--ca-bundle`, `--no-register-hint`;
  - refusal of root, a recipe directory inside the kit, and group- or world-writable ancestors;
  - a `0700` recipe directory;
  - bundle installation as in design D5;
  - an atomic recipe write;
  - the printed `add` command (from `tests/` when the kit's parent contains the recipe directory) and the note to keep the bundle in place.

  Verify with `tests/test_build_sh.py`, with the assembler's downloads served from a local fixture registry, covering:
  - the default build;
  - reuse of an installed bundle without downloads;
  - a corrupt existing bundle;
  - the hint when the kit is inside `$HOME`;
  - every refusal, writing nothing;
  - no hint on failure;
  - a generated recipe that differs from the committed one only in `archive`.
- [x] 4.2 Write `build.ps1` (design D7):
  - `-Arch`, `-RecipeDir`, `-CaBundle`, `-NoRegisterHint`;
  - drive-letter paths only;
  - Python 3 found as `py -3` or `python`, with a clear error when it is missing;
  - a recipe written in UTF-8 without BOM, with LF line endings, whose `archive` is the Windows drive path;
  - PowerShell-quoted `add` commands.

  Verify with `tests/build_ps1_tests.ps1` run under the pinned PowerShell 7 image (Podman, as in hull-core `tools/powershell.sh`) and with PSScriptAnalyzer at warning level. Record Windows PowerShell 5.1 as unavailable in the session.
- [x] 4.3 Run ShellCheck (warning level, pinned image) on `build.sh`, `bundle/openspec`, `tools/update-lock.sh` and `tests/smoke-openspec.sh`, and fix every finding. Verify that the run is clean and record it in `docs/validation.md`.

## 5. Session smoke test and documentation

- [x] 5.1 Write `tests/smoke-openspec.sh` as in the "Session smoke test" requirement. Verify with `tests/test_smoke.py`, which runs it against a fake `/toolchains` root (through an override variable such as `HULL_TOOLCHAINS_MOUNT`) for the passing and the missing-toolchain cases, and checks that no temporary files remain.
- [x] 5.2 Write `README.md` as in the "Operator documentation" requirement:
  - an architecture status table;
  - prerequisites per platform;
  - build and registration;
  - toolchain state and its host location per platform;
  - keeping and deleting old bundles (design D5);
  - upgrade, rollback and release steps for maintainers, with `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` and `tools/update-lock.sh`;
  - the smoke test.

  Verify with `tests/test_readme.py`, which checks that the documented commands, options and file names match `build.sh`, `build.ps1` and the recipes.
- [x] 5.3 Create `docs/validation.md` listing every check of this change with its result, or as unavailable in the session with the reason. Verify that every check run in groups 2 to 5 appears there.

## 6. Integration

- [x] 6.1 Run the full unit suite with `python3 -m unittest discover -s tests -v` and `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1`, with `HULL_REFERENCE_DIR` set to the hull-core `main` checkout. Verify that it passes with no skips and record it in `docs/validation.md`.
- [x] 6.2 Run `openspec validate --all --strict` and `git diff --check` in the kit, and verify that both are clean.

## 7. Project-scoped skills and no completion tip

- [x] 7.1 Add `OPENSPEC_SKILLS_SCOPE=project` and `OPENSPEC_NO_COMPLETIONS=1` to the `env` of both recipes (design D6). Verify that:
  - `tests/test_recipes.py` asserts all four variables;
  - the bundle SHA-256 in the recipes is unchanged;
  - hull-core `setup/toolchains.py check` passes on both recipes.
- [x] 7.2 Check the two variables in `tests/smoke-openspec.sh` and its tests. Verify that `tests/test_smoke.py` fails the smoke test when either variable is unset or wrong, and that ShellCheck is clean.
- [x] 7.3 Document both variables in `README.md`: why global skills do not survive a session, `--scope global`, and how to add skills to a project set up before this setting. Verify with `tests/test_readme.py`.
- [x] 7.4 Verify the behavior with the built toolchain root and an empty `HOME`, offline:
  - `openspec init --tools claude,codex` in a sample project with both variables writes the skills under the project and nothing under `HOME` except OpenSpec state;
  - the same command without `OPENSPEC_SKILLS_SCOPE` writes to `HOME/.agents/skills`, confirming the cause;
  - no completion tip is printed.

  Record the result, and the operator's macOS run of 2026-12-09, in `docs/validation.md`.
- [x] 7.5 Run the full unit suite again with `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` and `HULL_REFERENCE_DIR` set to the hull-core `main` checkout, then `openspec validate --all --strict` and `git diff --check`. Verify that everything passes with no skips, and record it in `docs/validation.md`.

## Follow-up after closure

- Register the generated recipe with a hull wrapper built from the first hull-core tag after `hull-ref-12`, on native Linux x86_64 and aarch64. Run `bash tests/smoke-openspec.sh` in two consecutive sessions, checking that the state persists.
- macOS Apple Silicon: done by the operator on 2026-12-09 with a wrapper from hull-core `main`. Build, `add`, the session smoke test and project-scoped `init` all passed (`docs/validation.md`). Repeat with a wrapper from the first tagged release after `hull-ref-12`.
- Run `build.ps1` and the printed `add` on Windows PowerShell 5.1 and PowerShell 7 with the Windows entry, then `--hull-toolchain restore` after recreating the machine.
- Name the required hull wrapper release in `README.md` once hull-core tags it.

## Workflow follow-up

- Archive the change after review, then sync `openspec-bundle` and `openspec-toolchain` to the main specs.
- Update the hull-core `toolchains.md` repository table entry for `openspec-toolchain` if its wording needs the kit's final URL or release.
- Track moving to Node.js 26 together with adding `libatomic1` to the shared runtime base, as a hull-core change.
