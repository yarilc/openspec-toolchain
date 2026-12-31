# openspec-toolchain

A toolchain kit that brings the [OpenSpec](https://github.com/Fission-AI/OpenSpec) CLI (`@fission-ai/openspec` `2.4.1`) into the shared sandbox toolchain library of the seven Hull products. The runtime image no longer ships OpenSpec; this kit replaces it.

The toolchain combines:
- the official `nodejs.org` Node.js `24.24.0` Linux archive for the session architecture, placed at `node/` and kept off `PATH`, so OpenSpec does not depend on the runtime image's Node.js;
- the **OpenSpec bundle**: one uncompressed tar archive with OpenSpec and its 65 npm dependencies under `lib/openspec/`, and the launcher `bin/openspec`.

The bundle is built on your host from the committed npm lockfile `bundle/package-lock.json` by `tools/bundle.py`, with Python 3 only: no npm, Node.js or container engine runs, and no package script runs. Each package tarball is downloaded from `https://registry.npmjs.org/` over HTTPS and checked against its sha512 integrity value. The archive is byte-identical on every host, and the build refuses it unless its SHA-256 matches the value committed in the recipes:

```
54c122cee8cf9346644608961824e10d09f94e576a0ebced8e2ad40127beebcb
```

## Architecture status

| Target Linux architecture | Recipe | Node.js archive | Status |
| --- | --- | --- | --- |
| `x86_64` (`amd64`) | `recipes/openspec.x86_64.json` | `node-v24.24.0-linux-x64.tar.xz` | Pinned; verified end to end |
| `aarch64` (`arm64`) | `recipes/openspec.aarch64.json` | `node-v24.24.0-linux-arm64.tar.xz` | Pinned; verified end to end |

Both recipes name the same bundle. `build.sh` and `build.ps1` detect the host architecture (normalizing `amd64`/`x64` to `x86_64` and `arm64` to `aarch64`) and accept `--arch` / `-Arch`. Other architectures fail before anything is downloaded or written.

## What a session gets

Both recipes are schema 3 recipes with:
- `"default": true` and `"path": ["bin"]`: `openspec` is on `PATH` in every new session as `/toolchains/openspec/bin/openspec`. The bundled `node` is not on `PATH`; `node` stays the runtime image's own;
- `OPENSPEC_NO_UPDATE_CHECK=1`: updates come through this kit, not from the npm registry;
- `OPENSPEC_TELEMETRY=0`: OpenSpec sends no usage events, even in sessions with network access;
- `OPENSPEC_SKILLS_SCOPE=project`: `openspec init` writes the agent skills into the project (for example `.agents/skills` and `.claude/skills`), which persists in the workspace. Without it, OpenSpec chooses the global skill folders under the session home (`~/.agents/skills` and each agent's own folder), which do not survive the session even though OpenSpec reports them as installed "for every project on this machine". `openspec init --scope global` still chooses the global folders for one run. A project set up before this setting has only `openspec/config.yaml`: run `openspec init` again in a new session to add its skills;
- `OPENSPEC_NO_COMPLETIONS=1`: OpenSpec does not suggest `openspec completion install`, which would edit shell startup files in the session home;
- toolchain **state** for `.config/openspec` (global configuration) and `.local/share/openspec` (stores, known projects, worksets and user schemas);
- `"check": ["openspec", "--version"]`.

### Toolchain state

The wrapper mounts each state path at its native place in the session home (`~/.config/openspec` and `~/.local/share/openspec`) from a private host directory, so OpenSpec settings persist across sessions. Sessions no longer share the host's own `~/.config/openspec`.

| Host | Where the state lives |
| --- | --- |
| Native Linux and standalone WSL2 | `~/.config/hull-toolchain-state/openspec/.config/openspec` and `.../openspec/.local/share/openspec` |
| macOS Podman Machine | `~/.config/hull/shared/.config/hull-toolchain-state/openspec/...` |
| Windows Podman Machine | `%USERPROFILE%\.config\hull\shared\.config\hull-toolchain-state\openspec\...` |

`--hull-toolchain remove openspec` keeps the state. Delete it by hand while no session runs, for example `rm -rf ~/.config/hull-toolchain-state/openspec` on native Linux. With isolated state (`HULL_CORE_STATE_DIR`) the isolated home keeps the paths instead; with read-only state existing directories are mounted read-only; with `HULL_CORE_TOOLCHAINS=0` there is no state.

## Operators

Every Hull product (`hull-core`, `hull-amber`, `hull-cobalt`, `hull-jade`, `hull-opal`, `hull-quartz` or `hull-slate`) shares one toolchain library. The extracted toolchains live on the host on Linux and standalone WSL2, and inside the `hull` Podman Machine on macOS and Windows; there, the wrappers keep each registered recipe on the host under `~/.config/hull/shared/toolchains/` or `%USERPROFILE%\.config\hull\shared\toolchains\`, for `--hull-toolchain restore`. `build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows PowerShell 5.1 and 7) build the bundle and install it, with the architecture-matched recipe `openspec-2.4.1.json`, in a private directory outside the kit. They never call Podman and never change the toolchain library: you register the recipe with the command they print.

Prerequisites on every platform:
- **a Hull wrapper at `v1.1.0` or later**, which supports schema 3 recipes. Older wrappers refuse the recipe and name the schema;
- **Python 3.9 or later** on the host, including Windows, where hull itself does not need Python;
- HTTPS access to `registry.npmjs.org` during the build and to `nodejs.org` during `--hull-toolchain add`. On a network that re-signs TLS, pass the CA bundle with `--ca-bundle FILE` / `-CaBundle FILE` for the build, and enable host CA trust in `--hull-setup`, or `--hull-install` on Windows, for `add`;
- about 120 MB of library space per toolchain, mostly Node.js. The bundle file itself is about 17 MB.

**Keep this kit and the recipe directory outside every sandbox workspace, and do not run `add` from your home directory.** `--hull-toolchain add` refuses files inside the directory it runs from. Run the commands as the build prints them.

**Keep the installed bundle where the build wrote it.** The recipe names the bundle by its absolute path and SHA-256, and `--hull-toolchain add` and `--hull-toolchain restore` read it from there. See [Old bundles](#old-bundles).

### Releases

Install the kit from its [GitHub Releases](https://github.com/yarilc/openspec-toolchain/releases), not from a clone: `main` can hold changes that no release has smoke-tested yet. Each release publishes the kit in two formats, `openspec-toolchain-vX.Y.Z.tar.gz` and `openspec-toolchain-vX.Y.Z.zip`, with `SHA256SUMS` and a build provenance attestation for each archive. The archive holds everything the operator steps below use; tests, planning files and CI configuration stay in the repository.

The steps below install version `1.1.0`, the version of this README. Before you run the archive's files, verify both:
- **Checksum:** detects a damaged or incomplete download.
- **Attestation:** `gh attestation verify` checks, with the [GitHub CLI](https://cli.github.com/), that the archive was built by this repository's release workflow. If you cannot install the GitHub CLI, the checksum alone still detects a damaged download, but it does not prove where the archive came from.

Each archive extracts into its own versioned directory, such as `openspec-toolchain-v1.1.0/`. Extract it under a kit directory such as `~/kits/` or `C:\Kits\`, never directly in your home directory: `build.sh` and `build.ps1` stop there and ask you to move the kit into a subdirectory.

### Linux and WSL2

Use this on a native Linux host (`x86_64` or `aarch64`) or in a standalone WSL2 distribution that runs its own rootless Podman and Linux wrapper. On standalone WSL2, keep the kit and the recipe directory on the WSL2 file system (`~/...`), not under `/mnt/c`.

#### Install from a release

Download the release into `~/kits`, verify it and extract it:

```bash
mkdir -p ~/kits && cd ~/kits
curl -fLO https://github.com/yarilc/openspec-toolchain/releases/download/v1.1.0/openspec-toolchain-v1.1.0.tar.gz
curl -fLO https://github.com/yarilc/openspec-toolchain/releases/download/v1.1.0/SHA256SUMS
grep ' openspec-toolchain-v1.1.0.tar.gz$' SHA256SUMS | sha256sum -c -
gh attestation verify openspec-toolchain-v1.1.0.tar.gz --repo yarilc/openspec-toolchain \
  --signer-workflow yarilc/openspec-toolchain/.github/workflows/release.yml
tar -xzf openspec-toolchain-v1.1.0.tar.gz
```

Then build from the extracted directory:

```bash
cd ~/kits/openspec-toolchain-v1.1.0
./build.sh
```

Options of `build.sh`:
- `--arch x86_64|aarch64`: override the architecture detection;
- `--recipe-dir DIR`: install into another private directory outside the kit (default: `${XDG_CONFIG_HOME:-$HOME/.config}/openspec-toolchain`, created with mode `0700`). Every ancestor must belong to you or `root` and must not be writable by group or others;
- `--ca-bundle FILE`: verify the downloads with this CA bundle instead of the system trust store;
- `--no-register-hint`: omit the installed paths and the registration command.

The script refuses to run as root. With the kit in `~/kits/openspec-toolchain-v1.1.0`, it installs `openspec-2.4.1-bundle-54c122cee8cf.tar` and `openspec-2.4.1.json` in `~/.config/openspec-toolchain` and prints:

```bash
cd /home/me/kits/openspec-toolchain-v1.1.0 && hull-core --hull-toolchain add /home/me/.config/openspec-toolchain/openspec-2.4.1.json
```

Any wrapper works in place of `hull-core`.

### macOS (Apple Silicon Podman Machine)

#### Install from a release

From a native macOS terminal, with the `hull` Podman Machine that a wrapper's `--hull-setup` creates (it may be stopped: the wrappers start and stop it), download the release into `~/kits`, verify it and extract it (macOS uses `shasum -a 256` for the checksum):

```bash
mkdir -p ~/kits && cd ~/kits
curl -fLO https://github.com/yarilc/openspec-toolchain/releases/download/v1.1.0/openspec-toolchain-v1.1.0.tar.gz
curl -fLO https://github.com/yarilc/openspec-toolchain/releases/download/v1.1.0/SHA256SUMS
grep ' openspec-toolchain-v1.1.0.tar.gz$' SHA256SUMS | shasum -a 256 -c -
gh attestation verify openspec-toolchain-v1.1.0.tar.gz --repo yarilc/openspec-toolchain \
  --signer-workflow yarilc/openspec-toolchain/.github/workflows/release.yml
tar -xzf openspec-toolchain-v1.1.0.tar.gz
```

Then build from the extracted directory:

```bash
cd ~/kits/openspec-toolchain-v1.1.0
./build.sh
```

`build.sh` selects `recipes/openspec.aarch64.json` and installs into `~/.config/openspec-toolchain`. Keep the kit and the recipe directory under your home directory, which the Podman Machine shares at the same path, so `add` can read the bundle. Run the printed command from the macOS terminal.

If you recreate the Podman Machine, accept the restore that `--hull-setup` offers, or run `hull-core --hull-toolchain restore`: it reads the bundle again from the same path. The toolchain state under `~/.config/hull/shared/` survives.

### Windows (Podman Machine)

Prerequisites: `podman.exe` with WSL, and the `hull` Podman Machine that a wrapper's `--hull-install` or `--hull-setup` creates (it may be stopped); Windows PowerShell 5.1 or PowerShell 7 allowing local scripts (for example `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`); Python 3.9 or later from python.org, found as `py -3` or `python`; the kit and the recipe directory on a local drive letter (`C:\...`; UNC paths are refused).

#### Install from a release

From PowerShell, download the release into `C:\Kits`, compare the archive with its `SHA256SUMS` line, verify its attestation and extract it:

```powershell
New-Item -ItemType Directory -Force -Path C:\Kits | Out-Null
Set-Location -LiteralPath C:\Kits
Invoke-WebRequest -UseBasicParsing -OutFile openspec-toolchain-v1.1.0.zip -Uri https://github.com/yarilc/openspec-toolchain/releases/download/v1.1.0/openspec-toolchain-v1.1.0.zip
Invoke-WebRequest -UseBasicParsing -OutFile SHA256SUMS -Uri https://github.com/yarilc/openspec-toolchain/releases/download/v1.1.0/SHA256SUMS
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath openspec-toolchain-v1.1.0.zip).Hash.ToLowerInvariant()
if (-not (Get-Content -LiteralPath SHA256SUMS | Where-Object { $_ -eq "$hash  openspec-toolchain-v1.1.0.zip" })) { throw 'openspec-toolchain-v1.1.0.zip does not match SHA256SUMS' }
gh attestation verify openspec-toolchain-v1.1.0.zip --repo yarilc/openspec-toolchain --signer-workflow yarilc/openspec-toolchain/.github/workflows/release.yml
Expand-Archive -LiteralPath openspec-toolchain-v1.1.0.zip -DestinationPath C:\Kits
```

If you downloaded the archive with a browser instead, Windows marks the extracted scripts as downloaded from the internet and `RemoteSigned` refuses to run them. After verifying the archive, unblock them once:

```powershell
Get-ChildItem -LiteralPath C:\Kits\openspec-toolchain-v1.1.0 -Recurse | Unblock-File
```

Then build from the extracted directory:

```powershell
Set-Location -LiteralPath C:\Kits\openspec-toolchain-v1.1.0
.\build.ps1
```

Parameters of `build.ps1`: `-Arch`, `-RecipeDir` (default `%LOCALAPPDATA%\openspec-toolchain`), `-CaBundle` and `-NoRegisterHint`, with the same meaning as for `build.sh`. The recipe is written in UTF-8 without BOM, with LF line endings, and names the bundle by its Windows drive path, which the Windows entry translates. The build sets the Windows read-only attribute on the published JSON before it reports success, so Hull accepts the recipe as generated under default DrvFS permissions. Run the printed `--hull-toolchain add` command directly, without a manual attribute or permission change, after a first build or a rebuild. A rebuild replaces an existing read-only recipe atomically and leaves the new recipe read-only; if replacement fails, the original recipe and its attribute are restored and no command is printed. `-NoRegisterHint` also publishes a read-only recipe. The script prints PowerShell commands:

```powershell
Set-Location -LiteralPath 'C:\Kits\openspec-toolchain-v1.1.0'
hull-core --hull-toolchain add 'C:\Users\me\AppData\Local\openspec-toolchain\openspec-2.4.1.json'
```

If you recreate the Podman Machine, accept the restore that `--hull-setup` offers, or run `hull-core --hull-toolchain restore`: it reads the bundle again from the same path. The toolchain state on the Windows host survives.

### Managing the toolchain

```bash
hull-core --hull-toolchain list
hull-core --hull-toolchain verify openspec
hull-core --hull-toolchain remove openspec     # keeps the toolchain state
```

Inside a new session, `openspec --version` prints `2.4.1` offline. To check that the state persists, change a setting with `openspec config set <key> <value>` in one session and look for it with `openspec config list` in the next.

## Old bundles

The bundle file name carries the first 12 hex digits of its SHA-256: `openspec-<version>-bundle-<sha256[:12]>.tar`. The build:
- reuses an installed bundle with the expected SHA-256 without downloading anything;
- never overwrites or deletes a bundle;
- fails if the expected file exists with another SHA-256, naming it. Delete that file and build again.

After an upgrade, older bundles stay in the recipe directory. A recipe that the wrapper saved for `restore` still names them. Delete an old bundle only when no registered toolchain or saved recipe names it: after you registered the new recipe on every machine that uses this directory, and after `--hull-toolchain list` shows the new version. If you delete or move a bundle that a saved recipe names, `restore` reports that recipe and continues; rebuild the same kit version to recreate the identical file at the same path.

## Upgrading and rolling back

- **Upgrade:** install the new release next to the current one, as in your platform's section, for example into `~/kits/openspec-toolchain-vX.Y.Z/` or `C:\Kits\openspec-toolchain-vX.Y.Z\`. Run its `./build.sh` or `.\build.ps1`, then the printed `--hull-toolchain add` command, and start a new session. Keep the previous directory until you no longer need to roll back, then delete it with its archive.
- **Roll back:** run `--hull-toolchain add` with a previously generated recipe whose bundle is still in place, or run `./build.sh` or `.\build.ps1` again in the previous version's directory and then its printed command.

## Maintainers: working from a clone

Kit maintainers work from a clone of `main`, which can hold unreleased changes:

```bash
git clone https://github.com/yarilc/openspec-toolchain.git ~/kits/openspec-toolchain
cd ~/kits/openspec-toolchain
```

Update the clone with `git pull`. Build and register from the clone as an operator does from a release. If the kit's parent directory contains the recipe directory (for example a clone directly in `~`), the printed command runs from the kit's `tests` directory instead.

### Session smoke test

In a new session started after `add`, in an offline session if you can:

```bash
bash tests/smoke-openspec.sh
```

It checks that `openspec` is `/toolchains/openspec/bin/openspec` and prints `2.4.1`, that `OPENSPEC_NO_UPDATE_CHECK=1`, `OPENSPEC_TELEMETRY=0`, `OPENSPEC_SKILLS_SCOPE=project` and `OPENSPEC_NO_COMPLETIONS=1` are set, that both state paths are writable directories, and that `openspec validate --all` passes on a temporary sample project. It removes its temporary files.

### Host unit tests

```bash
python3 -m unittest discover -s tests -v
```

The tests find a hull checkout through `HULL_REFERENCE_DIR`, or else the kit's sibling `../hull`, and run its offline recipe check (`setup/toolchains.py check`) on the committed recipes and on the recipes the build generates. Without a checkout that supports schema 3 those tests skip, naming the reason. The tests write below `OPENSPEC_TOOLCHAIN_TEST_TMPDIR` when it is set: use a private `0700` directory on a file system that allows executables if `/tmp` is mounted `noexec`.

PowerShell tests (a Python stub stands in for the assembler):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\build_ps1_tests.ps1
pwsh -NoProfile -File tests\build_ps1_tests.ps1
```

On Linux or macOS with PowerShell 7, run `pwsh -NoProfile -File tests/build_ps1_tests.ps1`.

### Updating OpenSpec

`tools/update-lock.sh` needs network access, npm and Python 3. It regenerates the lockfile for a version in a private temporary directory with a private npm cache, installs the same lockfile with `npm ci --ignore-scripts --omit=dev --no-bin-links`, assembles the bundle with `tools/bundle.py`, compares both trees file by file (content and executable bit), and prints the new bundle SHA-256. It changes `bundle/` only when the trees match.

1. Run `tools/update-lock.sh <version>` (add `--ca-bundle FILE` on a network that re-signs TLS).
2. Put the version and the printed SHA-256 into `recipes/openspec.x86_64.json` and `recipes/openspec.aarch64.json`, and update the expected values in `tests/` and this README.
3. Build with `./build.sh`, which must reproduce the SHA-256, and run the session smoke test.

The assembler supports plain registry packages only. A lockfile entry that is platform-specific (`os`, `cpu`, `libc`), optional, a development or peer-only dependency, a link, has an install script, lacks a sha512 integrity value or resolves outside `https://registry.npmjs.org/` stops the update.

### Release steps

Before tagging a release, run the full unit suite with the maintainer gate, which turns a missing or pre-schema-3 hull checkout into a failure:

```bash
OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1 HULL_REFERENCE_DIR=/path/to/hull \
    python3 -m unittest discover -s tests -v
```

Then run ShellCheck on `build.sh`, `bundle/openspec`, `tools/update-lock.sh` and `tests/smoke-openspec.sh`, PSScriptAnalyzer and the PowerShell tests on `build.ps1`, and record the results in `docs/validation.md`.

A release bumps `VERSION` and updates this README's release names and download paths to the new version in the same commit: the release packaging refuses a README that names another version.

Before a version is tagged, an operator runs the offline smoke tests
(`tests/smoke-openspec.sh`) in Hull sessions on x86_64 and on aarch64 and records both runs in
`release-smoke.json`, committing only that file on the tested commit. The
release workflow publishes nothing unless that record confirms the tagged
version on both architectures with no other change since the tested commit.
The shared release files come from hull; see its `docs/propagation.md`,
section "Toolchain kits".
