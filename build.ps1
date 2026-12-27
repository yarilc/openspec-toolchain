<#
.SYNOPSIS
Builds the OpenSpec toolchain bundle and installs it, with the schema 3
recipe for the host architecture, outside the kit (README.md, Operators:
Windows (Podman Machine)).

.DESCRIPTION
The bundle is assembled by the kit's Python assembler (tools/bundle.py) with
the host's Python 3, found as "py -3" or "python": no npm, Node.js, podman.exe
or Podman machine is needed, and no package script runs. Packages are
downloaded from registry.npmjs.org over HTTPS and verified; the bundle must
match the SHA-256 committed in recipes\. An installed bundle with that SHA-256
is reused without downloads and is never overwritten. The sandbox reaches
Windows files through drive letters only (C:\ is /mnt/c), so the kit and the
recipe directory must be on a local drive letter. The script never changes the
sandbox toolchain library: it prints the command that registers the recipe.

.PARAMETER Arch
Target Linux architecture: x86_64 or aarch64 (default: host architecture;
amd64/x64 and arm64 are normalized).

.PARAMETER RecipeDir
Where to install the bundle and the recipe
(default: %LOCALAPPDATA%\openspec-toolchain).

.PARAMETER CaBundle
CA bundle file for a network that re-signs TLS (default: the system trust
store).

.PARAMETER NoRegisterHint
Omit installed paths and registration commands from the output.
#>
[CmdletBinding()]
param(
    [string]$Arch = '',
    [string]$RecipeDir = '',
    [string]$CaBundle = '',
    [switch]$NoRegisterHint
)

Set-StrictMode -Version 3
$ErrorActionPreference = 'Stop'

$Tool = 'openspec'
$Placeholder = '"/openspec-toolchain/bundle.tar"'
$Wrappers = 'hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$OnWindows = ([IO.Path]::DirectorySeparatorChar -eq '\')

function Exit-Build([string]$Message) {
    [Console]::Error.WriteLine('build.ps1: ' + $Message)
    exit 1
}

function Get-FullPath([string]$Path) {
    return [IO.Path]::GetFullPath($Path).TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)
}

function Resolve-UserPath([string]$Path) {
    return Get-FullPath ($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path))
}

