# Tasks

## 1. Windows recipe publication

- [x] 1.1 Update `build.ps1` to apply the Windows read-only attribute before reporting success and keep the existing atomic replacement for recipes already marked read-only. Extend the first-build and rebuild cases in `tests/build_ps1_tests.ps1` to check the attribute on Windows and use a changed recipe on the second build so the test proves replacement. Keep the existing path, JSON format, and staging cleanup assertions. Check that `-NoRegisterHint` still publishes a read-only recipe on Windows.
- [x] 1.2 Restore the original read-only attribute if replacement fails and the original remains at the destination. Add a Windows regression case that prevents replacement of an existing recipe, then verifies its original contents and attribute, the nonzero exit, staging cleanup, and absence of an `add` hint. Verify that setting the final attribute is part of the build's error handling.
- [x] 1.3 Update the Windows section of `README.md` to describe the automatically protected JSON and direct registration after a build or rebuild. Run `python3 -m unittest discover -s tests -p test_readme.py` to check the documented interface.

## 2. Integration verification

- [x] 2.1 Run the existing PowerShell suite and PSScriptAnalyzer with the available PowerShell toolchain. Verify the shared publication path and run the kit's Python suite with `OPENSPEC_TOOLCHAIN_REQUIRE_REFERENCE=1` against the sibling `hull-core` checkout. Run strict OpenSpec validation and `git diff --check`.

Windows host verification (PowerShell 5.1 and 7 on Windows, Windows 11 DrvFS build/rebuild and Hull registration, and a fresh-session smoke test) is excluded from this change by operator decision and will be run after closure; see `docs/validation.md`.
