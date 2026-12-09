# Design

## Context

See proposal.md for why. The kit targets the toolchain library of hull-core
after `move-openspec-to-toolchain`, archived there as
`2026-12-08-move-openspec-to-toolchain`. These hull-core facts shape the
design:

- **Sources.** A recipe source is a digest-pinned image path, an HTTPS archive
  URL with its SHA-256, or a local archive by absolute path with its SHA-256.
  `add` opens archives with `tarfile` mode `r:*`, so an uncompressed `.tar` is
  accepted.
- **Windows paths.** The Windows entry translates a recipe's local `archive`
  drive path before validation.
- **`restore`.** It reinstalls saved recipes. A recipe whose local archive is
  missing is reported and skipped.
- **`check`.** `python3 -I setup/toolchains.py check <recipe>` from a checkout
  validates a recipe offline, including the state rules and the family table
  `setup/family-paths.json`. It refuses recipes in or below the current
  directory, like `add`.
- **Schema 3.** It exists only after `hull-ref-12` (hull-core `main`, merge
  `07eebfb`, not yet tagged).
- **The kit pattern.** `node-toolchain` is the closest kit. It has no image
  build, copies the recipe for the host architecture to
  `~/.config/<kit>`, prints the `add` command, and its tests find hull-core
  through `HULL_REFERENCE_DIR` or the sibling directory.

### Spikes run before this change

All spikes ran in a hull session on Linux aarch64 with Python 3.11.2, on the
runtime image's Debian 12 (glibc 2.36), on 2026-12-08, with network access
granted for the purpose. The scripts were throwaway files in the session's
scratchpad.

1. **Can a Python assembler replace `npm ci`?**
   - Command: `npm install --package-lock-only --ignore-scripts` for
     `@fission-ai/openspec@2.3.0`, then an assembler that downloaded each
     `resolved` tarball, checked its sha512 and extracted `package/` to the
     lockfile path. Its tree was compared with
     `npm ci --ignore-scripts --omit=dev --no-bin-links` using `diff -r` and
     the file modes.
   - Result:
     - 66 packages, all from `registry.npmjs.org` with sha512 integrity;
     - no entry with `os`, `cpu`, `optional`, `dev`, `peer`, `link` or an
       install script;
     - one nested path, `ora/node_modules/chalk`;
     - both trees had 2514 files with identical content and modes (5 files
       `0755`), apart from npm's `.package-lock.json`.
2. **Is a packed bundle reproducible?**
   - Command: the tree was packed twice with normalized metadata (sorted,
     `mtime` 0, uid and gid 0, modes 0644/0755), then assembled and packed
     again from a fresh download.
   - Result:
     - all three `.tar.gz` files had the same SHA-256;
     - the uncompressed `.tar` is 17,838,080 bytes, compressed 3,370,606 bytes.
3. **Does the bundle run on the bundled Node.js?**
   - Command: Node.js 24.22.3 and 24.23.0 for linux-arm64 were extracted to
     `node/` next to the bundle. Then `bin/openspec --version` and
     `openspec validate --all` ran on the hull-core checkout with an empty
     `HOME`.
   - Result: `2.3.0` and 26 passed with both versions; nothing was written to
     `HOME`.
4. **Can Node.js 26 LTS be used?**
   - Command: `ldd` on the `node-v26.14.0-linux-arm64` binary, and a string
     search of the linux-x64 binary.
   - Result: both need `libatomic.so.1`, which the runtime image lacks, and
     `node` fails to load. Node.js 24.23.0 needs only libraries the image
     has.
5. **Does hull-core accept the recipe shape?**
   - Command: `python3 -I hull-core/setup/toolchains.py check` on a schema 3
     recipe with a Node.js URL source at target `node`, a local bundle
     source, two `env` literals and the two state paths. A variant declared
     `.config/hull-core` as state.
   - Result:
     - the first recipe passed, and `check` printed both state mounts;
     - the variant was refused with the full conflict report.

## Goals / Non-Goals

**Goals:**
- A bundle SHA-256 that is a committed constant, verified by every build.
- One assembler implementation, shared by all platforms.
- No code from npm packages runs on the operator's host at build time.

**Non-Goals:**
- Supporting lockfile features the current dependency tree does not use:
  platform-specific, optional or scripted packages, git or file
  dependencies, and other registries.
- A download cache across builds. The installed bundle itself acts as the
  cache.
- Running OpenSpec on the host.

## Decisions

### D1. Assemble the bundle in Python from the lockfile (option D)

The assembler reads the committed lockfile. For each package it downloads the
tarball, verifies the sha512 and maps its entries under
`lib/openspec/<lockfile path>`.

- **Alternative A: `npm ci` with the host's npm.** Needs Node.js and npm on
  the host, and the output depends on their versions, so no SHA-256 can be
  committed.
