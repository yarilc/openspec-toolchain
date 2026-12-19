# Spec Delta

## MODIFIED Requirements

### Requirement: Dual-architecture schema 3 recipes
The kit SHALL commit two schema 3 recipes: `recipes/openspec.x86_64.json` and `recipes/openspec.aarch64.json`. Both SHALL be named `openspec`, with version `2.4.1`, and SHALL have exactly two sources, in this order:
1. the nodejs.org Node.js `24.24.0` Linux `.tar.xz` archive for the recipe's architecture, pinned by SHA-256, with `strip_components: 1` and target `node`;
2. the local bundle archive, pinned by the committed bundle SHA-256.

#### Scenario: Recipes pin Node.js 24.24.0
- **WHEN** a test inspects the two recipes
- **THEN** they pin `https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz` (SHA-256 `e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17`) and `https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-arm64.tar.xz` (SHA-256 `1d72b6c0f94bed300f455af7a57c373b1b899cf6768c51176b336a200db5de31`) at target `node`
- **AND** both name the same bundle SHA-256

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
