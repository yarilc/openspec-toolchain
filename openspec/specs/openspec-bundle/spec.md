# openspec-bundle Specification

## Purpose

Produces the OpenSpec CLI bundle from a committed npm lockfile as one byte-identical archive on every host, without npm, Node.js or Podman, and keeps that lockfile up to date.

## Requirements

### Requirement: Pinned dependency tree
The kit SHALL commit an npm lockfile (version 3) pinning `@fission-ai/openspec` `2.3.0` and every runtime dependency. Each package SHALL have an `https://registry.npmjs.org/` tarball URL and a sha512 integrity value. The lockfile SHALL hold no development dependencies.

#### Scenario: Lockfile inspected by a test
- **WHEN** a test reads the committed lockfile
- **THEN** it names `@fission-ai/openspec` `2.3.0`, and every package entry has a registry tarball URL and a sha512 integrity value

### Requirement: Unsupported lockfile entries stop the build
Assembly SHALL support only plain registry packages. It SHALL fail, naming the package and the reason, if an entry:
- declares `os`, `cpu` or `libc`;
- is optional, a development or peer-only dependency, or a link;
- has an install script;
- lacks a sha512 integrity value;
- resolves outside `https://registry.npmjs.org/`.

#### Scenario: Package with an install script
- **WHEN** the lockfile contains an entry with `hasInstallScript`
- **THEN** assembly fails naming that package before writing any output file

#### Scenario: Tarball outside the registry
- **WHEN** an entry resolves to another host or to an `http://` URL
- **THEN** assembly fails naming that package before any download

### Requirement: Verified package downloads
Assembly SHALL download each package tarball over HTTPS with certificate verification, following redirects only to HTTPS URLs. It SHALL check the tarball's sha512 against the lockfile before reading any of its content. It SHALL trust the system CA store, or a CA bundle that the operator names.

#### Scenario: Integrity mismatch
- **WHEN** a downloaded tarball's sha512 differs from the lockfile
- **THEN** assembly fails naming the package, and no bundle is written

#### Scenario: Network that re-signs TLS
- **WHEN** the operator passes a CA bundle that verifies an intercepting proxy
- **THEN** the downloads verify against that bundle and succeed

### Requirement: Bundle content
The bundle SHALL be a tar archive holding:
- each lockfile package under `lib/openspec/<lockfile path>`, with the files of its tarball's top directory, the same set of files that `npm ci --ignore-scripts --omit=dev --no-bin-links` installs;
- the executable launcher `bin/openspec`.

The launcher SHALL run `lib/openspec/node_modules/@fission-ai/openspec/bin/openspec.js` with the toolchain's own `node/bin/node`, passing every argument. No package script SHALL run.

#### Scenario: Launcher runs the bundled CLI
- **WHEN** the bundle and a Node.js `24.23.0` Linux archive are extracted into one root, with Node.js at `node/`, and `bin/openspec --version` runs
- **THEN** it prints `2.3.0` without network access

#### Scenario: Unsafe package content
- **WHEN** a package tarball contains an absolute path, a `..` component, a link, a device node or the same path twice
- **THEN** assembly fails naming the package and the entry

### Requirement: Reproducible bundle archive
The bundle SHALL be byte-identical on every host and Python 3 version the kit supports. It SHALL be an uncompressed tar archive that does not depend on:
- the host's file system, umask or file modes;
- the order in which packages download;
- the current time.

Assembly SHALL compare its SHA-256 with the value committed in the recipes before writing the bundle to its destination.

#### Scenario: Two independent builds
- **WHEN** the bundle is assembled twice from empty download caches, on different hosts or file systems
- **THEN** both archives have the committed SHA-256

#### Scenario: Assembled bundle differs from the committed value
- **WHEN** the assembled archive's SHA-256 differs from the recipes
- **THEN** assembly fails with both values, and neither a bundle nor a recipe is written to the destination

### Requirement: Maintainer lockfile update
The kit SHALL provide a maintainer procedure, which needs network access, that:
- regenerates the lockfile for a chosen OpenSpec version;
- installs the same lockfile with `npm ci --ignore-scripts --omit=dev --no-bin-links`;
- compares the npm tree with the assembled bundle file by file, content and executable bit, ignoring npm's own `.package-lock.json`;
- prints the new bundle SHA-256 for the recipes.

#### Scenario: Assembled tree matches npm
- **WHEN** the maintainer runs the procedure for OpenSpec `2.3.0`
- **THEN** it reports no difference between the two trees and prints the bundle SHA-256 committed in the recipes

#### Scenario: Assembled tree differs from npm
- **WHEN** the two trees differ in any file or executable bit
- **THEN** the procedure fails, listing the differing paths, and changes no committed file
