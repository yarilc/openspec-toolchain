# Tasks

## 1. Upstream admission

- [ ] 1.1 Recheck the standalone OpenSpec bundle under the family admission policy and record the result in `docs/validation.md`. Review the lock diff and advisories for every changed dependency after `tools/update-lock.sh` resolves npm. The 2.4.1 `skills` line still selects `tar` 7, so document the existing dependency finding and its applicability to local-only skill installation. Verify that the entry contains the sources, timestamps, version or digest, and the decision. When the input is held, defer the pin change until a candidate is admitted.

## 2. Pin update and session verification

- [ ] 2.1 Regenerate `bundle/package.json` and `bundle/package-lock.json` with `tools/update-lock.sh 2.4.1`, and update both recipes to the resulting bundle digest and version. Inspect the input diff and confirm that each changed source, version and digest matches the evidence from task 1.1. Compare the resulting code and records with the delta spec scenarios.
- [ ] 2.2 Run `tests/test_bundle.py`, `tests/test_recipes.py`, `tests/test_smoke.py`, and `tests/smoke-openspec.sh` where supported. Verify deterministic tar output, both recipe hashes and offline scripted skill-update behavior. Verify the kit's current docs and changelog reflect the selected input. Apply the existing kit release and smoke procedure at release time. Verify `git diff --check` and that the dated validation entry records the decision, previous and selected pin, supported checks, and reasons for any unavailable checks.

## Follow-up after closure

- Confirm both architecture kit release smokes with the generated archive and record them under the existing kit release procedure.