- **Alternative B: `npm ci` in a pinned `node` container.** Needs Podman and,
  on macOS and Windows, the machine lease, CA handling and delegation, like
  `docgen-toolchain`. The output is still hashed only after the build.
- **Alternative C: `npm ci` with a pinned Node.js downloaded for the host
  OS.** Needs Node.js pins for macOS and Windows as well, and the SHA-256 is
  still not fixed.
- **Chosen D** because it gives a committed SHA-256 that the build verifies,
  and needs only Python 3. Its cost is a small reimplementation of `npm ci`.
  That reimplementation is bounded by the lockfile restrictions in the
  `openspec-bundle` spec and checked against real npm by the maintainer
  procedure (D8).

### D2. Stream packages into the archive without the file system

The assembler never extracts to disk. It reads each verified tarball in
memory. It rejects absolute paths, `..`, links, device nodes and duplicate
paths. It strips the tarball's top directory, whatever its name; npm uses
`package/`, but some tarballs use another name, and npm strips the first
component of any name. It then collects regular files with:
- their content;
- one bit of mode information: executable if any execute bit is set.

Directories are synthesized from file paths. The launcher `bin/openspec`
comes from `bundle/openspec` in the kit.

Disk extraction would take modes from the host file system. On Windows
(NTFS) there are no execute bits, so the bundle would differ there. Streaming
also avoids `tarfile` extraction filters, which Python 3.11 lacks.

### D3. Write the tar headers in kit code, uncompressed

The archive uses POSIX ustar headers. A path longer than ustar allows gets a
pax `path` record that the kit writes itself. Every entry has:
- uid and gid 0, and empty owner and group names;
- `mtime` 0;
- mode `0755` for directories and executable files, `0644` for other files.

Entries are sorted by their UTF-8 path bytes, each directory before its
contents. The archive ends with the standard two zero blocks and is padded to
a 10240-byte record.

- **Alternative: `tarfile`'s writer.** Its pax header details can change
  between Python versions, so the SHA-256 would depend on the host's Python.
- **Alternative: gzip or xz compression.** gzip output depends on the host's
  zlib (for example zlib-ng on Fedora), and Python's `lzma` depends on the
  host's liblzma. The 17 MB uncompressed size is accepted.

### D4. Recipes are committed templates; the build fills in one path

`recipes/openspec.<arch>.json` are complete schema 3 recipes. The bundle
source's `archive` holds the placeholder `/openspec-toolchain/bundle.tar`. The
build reads the committed recipe and replaces only that value with the
installed bundle's absolute path. It then writes the recipe with sorted
layout, LF line endings and mode `0644`. The bundle SHA-256 in the recipes is
the single committed value, and the assembler compares against it.

The committed recipes are therefore valid inputs for `check`. The tests can
assert that the generated recipe differs from the committed one only in that
path.

### D5. Bundle file names carry the SHA-256 and are never replaced

The bundle is installed as `openspec-<version>-bundle-<sha256[:12]>.tar`:
written to a temporary name, verified, then renamed. The build:
- never overwrites an existing bundle;
- reuses one whose SHA-256 matches;
- fails on one whose SHA-256 does not match.

A recipe saved by hull-core for `restore` names a bundle by path and SHA-256.
A later kit release with a different launcher therefore must not replace
that file. Old bundles stay until the operator deletes them, and the README
says when deletion is safe.

### D6. Session settings

- **`state` holds `.config/openspec` and `.local/share/openspec`.** The first
  holds the global configuration and the telemetry notice. The second holds
  stores, known projects, worksets and user schemas.
  - `.local/state/openspec` is dropped. OpenSpec 2.3.0 reads
    `XDG_STATE_HOME` only for `skills/.skill-lock.json`, a path of the
    `skills` package and not an OpenSpec path.
- **`OPENSPEC_NO_UPDATE_CHECK=1`.** The toolchain is updated through the kit.
- **`OPENSPEC_TELEMETRY=0`.** OpenSpec otherwise sends usage events to
  `edge.openspec.dev` in sessions with network access.
- **`OPENSPEC_SKILLS_SCOPE=project`.** This setting was added after an
  operator smoke test on macOS on 2026-12-09. Without `--scope`, `openspec
  init` picks the global scope and writes skills to `~/.agents/skills`, to
  each agent's global folder (such as `~/.claude/skills`) and to
  `~/.agents/.skill-lock.json`.
  - The session home is ephemeral in the shared state mode, so those skills
    are lost when the session ends.
  - In wrappers that persist an agent's own folder, some of them would land
    in the host's agent configuration instead.
  - `.agents` cannot be toolchain state: it is outside the allowed prefixes,
    and the agent folders are reserved wrapper paths.

  With the variable set, `init` writes the skills into the project, which
  persists in the workspace and is the same in every wrapper. OpenSpec
  resolves the scope in this order:
  1. an explicit `--scope`;
  2. a project that already holds its own skills;
  3. this variable;
  4. the scope saved in the global configuration.

  An operator can still pass `--scope global`.
