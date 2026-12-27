## ADDED Requirements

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

## MODIFIED Requirements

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
