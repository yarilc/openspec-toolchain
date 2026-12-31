# openspec-toolchain Specification

## Purpose

Provides dual-architecture schema 3 toolchain recipes that bring the OpenSpec CLI, with its own Node.js and persistent configuration, into the shared sandbox toolchain library of the hull wrappers.

## Requirements

### Requirement: Dual-architecture schema 3 recipes
The kit SHALL commit two schema 3 recipes: `recipes/openspec.x86_64.json` and `recipes/openspec.aarch64.json`. Both SHALL be named `openspec`, with version `2.4.1`, and SHALL have exactly two sources, in this order:
1. the nodejs.org Node.js `24.24.0` Linux `.tar.xz` archive for the recipe's architecture, pinned by SHA-256, with `strip_components: 1` and target `node`;
2. the local bundle archive, pinned by the committed bundle SHA-256.

#### Scenario: Recipes pin Node.js 24.24.0
- **WHEN** a test inspects the two recipes
- **THEN** they pin `https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz` (SHA-256 `e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17`) and `https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-arm64.tar.xz` (SHA-256 `1d72b6c0f94bed300f455af7a57c373b1b899cf6768c51176b336a200db5de31`) at target `node`
- **AND** both name the same bundle SHA-256

### Requirement: Recipe session settings
Both recipes SHALL set:
- `path` to `["bin"]`, so sessions get `openspec` and not the bundled `node`;
- the literal environment values `OPENSPEC_NO_UPDATE_CHECK=1`, `OPENSPEC_TELEMETRY=0`, `OPENSPEC_SKILLS_SCOPE=project` and `OPENSPEC_NO_COMPLETIONS=1`;
- `state` to `.config/openspec` and `.local/share/openspec`;
- `check` to `["openspec", "--version"]`;
- `default` to `true`;
- no `registries` and no `requires`.

#### Scenario: Session with the toolchain registered
- **WHEN** a new session starts after `add` of the generated recipe
- **THEN** `openspec` resolves to `/toolchains/openspec/bin/openspec`, and `node` still resolves to the runtime image's own Node.js
- **AND** `OPENSPEC_NO_UPDATE_CHECK` is `1`, `OPENSPEC_TELEMETRY` is `0`, `OPENSPEC_SKILLS_SCOPE` is `project` and `OPENSPEC_NO_COMPLETIONS` is `1`, and both state paths are writable and persist across sessions in the shared state mode

#### Scenario: Project setup in a session
- **WHEN** an operator runs `openspec init` in a workspace project without `--scope`
- **THEN** the agent skills are written inside the project, and nothing is written to the global skill folders of the session home, such as `~/.agents/skills`

### Requirement: Recipes pass the hull recipe check
The kit tests SHALL run `--hull-toolchain check` from a hull checkout on both committed recipes and on every recipe the build generates. The checkout comes from `HULL_REFERENCE_DIR`, or else from the kit's sibling `hull` directory. If no checkout is found, or the one found does not support schema 3, the tests SHALL skip with the reason, unless `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` is set, in which case they SHALL fail.

#### Scenario: Reference checkout with schema 3
- **WHEN** the tests run with a hull checkout that supports schema 3
- **THEN** `check` passes on every recipe and reports the two state paths

#### Scenario: Maintainer gate without a usable checkout
- **WHEN** `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` is set and no checkout is found, or the checkout refuses schema 3
- **THEN** the recipe check tests fail, naming the missing or unsupported checkout

