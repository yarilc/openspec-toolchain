# Proposal

## Why

The adoption of `kit-ref-9` moved this kit's tests to the renamed `hull` monorepo, but the main spec still says that they use a sibling `hull-core` checkout. `hull`'s shared memory lists that drift as an open item. The rest of the kit lags behind `hull` too:

- `README.md` asks for a running Podman Machine on macOS and Windows, although the wrappers start and stop `hull` themselves.
- `README.md` tells only Windows operators what to do after the machine is recreated.
- `README.md` names host CA trust only in `--hull-setup`, though Windows setup also offers it in `--hull-install`.
- `README.md` does not say that on macOS and Windows the toolchain library is inside the machine while the recipe snapshots stay on the host.
- The README's Windows test block mixes `tests\` and `tests/`.
- The `hull-core` name is still used for the monorepo in one build docstring and in the README lead.
- `tools/update-lock.sh` still gives `2.3.0` as its example version.
- `docs/validation.md` still calls the published `v1.1.0` a candidate, keeps stale follow-ups, records nothing of `kit-ref-7` to `kit-ref-9`, and its sections are out of date order.

## What Changes

- **Main spec:**
  - "Recipes pass the hull-core recipe check" becomes "Recipes pass the hull recipe check", and names the sibling `hull` checkout.
  - A new requirement covers the README's machine, recreation and CA notes.
- **`build.sh`:** the `check_trusted_dir` docstring names `hull/setup/common.py`.
- **`tools/update-lock.sh`:** the example in the version error names `2.4.1`, the pinned version.
- **`README.md`:**
  - The lead and the library paragraph name the Hull products and say where the library and the recipe snapshots live.
  - The CA prerequisite names `--hull-install` on Windows.
  - The macOS and Windows sections ask for the `hull` machine instead of a running one, and both give the recreation steps.
  - Both Windows test commands use `tests\build_ps1_tests.ps1`, and a note gives the `pwsh` form for Linux and macOS.
- **`tests/test_readme.py`:** accepts `--hull-install` as a wrapper option, as it already accepts `--hull-setup`.
- **`CHANGELOG.md`:** `## [Unreleased]` records `kit-ref-7` to `kit-ref-9` and these fixes; `## [1.1.0]` is unchanged.
- **`docs/validation.md`:**
  - The `v1.1.0` section records the publication from `hull`'s record.
  - The stale follow-ups are closed.
  - New sections record the `kit-ref-9` adoption and this change.
  - Every section runs newest first.
- **Not changed:** `VERSION` (`1.1.0`), `.github/`, `tests/test_reference_copy.py`, `AGENTS.md`, `CLAUDE.md`, `release-smoke.json`, `recipes/`, `bundle/` and the pins.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-toolchain`:
  - "Recipes pass the hull-core recipe check" is renamed "Recipes pass the hull recipe check" and names `hull`.
  - "README describes the hull machine and its recreation" is added.

## Impact

- Code: the `build.sh` docstring, the error message of `tools/update-lock.sh` and one allowed-option set in `tests/test_readme.py`. The bundle, the recipes and the build output do not change.
- Docs: `README.md`, `CHANGELOG.md`, `docs/validation.md`, and the main spec through the delta.
- `bbrelay-toolchain` makes the same kind of alignment in its own change of this name.
- No dependency, release or pin changes. `tools/update-lock.sh` is not an inventory input, and `hull`'s `tools/update-check.py inventory` must still report no gap.
