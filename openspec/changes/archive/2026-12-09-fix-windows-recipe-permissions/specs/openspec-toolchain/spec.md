# Spec Delta

## MODIFIED Requirements

### Requirement: Build installs the bundle and recipe outside the kit
`build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) SHALL assemble the bundle and write it, with the architecture-matched recipe, to a private directory outside the kit. The default directory is `${XDG_CONFIG_HOME:-$HOME/.config}/openspec-toolchain` on Unix, with mode `0700`, and `%LOCALAPPDATA%\openspec-toolchain` on Windows. Neither script SHALL call Podman or change a sandbox library.

#### Scenario: Default build on Linux x86_64
- **WHEN** a non-root operator runs `./build.sh` on `x86_64`
- **THEN** the directory holds the bundle as `openspec-2.3.0-bundle-<first 12 hex digits of its SHA-256>.tar` and `openspec-2.3.0.json`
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
