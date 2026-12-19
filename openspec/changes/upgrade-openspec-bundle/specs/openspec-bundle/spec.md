# Spec Delta

## MODIFIED Requirements

### Requirement: Pinned dependency tree
The kit SHALL commit an npm lockfile (version 3) pinning `@fission-ai/openspec` `2.4.1` and every runtime dependency. Each package SHALL have an `https://registry.npmjs.org/` tarball URL and a sha512 integrity value. The lockfile SHALL hold no development dependencies.

#### Scenario: Lockfile inspected by a test
- **WHEN** a test reads the committed lockfile
- **THEN** it names `@fission-ai/openspec` `2.4.1`, and every package entry has a registry tarball URL and a sha512 integrity value

### Requirement: Bundle content
The bundle SHALL be a tar archive holding:
- each lockfile package under `lib/openspec/<lockfile path>`, with the files of its tarball's top directory, the same set of files that `npm ci --ignore-scripts --omit=dev --no-bin-links` installs;
- the executable launcher `bin/openspec`.

The launcher SHALL run `lib/openspec/node_modules/@fission-ai/openspec/bin/openspec.js` with the toolchain's own `node/bin/node`, passing every argument. No package script SHALL run.

#### Scenario: Launcher runs the bundled CLI
- **WHEN** the bundle and a Node.js `24.24.0` Linux archive are extracted into one root, with Node.js at `node/`, and `bin/openspec --version` runs
- **THEN** it prints `2.4.1` without network access

#### Scenario: Unsafe package content
- **WHEN** a package tarball contains an absolute path, a `..` component, a link, a device node or the same path twice
- **THEN** assembly fails naming the package and the entry

### Requirement: Maintainer lockfile update
The kit SHALL provide a maintainer procedure, which needs network access, that:
- regenerates the lockfile for a chosen OpenSpec version;
- installs the same lockfile with `npm ci --ignore-scripts --omit=dev --no-bin-links`;
- compares the npm tree with the assembled bundle file by file, content and executable bit, ignoring npm's own `.package-lock.json`;
- prints the new bundle SHA-256 for the recipes.

#### Scenario: Assembled tree matches npm
- **WHEN** the maintainer runs the procedure for OpenSpec `2.4.1`
- **THEN** it reports no difference between the two trees and prints the bundle SHA-256 committed in the recipes

#### Scenario: Assembled tree differs from npm
- **WHEN** the two trees differ in any file or executable bit
- **THEN** the procedure fails, listing the differing paths, and changes no committed file