### Requirement: Build installs the bundle and recipe outside the kit
`build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) SHALL assemble the bundle and write it, with the architecture-matched recipe, to a private directory outside the kit. The default directory is `${XDG_CONFIG_HOME:-$HOME/.config}/openspec-toolchain` on Unix, with mode `0700`, and `%LOCALAPPDATA%\openspec-toolchain` on Windows. Neither script SHALL call Podman or change a sandbox library.

#### Scenario: Default build on Linux x86_64
- **WHEN** a non-root operator runs `./build.sh` on `x86_64`
- **THEN** the directory holds the bundle as `openspec-2.4.1-bundle-<first 12 hex digits of its SHA-256>.tar` and `openspec-2.4.1.json`
- **AND** the recipe equals `recipes/openspec.x86_64.json` except for the bundle source's `archive`, which is the bundle's absolute path

#### Scenario: Build on Windows
- **WHEN** an operator runs `.\build.ps1` with the kit on a local drive
- **THEN** `%LOCALAPPDATA%\openspec-toolchain` holds the same bundle bytes and a read-only recipe (LF, UTF-8 without BOM) whose `archive` is the bundle's Windows drive path
- **AND** the recipe has the Windows read-only attribute before the build reports success

#### Scenario: Register a generated recipe from PowerShell
- **GIVEN** a Windows Podman Machine with default DrvFS permissions and a Hull wrapper that supports schema 3
- **WHEN** the operator runs `--hull-toolchain check` and the printed `--hull-toolchain add` for the recipe after the build
- **THEN** the recipe passes the wrapper's permission check as generated

#### Scenario: Unsafe target or architecture
- **WHEN** the recipe directory is inside the kit, the script runs as root, an ancestor directory is group- or world-writable, a Windows path is not on a drive letter, or the architecture is not `x86_64` or `aarch64`
- **THEN** the script exits nonzero with a diagnostic before downloading or writing anything

### Requirement: Installed files are replaced atomically and kept
The build SHALL replace the recipe atomically. It SHALL never overwrite or delete an existing bundle, because recipes saved for `restore` name bundles by path and SHA-256. A bundle file already present with the expected SHA-256 SHALL be reused without downloading. A Windows rebuild SHALL accept an existing read-only recipe and restore its read-only attribute if replacement fails and the original remains at the destination.

#### Scenario: Rebuild of the same version
- **WHEN** the operator runs the build again with the bundle already installed
- **THEN** no package is downloaded, the bundle file is unchanged, and the recipe is rewritten atomically

#### Scenario: Rebuild of a Windows recipe
- **WHEN** the operator reruns `.\build.ps1` with a read-only recipe left by an earlier build or marked read-only by hand
- **THEN** the build succeeds and the recipe at the same path is read-only

#### Scenario: Replacement of a read-only Windows recipe fails
- **WHEN** the build cannot replace the read-only recipe and the original remains at the destination
- **THEN** the build exits nonzero, leaves the original recipe read-only, and omits the registration hint

#### Scenario: Windows recipe protection fails
- **WHEN** the build cannot set the read-only attribute on the published recipe
- **THEN** the build exits nonzero with a diagnostic naming the recipe and omits the registration hint

#### Scenario: Existing bundle file is corrupt
- **WHEN** the bundle's expected file name exists with a different SHA-256
- **THEN** the build fails naming the file and tells the operator to delete it, without changing it

### Requirement: Registration commands
Unless `--no-register-hint` or `-NoRegisterHint` is given, each script SHALL print, after a successful build:
- the installed paths;
- a `--hull-toolchain add` command for the recipe, run from the kit directory, or from its `tests` directory when the kit's parent contains the recipe directory;
- the note that the bundle must stay where it is for `restore`.

The commands SHALL be shell-quoted for Bash or PowerShell.

#### Scenario: Printed commands on Linux, WSL2 or macOS
- **WHEN** `./build.sh` succeeds with the kit at `~/kits/openspec-toolchain`
- **THEN** stdout shows `cd <kit> && hull-core --hull-toolchain add <recipe>` and notes that any hull wrapper works in place of `hull-core`

#### Scenario: Build failed
- **WHEN** either script exits nonzero
- **THEN** no registration command is printed

### Requirement: Session smoke test
The kit SHALL provide `tests/smoke-openspec.sh` to run inside a session with the toolchain registered. It SHALL:
- check that `openspec` resolves inside `/toolchains/openspec/bin` and prints `2.4.1`;
- check that `OPENSPEC_NO_UPDATE_CHECK=1`, `OPENSPEC_TELEMETRY=0`, `OPENSPEC_SKILLS_SCOPE=project` and `OPENSPEC_NO_COMPLETIONS=1` are set;
- check that both state paths are writable directories;
- run `openspec validate --all` offline on a temporary sample project;
- remove its temporary files.

#### Scenario: Smoke test in an offline session
- **WHEN** a developer runs `bash tests/smoke-openspec.sh` in an offline session with `openspec` registered
- **THEN** every check passes, it exits `0`, and no temporary file remains

#### Scenario: Toolchain missing
- **WHEN** the session has no `/toolchains/openspec`
- **THEN** the script exits nonzero, naming the toolchain and pointing to `README.md`

### Requirement: Operator documentation
`README.md` SHALL document, for native Linux, standalone WSL2, macOS Apple Silicon Podman Machine and Windows Podman Machine:
- the prerequisites, including Python 3 and a hull wrapper that supports schema 3 recipes;
- the build and registration commands;
- that the bundle must not be moved or deleted while a recipe names it;
- the toolchain state, where it lives on the host, and that `remove` keeps it;
- release upgrades and rollback, and the `--hull-toolchain verify openspec` check.

#### Scenario: Operator follows the README
- **WHEN** an operator follows `README.md` for their platform
- **THEN** they can build, register and verify the toolchain without other documentation, and know which wrapper release they need and where OpenSpec keeps its configuration

### Requirement: Registration hint names every Hull wrapper
The registration hint that `build.sh` and `build.ps1` print SHALL name every Hull wrapper in the order of `README.md`: `hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz` or `hull-slate`. The host unit tests of both scripts SHALL check the printed list.

#### Scenario: Printed wrapper list
- **WHEN** `./build.sh` or `.\build.ps1` succeeds and prints its registration commands
- **THEN** the text before the commands names the seven wrappers in that order, `hull-opal` included

#### Scenario: Wrapper missing from a script
- **WHEN** the list in either script omits or reorders a wrapper
- **THEN** a host unit test of that script fails

### Requirement: Operators install the kit from verified releases
`README.md` SHALL install the kit on every platform from its GitHub Release: download, checksum, `gh attestation verify`, extraction under `~/kits/` or `C:\Kits\`, then the build script and its printed commands. Upgrades and rollback SHALL use releases. Operator sections SHALL check an installation with `--hull-toolchain verify openspec`; the session smoke test and the host unit tests SHALL appear only in the maintainer section, which starts from a clone.

#### Scenario: First installation on Linux, WSL2 or macOS
- **WHEN** an operator follows the Linux and WSL2 or the macOS section for kit version `X.Y.Z`
- **THEN** the steps download `openspec-toolchain-vX.Y.Z.tar.gz` and `SHA256SUMS` from the kit's GitHub Release, verify the archive's checksum and its attestation, extract it under `~/kits/`, and run `./build.sh` and the printed commands from `~/kits/openspec-toolchain-vX.Y.Z/`

#### Scenario: First installation on Windows
- **WHEN** an operator follows the Windows section for kit version `X.Y.Z`
- **THEN** the steps download `openspec-toolchain-vX.Y.Z.zip` and `SHA256SUMS`, compare the archive's SHA-256 in PowerShell, verify its attestation, extract it under `C:\Kits\`, unblock the extracted scripts, and run `.\build.ps1` and the printed commands from `C:\Kits\openspec-toolchain-vX.Y.Z\`

#### Scenario: Upgrade and rollback
- **WHEN** an operator reads the README's upgrade instructions
- **THEN** they install the new release next to the previous one, build it and register its printed recipe, and keep the previous directory until rollback is no longer needed
- **AND** rollback registers the previous version's recipe again

#### Scenario: Operator steps use only archive files
- **WHEN** an operator follows any operator section of the README from an extracted archive
- **THEN** every file and command it uses is in the archive or installed by the wrappers, and the installation is checked with `hull-core --hull-toolchain verify openspec`
- **AND** `git clone`, `git pull`, `tests/` and the host unit tests appear only in the maintainer section

### Requirement: A kit outside a subdirectory stops with relocation guidance
When `build.sh` or `build.ps1` would register from the kit's `tests/` directory and that directory is missing, as in a release archive extracted directly in the home directory, the script SHALL stop before writing any file. Its message SHALL name the missing directory and tell the operator to move the kit into a subdirectory such as `~/kits/` (`build.sh`) or `C:\Kits\` (`build.ps1`).

#### Scenario: Archive extracted in the home directory
- **WHEN** an operator runs `./build.sh` from `~/openspec-toolchain-v1.1.0`, extracted from the release archive, with the default recipe directory
- **THEN** the script exits non-zero, writes no file, and tells the operator to move the kit into a subdirectory such as `~/kits/`

#### Scenario: Archive extracted in the Windows user profile
- **WHEN** an operator runs `.\build.ps1` from `C:\Users\me\openspec-toolchain-v1.1.0` with the default recipe directory under `%LOCALAPPDATA%`
- **THEN** the script exits non-zero, writes no file, and tells the operator to move the kit into a subdirectory such as `C:\Kits\`

#### Scenario: Archive extracted under a kit directory
- **WHEN** the operator extracts the same archive under `~/kits/` or `C:\Kits\` and runs the build script
- **THEN** the script writes its files and prints registration commands that enter the kit directory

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