- **`OPENSPEC_NO_COMPLETIONS=1`.** This stops the tip that suggests
  `openspec completion install`. That command would edit shell startup files
  in the ephemeral home.
- **`default: true`, `path: ["bin"]`.** OpenSpec is on `PATH` in every
  session. The bundled `node` is not, so the image's Node.js stays the one
  agents see.
- **The launcher** is POSIX `sh`. It resolves its own directory with
  `readlink -f` and runs `exec "$root/node/bin/node" "$root/lib/openspec/
  node_modules/@fission-ai/openspec/bin/openspec.js" "$@"`. It sets no
  `LD_LIBRARY_PATH` and changes no environment.

### D7. Windows runs the same Python assembler

`build.ps1` validates its arguments and paths natively, like
`node-toolchain`. It then runs the kit's Python assembler with the host's
Python 3, found as `py -3` or `python`, and writes the recipe in PowerShell.
On the bundle, the Windows build and the Unix build differ only in the
destination path.

- **Alternative: run `build.sh` inside the `hull` Podman machine,** like
  `docgen-toolchain`. No Python is needed on Windows, but the build needs the
  machine lease, path translation and a running machine.
- **Alternative: port the assembler to PowerShell.** That means two
  implementations that must produce the same bytes.
- **Chosen:** Python 3 is the one host prerequisite, the same as on Linux and
  macOS (option D as accepted). The README states it for Windows.

### D8. Maintainer procedure

`tools/update-lock.sh <version>` needs network access and npm, and runs in a
private temporary directory with a private npm cache. It:
1. writes `bundle/package.json` for the version;
2. runs `npm install --package-lock-only --ignore-scripts`;
3. runs `npm ci --ignore-scripts --omit=dev --no-bin-links` on the result;
4. assembles the bundle with the kit's assembler, without the committed
   SHA-256 comparison;
5. compares the trees file by file, by content and by executable bit;
6. prints the bundle SHA-256.

It updates `bundle/` only when the trees match. The maintainer copies the
SHA-256 into both recipes. The lockfile restrictions (D1) apply here first,
so an unsupported dependency stops the update rather than an operator's
build.

### D9. Finding hull-core for the recipe check

The tests look for a checkout in `HULL_REFERENCE_DIR`, then in the kit's
sibling `../hull-core`. They require `setup/toolchains.py` and
`setup/family-paths.json`, the latter existing only in releases with schema
3. They copy each recipe to a private temporary directory with mode `0644`,
outside the current directory, and run `python3 -I <checkout>/setup/
toolchains.py check <recipe>` with the temporary directory as the current
directory.

A missing or pre-schema-3 checkout skips the tests, naming the reason. With
`OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` it fails them instead. The README's
release steps set that variable.

`check` does not fetch sources. The committed placeholder path and the real
installed path both pass.

### D10. Downloads

`urllib` downloads over HTTPS with certificate verification and no redirect
to `http://`, honoring the standard proxy variables. By default it trusts the
system store. `--ca-bundle FILE` (`-CaBundle` on Windows) names a bundle for
networks that re-sign TLS. Tarballs stay in memory: the largest is a few MB,
and the whole tree about 5 MB compressed. Nothing is written until the final
SHA-256 matches.

## Risks / Trade-offs

- **[A future OpenSpec release needs a lockfile feature D1 rejects]** → The
  update procedure fails first, for the maintainer. Supporting the feature is
  then a new change, or the kit falls back to a container `npm ci` for that
  release.
- **[The registry removes a pinned tarball]** → The build fails at that
  package. Operators keep their installed bundle. The maintainer moves to a
  new version.
- **[A wrapper older than schema 3]** → `add` refuses the recipe, naming the
  schema. The README names the required release once hull-core tags it.
- **[The operator deletes or moves the bundle]** → `restore` reports that
  recipe and continues. The README says to rebuild, which recreates the same
  bytes at the same path.
- **[The bundle is not visible in the Podman machine on macOS]** → The
  default recipe directory is under `$HOME`, which the machine shares at the
  same path, the same assumption `node-toolchain` makes. A task verifies the
  printed `add` with a macOS entry as follow-up after closure.
- **[About 120 MB per architecture]** → Accepted in hull-core design D2 for
  independence from the image's Node.js.
- **[Node.js 24 ages]** → Moving to Node.js 26 waits for `libatomic1` in the
  runtime image, a hull-core change to the shared base.

## Migration Plan

There is nothing to migrate: the kit is new. Operators upgrading a wrapper to
the release without OpenSpec in the image build this kit and register the
recipe. Their old host `~/.config/openspec` is no longer shared with
sessions, as the hull-core release notes say. Rollback is
`--hull-toolchain add` of a previously generated recipe, whose bundle is
still in place (D5).

## Open Questions

- The wrapper release to name in the README is the first hull-core tag after
  `hull-ref-12`. The README is updated when it exists; the requirements do
  not change.
