# Design

## Context

See [proposal.md](proposal.md) for the Windows 11 reproduction. `build.ps1` writes the JSON to a temporary file beside the destination, then publishes it with `File.Move` or `File.Replace`. Hull opens the recipe in the Podman Machine and checks the Linux UID and mode before reading the JSON. Under default DrvFS permissions, the Windows read-only attribute suppresses the Linux write bits. [Microsoft WSL file permissions](https://learn.microsoft.com/en-us/windows/wsl/file-permissions#reading-file-permissions-from-an-existing-windows-file)

## Goals / Non-Goals

- Publish a complete recipe at its existing path and apply the Windows read-only attribute before reporting success in either supported PowerShell edition.
- Scope the change to the kit's JSON publication step. The bundle stays at its content-addressed path for restore, and the wrapper continues to enforce its owner and mode checks.

## Decisions

### Apply the attribute in PowerShell

Set `FileInfo.IsReadOnly` after publishing the final JSON on Windows. Use a platform check compatible with Windows PowerShell 5.1, such as the path separator check already used by the script. Applying the attribute after publication lets the staged source stay writable for `File.Replace`. This uses the Windows file attribute that fixed the reported workflow and leaves drive-wide permission policy to the operator. [Microsoft File.Replace documentation](https://learn.microsoft.com/en-us/dotnet/api/system.io.file.replace?view=netframework-4.8.1)

### Keep the existing atomic replacement

After writing the complete staged JSON, record whether the Windows destination was read-only. If it was, clear that attribute immediately before the existing replacement call. Mark the final path read-only after a successful move or replacement, including when `-NoRegisterHint` is set. Use the existing atomic replacement to preserve the destination path and its Windows ACLs. [Microsoft Win32 file replacement documentation](https://learn.microsoft.com/en-us/windows/win32/fileio/moving-and-replacing-files)

If publication throws and the original read-only destination remains, restore its attribute before returning an error. Clean up the staged file and retain the original failure in the diagnostic if recovery also fails. Report any failure to apply the final attribute as a build error before the registration hint.

## Risks / Trade-offs

- The destination can be writable briefly during replacement. Stage the complete JSON first, limit attribute changes to the publication step, and restore the attribute during error handling.
- PowerShell on Linux can exercise the shared script path but cannot reproduce Windows file replacement or DrvFS permission projection. Use Windows host tests for attribute and replacement behavior and a Windows 11 Podman Machine for Hull registration.
- DrvFS can read existing Linux metadata from the file or mount. The registration acceptance check assumes default DrvFS permissions, an accepted UID, and a recipe outside workspace and state mounts. [Microsoft WSL file permissions](https://learn.microsoft.com/en-us/windows/wsl/file-permissions#reading-file-permissions-from-an-existing-windows-file)

## Migration Plan

Re-run the updated `build.ps1` against the existing recipe directory. It can replace JSON from an earlier build, including a file marked read-only by the operator, and reuse the verified bundle. Then run the printed registration command from PowerShell. If an operator rolls back to an older builder for the same version, they may need to clear the read-only attribute before the rebuild and set it again before registration.
