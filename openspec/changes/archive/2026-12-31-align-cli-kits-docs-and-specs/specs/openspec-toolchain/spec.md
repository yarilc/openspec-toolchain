## RENAMED Requirements

- FROM: `### Requirement: Recipes pass the hull-core recipe check`
- TO: `### Requirement: Recipes pass the hull recipe check`

## MODIFIED Requirements

### Requirement: Recipes pass the hull recipe check
The kit tests SHALL run `--hull-toolchain check` from a hull checkout on both committed recipes and on every recipe the build generates. The checkout comes from `HULL_REFERENCE_DIR`, or else from the kit's sibling `hull` directory. If no checkout is found, or the one found does not support schema 3, the tests SHALL skip with the reason, unless `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` is set, in which case they SHALL fail.

#### Scenario: Reference checkout with schema 3
- **WHEN** the tests run with a hull checkout that supports schema 3
- **THEN** `check` passes on every recipe and reports the two state paths

#### Scenario: Maintainer gate without a usable checkout
- **WHEN** `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` is set and no checkout is found, or the checkout refuses schema 3
- **THEN** the recipe check tests fail, naming the missing or unsupported checkout

## ADDED Requirements

### Requirement: README describes the hull machine and its recreation
The macOS and Windows sections of `README.md` SHALL ask for the `hull` Podman Machine that a wrapper's setup creates, not for a running machine, because the wrappers start and stop it. They SHALL state that after the machine is recreated `--hull-toolchain restore` reads the bundle again from where the build wrote it, and that the toolchain state stays on the host. The CA note SHALL name host CA trust in `--hull-setup`, or in `--hull-install` on Windows, for `add`.

#### Scenario: Stopped machine
- **WHEN** an operator reads the macOS or Windows prerequisites while `hull` is stopped
- **THEN** they ask for the `hull` machine that `--hull-setup` (or `--hull-install` on Windows) creates, and for no running machine

#### Scenario: Podman Machine recreated on macOS
- **WHEN** an operator reads the macOS section after recreating the Podman Machine
- **THEN** it says that `--hull-toolchain restore` reads the bundle again from the same path, and that the toolchain state under `~/.config/hull/shared/` survives

#### Scenario: Podman Machine recreated on Windows
- **WHEN** an operator reads the Windows section after recreating the Podman Machine
- **THEN** it says that `--hull-toolchain restore` reads the bundle again from the same path, and that the toolchain state on the Windows host survives

#### Scenario: Network that re-signs TLS
- **WHEN** an operator behind a TLS-intercepting proxy reads the prerequisites
- **THEN** they pass `--ca-bundle FILE` or `-CaBundle FILE` to the build, and enable host CA trust in `--hull-setup`, or in `--hull-install` on Windows, for `add`