function Test-Inside([string]$Path, [string]$Directory) {
    $comparison = [StringComparison]::OrdinalIgnoreCase
    if ([IO.Path]::DirectorySeparatorChar -eq '/') { $comparison = [StringComparison]::Ordinal }
    if ([string]::Equals($Path, $Directory, $comparison)) { return $true }
    foreach ($separator in @([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)) {
        if ($Path.StartsWith($Directory + $separator, $comparison)) { return $true }
    }
    return $false
}

function Test-SandboxPath([string]$Path) {
    # Whether the sandbox's Windows entry can translate the full path: a drive
    # letter (C:\Kits is /mnt/c/Kits), or an absolute POSIX path, as PowerShell
    # 7 gives on Linux. \\server\share and \\?\C:\ are not translated.
    return ($Path -match '^[A-Za-z]:(?:[\\/]|\z)') -or ($Path -match '^/(?!/)')
}

function Get-Field($Object, [string]$Field) {
    if ($Object -isnot [Management.Automation.PSCustomObject]) { return $null }
    $property = $Object.PSObject.Properties[$Field]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function Resolve-Architecture([string]$Requested) {
    $raw = $Requested
    if (-not $raw) {
        try {
            $raw = [string][Runtime.InteropServices.RuntimeInformation]::OSArchitecture
        } catch {
            $raw = ''
        }
        if (-not $raw) {
            if ($env:PROCESSOR_ARCHITEW6432) {
                $raw = $env:PROCESSOR_ARCHITEW6432
            } elseif ($env:PROCESSOR_ARCHITECTURE) {
                $raw = $env:PROCESSOR_ARCHITECTURE
            }
        }
    }
    switch ($raw.ToLowerInvariant()) {
        'x86_64' { return 'x86_64' }
        'amd64' { return 'x86_64' }
        'x64' { return 'x86_64' }
        'aarch64' { return 'aarch64' }
        'arm64' { return 'aarch64' }
        default { return '' }
    }
}

function ConvertTo-JsonString([string]$Value) {
    return '"' + $Value.Replace('\', '\\').Replace('"', '\"') + '"'
}

function Find-Python {
    # "py -3" first (the Python launcher), then "python". Each candidate must
    # run and be Python 3.9 or later: the Microsoft Store alias for python
    # only prints a hint and fails.
    $probe = 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'
    foreach ($candidate in @(@('py', '-3'), @('python'))) {
        $command = Get-Command $candidate[0] -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($null -eq $command) { continue }
        [string[]]$prefix = @($candidate | Select-Object -Skip 1)
        try {
            & $command.Source @prefix -c $probe 2>$null | Out-Null
            $status = $LASTEXITCODE
        } catch {
            $status = 1
        }
        if ($status -eq 0) {
            return [pscustomobject]@{ Path = $command.Source; Prefix = $prefix }
        }
    }
    return $null
}

$kit = Get-FullPath $PSScriptRoot
if (-not (Test-SandboxPath $kit)) {
    Exit-Build ('the kit ' + $kit + ' is not on a drive letter; the sandbox reaches Windows files only through ' +
        'drive letters, so copy the kit to a local drive')
}

# Validate every input before creating or writing anything.
if (-not $RecipeDir) {
    if (-not $env:LOCALAPPDATA) { Exit-Build 'LOCALAPPDATA is not set; pass -RecipeDir' }
    $RecipeDir = Join-Path $env:LOCALAPPDATA 'openspec-toolchain'
}
try {
    $RecipeDir = Resolve-UserPath $RecipeDir
} catch {
    Exit-Build ('cannot use the recipe directory ' + $RecipeDir + ': ' + $_.Exception.Message +
        '; choose a directory on a local drive (-RecipeDir)')
}
if (Test-Inside $RecipeDir $kit) {
    Exit-Build ('the recipe directory ' + $RecipeDir + ' is inside the kit; the sandbox refuses recipes inside a ' +
        "session's writable mounts, so choose a directory outside it (-RecipeDir)")
}
if (-not (Test-SandboxPath $RecipeDir)) {
    Exit-Build ('the recipe directory ' + $RecipeDir + ' is not on a drive letter; the sandbox reaches Windows ' +
        'files only through drive letters, so choose a directory on a local drive (-RecipeDir)')
}

$selectedArch = Resolve-Architecture $Arch
if (-not $selectedArch) {
    Exit-Build ("unsupported architecture '" + $Arch + "'; use x86_64 or aarch64")
}

$sourceRecipe = Join-Path (Join-Path $kit 'recipes') ($Tool + '.' + $selectedArch + '.json')
try {
    $recipeText = $Utf8NoBom.GetString([IO.File]::ReadAllBytes($sourceRecipe)).Replace("`r`n", "`n")
    $parsedRecipe = $recipeText | ConvertFrom-Json
} catch {
    Exit-Build ('cannot read ' + $sourceRecipe + ': ' + $_.Exception.Message)
}
$recipeName = Get-Field $parsedRecipe 'name'
$recipeVersion = Get-Field $parsedRecipe 'version'
if (-not (($recipeName -is [string]) -and ($recipeName -ceq $Tool))) {
    Exit-Build ($sourceRecipe + ' does not name the toolchain ' + $Tool)
}
if (-not (($recipeVersion -is [string]) -and ($recipeVersion -cmatch '^[0-9A-Za-z][0-9A-Za-z._+-]{0,63}\z'))) {
    Exit-Build ($sourceRecipe + ' has no usable version: ' + [string]$recipeVersion)
}
$placeholderCount = ($recipeText.Length - $recipeText.Replace($Placeholder, '').Length) / $Placeholder.Length
if ($placeholderCount -ne 1) {
    Exit-Build ($sourceRecipe + ' must name the bundle placeholder ' + $Placeholder + ' exactly once')
}

[string[]]$caArgs = @()
if ($CaBundle) {
    try {
        $CaBundle = Resolve-UserPath $CaBundle
    } catch {
        Exit-Build ('cannot use the CA bundle ' + $CaBundle + ': ' + $_.Exception.Message)
    }
    if (-not (Test-Path -LiteralPath $CaBundle -PathType Leaf)) {
        Exit-Build ('the CA bundle ' + $CaBundle + ' is not a readable file')
    }
    $caArgs = @('--ca-bundle', $CaBundle)
}

$python = Find-Python
if ($null -eq $python) {
    Exit-Build ('Python 3.9 or later is required to assemble the bundle, but neither "py -3" nor "python" runs ' +
        'it; install Python 3 from python.org (with the py launcher) and run build.ps1 again')
}

# Compute the registration directory before writing.
$recipeFileName = $Tool + '-' + $recipeVersion + '.json'
$recipePath = Join-Path $RecipeDir $recipeFileName
$registerDir = $kit
$kitParent = [IO.Path]::GetDirectoryName($kit)
if ($kitParent) { $kitParent = Get-FullPath $kitParent }
if (-not $kitParent -or (Test-Inside $recipePath $kitParent)) {
    $registerDir = Join-Path $kit 'tests'
    if (-not (Test-Path -LiteralPath $registerDir -PathType Container)) {
        Exit-Build ('the kit has no tests directory (' + $registerDir + '); move the kit into a subdirectory such as C:\Kits\ and run the build again')
    }
}

try {
    [void][IO.Directory]::CreateDirectory($RecipeDir)
} catch {
    Exit-Build ('cannot create ' + $RecipeDir + ': ' + $_.Exception.Message)
}

# The assembler reports progress and errors on stderr and one JSON object on stdout.
$assembler = Join-Path (Join-Path $kit 'tools') 'bundle.py'
[string[]]$pythonArgs = @($python.Prefix) + @('-I', $assembler, 'install', '--dest-dir', $RecipeDir) + $caArgs
$output = @(& $python.Path @pythonArgs)
if ($LASTEXITCODE -ne 0) {
    Exit-Build 'the bundle was not installed (see the message above); nothing was registered'
}
try {
    $result = ($output | Select-Object -Last 1) | ConvertFrom-Json
    $bundlePath = [string](Get-Field $result 'bundle')
    $bundleSha256 = [string](Get-Field $result 'sha256')
    $reused = [bool](Get-Field $result 'reused')
} catch {
    Exit-Build ('cannot read the assembler result: ' + $_.Exception.Message)
}
if (-not $bundlePath -or -not (Test-Path -LiteralPath $bundlePath -PathType Leaf)) {
    Exit-Build ('the assembler did not report an installed bundle')
}

$recipeBytes = $Utf8NoBom.GetBytes($recipeText.Replace($Placeholder, (ConvertTo-JsonString $bundlePath)))
$staged = Join-Path $RecipeDir ('.' + $recipeFileName + '.' + [Guid]::NewGuid().ToString('N') + '.tmp')
$destinationReadOnly = $false
if ($OnWindows -and [IO.File]::Exists($recipePath)) {
    $destinationReadOnly = (([IO.File]::GetAttributes($recipePath) -band [IO.FileAttributes]::ReadOnly) -ne 0)
}
$clearedReadOnly = $false
try {
    [IO.File]::WriteAllBytes($staged, $recipeBytes)
    if ([IO.File]::Exists($recipePath)) {
        if ($destinationReadOnly) {
            # File.Replace cannot overwrite a read-only destination; clear it only
            # for the publication step and restore it here if replacement fails.
            [IO.File]::SetAttributes($recipePath,
                [IO.FileAttributes]([IO.File]::GetAttributes($recipePath) -band (-bnot [IO.FileAttributes]::ReadOnly)))
            $clearedReadOnly = $true
        }
        # [NullString]::Value: a plain $null would reach .NET as an empty backup path.
        [IO.File]::Replace($staged, $recipePath, [NullString]::Value)
    } else {
        [IO.File]::Move($staged, $recipePath)
    }
    if ($OnWindows) {
        # Apply the attribute after publication so the staged file stays writable
        # for File.Replace; the sandbox projects it as the Linux read-only bits.
        [IO.File]::SetAttributes($recipePath,
            [IO.FileAttributes]([IO.File]::GetAttributes($recipePath) -bor [IO.FileAttributes]::ReadOnly))
    }
} catch {
    $reason = $_.Exception.Message
    if ($clearedReadOnly -and [IO.File]::Exists($recipePath)) {
        try {
            [IO.File]::SetAttributes($recipePath,
                [IO.FileAttributes]([IO.File]::GetAttributes($recipePath) -bor [IO.FileAttributes]::ReadOnly))
        } catch {
            $reason += '; could not restore the read-only attribute on ' + $recipePath + ': ' + $_.Exception.Message
        }
    }
    Remove-Item -LiteralPath $staged -Force -ErrorAction SilentlyContinue
    Exit-Build ('cannot write ' + $recipePath + ': ' + $reason)
}

$state = if ($reused) { 'reused, already installed' } else { 'assembled and verified' }
Write-Output ''
Write-Output ('Installed the OpenSpec toolchain recipe (' + $Tool + ' ' + $recipeVersion + '; ' + $selectedArch +
    ') and its bundle (' + $state + ').')
if (-not $NoRegisterHint.IsPresent) {
    Write-Output ('Recipe: ' + $recipePath)
    Write-Output ('Bundle: ' + $bundlePath)
    Write-Output ('Bundle SHA-256: ' + $bundleSha256)
    Write-Output ''
    Write-Output ('Register the toolchain from PowerShell with any sandbox wrapper (' + $Wrappers + '), for example:')
    Write-Output ''
    Write-Output ("  Set-Location -LiteralPath '" + $registerDir.Replace("'", "''") + "'")
    Write-Output ("  hull-core --hull-toolchain add '" + $recipePath.Replace("'", "''") + "'")
    Write-Output ''
    Write-Output 'Run the commands as printed, not from your home directory: the wrappers refuse files inside the directory they run from.'
    Write-Output 'Keep the bundle where it is: --hull-toolchain restore reads it again from this path.'
}
