# Proposal

## Why

hull-core removed OpenSpec from the runtime image (change
`move-openspec-to-toolchain`, merged on 2026-12-08). Operators who use OpenSpec
now need it from the toolchain library. This kit provides that toolchain: a
pinned OpenSpec CLI with its own Node.js, independent of the image's Node.js
version, with persistent configuration through toolchain state (schema 3).

## What Changes

- A committed npm lockfile pins `@fission-ai/openspec` `2.3.0` and its whole
  dependency tree (66 packages from `registry.npmjs.org`, each with its sha512
  integrity).
- A Python assembler builds the OpenSpec bundle from that lockfile without npm,
  Node.js or Podman. It downloads each package over HTTPS, verifies its
  integrity and writes one uncompressed, deterministic `.tar` holding
  `lib/openspec/` and the launcher `bin/openspec`. Lifecycle scripts never run.
  The bundle is byte-identical on every host, and its SHA-256 is committed.
- Two schema 3 recipes, `recipes/openspec.x86_64.json` and
  `recipes/openspec.aarch64.json`:
  - each combines the pinned nodejs.org Node.js `24.23.0` archive for its
    architecture, placed at `node/` and kept off `PATH`, with the bundle;
  - `path` is `["bin"]`;
  - `OPENSPEC_NO_UPDATE_CHECK=1`, `OPENSPEC_TELEMETRY=0`,
    `OPENSPEC_SKILLS_SCOPE=project` and `OPENSPEC_NO_COMPLETIONS=1` are set;
  - toolchain state covers `.config/openspec` and `.local/share/openspec`;
  - `default` is `true`.
- `build.sh` (Linux, standalone WSL2, macOS) and `build.ps1` (Windows) build
  and verify the bundle. They install it with the architecture-matched recipe
  outside the kit and print the `--hull-toolchain add` command. They never
  change the sandbox library.
- Kit tests run `--hull-toolchain check` from a hull-core checkout on every
  generated recipe. A maintainer gate turns a missing or too old checkout from
  a skip into a failure.
- A maintainer procedure, which needs network access, regenerates the lockfile
  for a new OpenSpec version and compares the assembled tree with `npm ci`.
- A session smoke test and a README for operators on Linux, WSL2, macOS and
  Windows.

## Capabilities

### New Capabilities
- `openspec-bundle`: the pinned lockfile, the reproducible bundle assembled
  from it, and the maintainer procedure that updates it.
- `openspec-toolchain`: the schema 3 recipes, their installation by
  `build.sh`/`build.ps1`, the registration commands, the recipe check against
  hull-core, the session smoke test and the operator documentation.

### Modified Capabilities

None. The repository has no specs yet.

## Impact

- New repository content:
  - the bundle definition: `bundle/`;
  - the assembler and maintainer tools: `tools/`;
  - the recipes: `recipes/`;
  - `build.sh`, `build.ps1`, `tests/` and `README.md`;
  - `.gitattributes` and `.gitignore`.
- Host prerequisites:
  - Python 3 on every platform, including Windows, where hull itself does not
    need Python;
  - HTTPS access to `registry.npmjs.org` during the build and to `nodejs.org`
    during `--hull-toolchain add`.
- Requires a hull wrapper that supports schema 3 recipes, which means a
  reference release after `hull-ref-12`. Older wrappers refuse the recipe,
  naming the schema.
- The installed bundle must stay where the build wrote it. `restore` reads it
  again from the recipe's path.
- Each architecture's toolchain is about 120 MB, mostly Node.js.
- Out of scope:
  - publishing bundle releases;
  - moving to Node.js 26: its binaries need `libatomic.so.1`, which the runtime
    image lacks;
  - aligning `node-toolchain` to Node.js `24.23.0`.
