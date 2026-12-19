# Design

## Context

`tools/update-lock.sh` compares the assembled bundle to npm without lifecycle scripts. Each recipe pins the same bundle and a separate architecture-specific Node runtime. See `proposal.md` for the affected input.

## Goals / Non-Goals

**Goals**

- Select and verify an admitted release of the standalone OpenSpec bundle.
- Preserve the existing acceptance contracts that the updated input serves.

**Non-Goals**

- Unrelated pin changes or publication outside the existing release procedure.

## Decisions

1. **Admission and evidence.** Use the family update admission policy in `hull-core/docs/propagation.md` before editing the pin. The December 19 availability check is a baseline for review. Record the check time, source publication times, any exclusions, package and advisory findings, and the decision in the owning repository's `docs/validation.md`. Review the lock diff and advisories for every changed dependency after `tools/update-lock.sh` resolves npm. The 2.4.1 `skills` line still selects `tar` 7, so document the existing dependency finding and its applicability to local-only skill installation.
2. **Update scope.** Use the existing maintainer workflow and byte-for-byte tree comparison. Keep the separately bundled Node.js 24 runtime and preserve installation under the operator's configured paths. Use a disposable edited project skill to check the scripted update behavior.
3. **Integration and rollout.** Keep the kit version and release-smoke files within the existing release procedure. Verify the changed inputs with the kit's Bash/PowerShell entry points as applicable.

## Risks / Trade-offs

- A lock resolver can select an unexpected transitive dependency or bundle layout → inspect all lock entries and test offline version, paths and tree equality.

## Migration Plan

1. Verify the source and artifact identity before selecting the candidate.
2. Stage the scoped changes and run the applicable session checks before treating the candidate as usable.
3. If validation finds a regression, retain the previous pin and record the failure. If a candidate image or kit was already installed for a smoke run, revert to the last verified installation through its existing rollback or registration procedure.

## Upstream Sources

- [OpenSpec 2.4.1 notes](https://github.com/Fission-AI/OpenSpec/releases/tag/v2.4.1) and [npm metadata](https://registry.npmjs.org/@fission-ai%2Fopenspec/2.4.1)
