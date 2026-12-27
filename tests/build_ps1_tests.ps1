# Host unit tests for build.ps1 (Windows PowerShell 5.1, PowerShell 7 on
# Windows, and PowerShell 7 on Linux).
#
# The Python assembler is replaced by a stub on PATH that records its
# arguments and installs a fake bundle; tests/test_bundle.py and
# tests/test_build_sh.py test the real assembler. Run from the repository root:
#   powershell -NoProfile -ExecutionPolicy Bypass -File tests\build_ps1_tests.ps1
#   pwsh -NoProfile -File tests/build_ps1_tests.ps1
Set-StrictMode -Version 3
$ErrorActionPreference = 'Stop'

$kit = Split-Path -Parent $PSScriptRoot
$buildScript = Join-Path $kit 'build.ps1'
# The Hull wrappers that the registration hint names, as in build.sh and README.md.
$expectedWrappers = 'hull-core, hull-amber, hull-cobalt, hull-jade, hull-opal, hull-quartz or hull-slate'
$onWindows = ([IO.Path]::DirectorySeparatorChar -eq '\')
$tempRoot = if ($env:OPENSPEC_TOOLCHAIN_TEST_TMPDIR) {
    $env:OPENSPEC_TOOLCHAIN_TEST_TMPDIR
} elseif ($env:HULL_TEST_TMPDIR) {
    $env:HULL_TEST_TMPDIR
} else {
    [IO.Path]::GetTempPath()
}
if ($PSVersionTable.PSEdition -eq 'Desktop') {
    $psExe = Join-Path $PSHOME 'powershell.exe'
} else {
    $psExe = (Get-Process -Id $PID).Path
}
$stubSha256 = '0123456789ab' + ('0' * 52)
$placeholder = '"/openspec-toolchain/bundle.tar"'
$utf8 = New-Object System.Text.UTF8Encoding($false)

$script:Passed = 0
$script:Failed = 0
$script:Skipped = 0

$stubScript = @'
$a = @($args | ForEach-Object { [string]$_ })
if ($a -contains '-c') { exit [int]$env:STUB_PROBE_EXIT }
Add-Content -LiteralPath $env:STUB_LOG -Value ($a -join '|') -Encoding UTF8
if ($env:STUB_FAIL) { [Console]::Error.WriteLine('bundle.py: stub failure'); exit 1 }
$dest = $a[[array]::IndexOf($a, '--dest-dir') + 1]
$path = Join-Path $dest 'openspec-2.4.1-bundle-0123456789ab.tar'
[IO.File]::WriteAllText($path, 'stub')
[Console]::Out.WriteLine('Downloading fixture 1.0.0 (stdout noise before the result)')
[Console]::Out.WriteLine((@{ bundle = $path; sha256 = ('0123456789ab' + ('0' * 52)); reused = $false } | ConvertTo-Json -Compress))
'@

function ConvertTo-PsLiteral([string]$Value) {
    return "'" + $Value.Replace("'", "''") + "'"
}

function Write-PythonStub([string]$Directory, [string[]]$Names) {
    [void][IO.Directory]::CreateDirectory($Directory)
    $stub = Join-Path $Directory 'stub-python.ps1'
    [IO.File]::WriteAllText($stub, $stubScript, $utf8)
    foreach ($name in $Names) {
        if ($onWindows) {
            $text = '@"' + $psExe + '" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + $stub + '" %*' +
                "`r`n@exit /b %ERRORLEVEL%`r`n"
            [IO.File]::WriteAllText((Join-Path $Directory ($name + '.cmd')), $text)
        } else {
            $path = Join-Path $Directory $name
            [IO.File]::WriteAllText($path, "#!/bin/sh`nexec '" + $psExe + "' -NoProfile -NonInteractive -File '" +
                $stub + "' `"`$@`"`n")
            & chmod 755 $path
        }
    }
}

function Invoke-BuildScript([string]$ArgExpr, [string]$Work, [hashtable]$EnvOverrides = @{}, [string[]]$Stubs = @('py', 'python')) {
    $bin = Join-Path $Work 'bin'
    if ($Stubs.Count -gt 0) { Write-PythonStub $bin $Stubs } else { [void][IO.Directory]::CreateDirectory($bin) }
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $psExe
    $psi.WorkingDirectory = $Work
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $cmd = '& ' + (ConvertTo-PsLiteral $buildScript) + ' ' + $ArgExpr + '; exit $LASTEXITCODE'
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
    $psi.Arguments = '-NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand ' + $encoded
    $systemPath = if ($onWindows) { Join-Path $env:SystemRoot 'System32' } else { '/usr/bin:/bin' }
    $psi.EnvironmentVariables['PATH'] = $bin + [IO.Path]::PathSeparator + $systemPath
    $psi.EnvironmentVariables['STUB_LOG'] = Join-Path $Work 'stub.log'
    $psi.EnvironmentVariables['LOCALAPPDATA'] = Join-Path $Work 'LocalAppData'
    foreach ($key in $EnvOverrides.Keys) {
        if ($null -eq $EnvOverrides[$key]) {
            if ($psi.EnvironmentVariables.ContainsKey($key)) { $psi.EnvironmentVariables.Remove($key) }
        } else {
            $psi.EnvironmentVariables[$key] = [string]$EnvOverrides[$key]
        }
    }
    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $psi
    [void]$proc.Start()
    $stderrTask = $proc.StandardError.ReadToEndAsync()
    $stdout = $proc.StandardOutput.ReadToEnd()
    $proc.WaitForExit()
    return [pscustomobject]@{ Code = $proc.ExitCode; Stdout = $stdout; Stderr = $stderrTask.Result }
}

function Get-StubCall([string]$Work) {
    $log = Join-Path $Work 'stub.log'
    if (-not (Test-Path -LiteralPath $log)) { return @() }
    return @(Get-Content -LiteralPath $log -Encoding UTF8)
}

function Confirm-Condition([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw ('Assertion failed: ' + $Message) }
}

function Confirm-WindowsReadOnly([string]$Path) {
    if ($onWindows) {
        Confirm-Condition ((Get-Item -LiteralPath $Path -Force).IsReadOnly) ('recipe is not read-only: ' + $Path)
    }
}

function Confirm-Refused($Result, [string]$Work, [string]$Expected) {
    Confirm-Condition ($Result.Code -ne 0) 'the build should fail'
    Confirm-Condition ($Result.Stderr.Contains($Expected)) ('stderr lacks "' + $Expected + '": ' + $Result.Stderr)
    Confirm-Condition (-not $Result.Stdout.Contains('--hull-toolchain add')) 'a failed build printed a command'
    Confirm-Condition (@(Get-StubCall $Work).Count -eq 0) 'the assembler ran'
    Confirm-Condition (-not (Test-Path -LiteralPath (Join-Path (Join-Path $Work 'LocalAppData') 'openspec-toolchain'))) 'the recipe directory was created'
}

function Get-ExpectedRecipe([string]$Arch, [string]$BundlePath) {
    $text = $utf8.GetString([IO.File]::ReadAllBytes((Join-Path (Join-Path $kit 'recipes') ('openspec.' + $Arch + '.json'))))
    return $text.Replace($placeholder, '"' + $BundlePath.Replace('\', '\\').Replace('"', '\"') + '"')
}

function Invoke-TestCase([string]$Title, [scriptblock]$Body, [switch]$WindowsOnly) {
    if ($WindowsOnly -and -not $onWindows) {
        $script:Skipped++
        Write-Output ('SKIP: ' + $Title + ' (Windows only)')
        return
    }
    $work = Join-Path $tempRoot ('openspec-tc-ps1-' + [Guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($work)
    try {
        & $Body $work
        $script:Passed++
        Write-Output ('PASS: ' + $Title)
    } catch {
        $script:Failed++
        [Console]::Error.WriteLine('FAIL: ' + $Title + ' -- ' + $_.Exception.Message)
    } finally {
        Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Invoke-TestCase 'Default x86_64 build installs the bundle and writes the recipe with its path' {
    param($work)
    $r = Invoke-BuildScript '-Arch x86_64' $work
    Confirm-Condition ($r.Code -eq 0) ('exit ' + $r.Code + ': ' + $r.Stderr)
    Confirm-Condition ($r.Stdout.Contains('any sandbox wrapper (' + $expectedWrappers + ')')) 'registration hint does not name all seven Hull wrappers'
    $outDir = Join-Path (Join-Path $work 'LocalAppData') 'openspec-toolchain'
    $bundlePath = Join-Path $outDir 'openspec-2.4.1-bundle-0123456789ab.tar'
    $recipePath = Join-Path $outDir 'openspec-2.4.1.json'
    $bytes = [IO.File]::ReadAllBytes($recipePath)
    Confirm-Condition (-not ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB)) 'recipe has a BOM'
    Confirm-Condition (-not ($bytes -contains 13)) 'recipe has CR characters'
    $text = $utf8.GetString($bytes)
    Confirm-Condition ($text -ceq (Get-ExpectedRecipe 'x86_64' $bundlePath)) 'recipe differs beyond the bundle path'
    Confirm-Condition ((($text | ConvertFrom-Json).sources[1].archive) -ceq $bundlePath) 'archive is not the bundle path'
    Confirm-WindowsReadOnly $recipePath
    $calls = @(Get-StubCall $work)
    Confirm-Condition ($calls.Count -eq 1) ('assembler calls: ' + $calls.Count)
    $expectedCall = '-3|-I|' + (Join-Path (Join-Path $kit 'tools') 'bundle.py') + '|install|--dest-dir|' + $outDir
    Confirm-Condition ($calls[0] -ceq $expectedCall) ('assembler call: ' + $calls[0])
    $registerDir = Join-Path $kit 'tests'
    if (-not ([IO.Path]::GetFullPath($recipePath)).StartsWith([IO.Path]::GetDirectoryName($kit) + [IO.Path]::DirectorySeparatorChar)) {
        $registerDir = $kit
    }
    Confirm-Condition ($r.Stdout.Contains("Set-Location -LiteralPath " + (ConvertTo-PsLiteral $registerDir))) ('missing Set-Location: ' + $r.Stdout)
    Confirm-Condition ($r.Stdout.Contains('hull-core --hull-toolchain add ' + (ConvertTo-PsLiteral $recipePath))) 'missing add command'
    Confirm-Condition ($r.Stdout.Contains('Bundle SHA-256: ' + $stubSha256)) 'missing bundle SHA-256'
    Confirm-Condition ($r.Stdout.Contains('Keep the bundle where it is')) 'missing the note to keep the bundle'
}

Invoke-TestCase 'aarch64 picks the arm64 recipe and python is used without the py launcher' {
    param($work)
    $r = Invoke-BuildScript '-Arch arm64 -NoRegisterHint' $work @{} @('python')
    Confirm-Condition ($r.Code -eq 0) ('exit ' + $r.Code + ': ' + $r.Stderr)
    $outDir = Join-Path (Join-Path $work 'LocalAppData') 'openspec-toolchain'
    $recipePath = Join-Path $outDir 'openspec-2.4.1.json'
    $text = $utf8.GetString([IO.File]::ReadAllBytes($recipePath))
    Confirm-Condition ($text -ceq (Get-ExpectedRecipe 'aarch64' (Join-Path $outDir 'openspec-2.4.1-bundle-0123456789ab.tar'))) 'aarch64 recipe differs'
    Confirm-WindowsReadOnly $recipePath
    Confirm-Condition (@(Get-StubCall $work)[0].StartsWith('-I|')) 'python was called with a launcher argument'
    Confirm-Condition (-not $r.Stdout.Contains('--hull-toolchain add')) '-NoRegisterHint printed a command'
}

Invoke-TestCase 'RecipeDir and CaBundle are passed as full paths; quotes are escaped' {
    param($work)
    $ca = Join-Path $work 'corp ca.pem'
    [IO.File]::WriteAllText($ca, 'ca')
    $recipeDir = Join-Path $work "it's recipes"
    $r = Invoke-BuildScript ('-Arch x86_64 -RecipeDir ' + (ConvertTo-PsLiteral $recipeDir) + ' -CaBundle ' + (ConvertTo-PsLiteral $ca)) $work
    Confirm-Condition ($r.Code -eq 0) ('exit ' + $r.Code + ': ' + $r.Stderr)
    $calls = @(Get-StubCall $work)
    Confirm-Condition ($calls[0].EndsWith('|--dest-dir|' + $recipeDir + '|--ca-bundle|' + $ca)) ('assembler call: ' + $calls[0])
    $recipePath = Join-Path $recipeDir 'openspec-2.4.1.json'
    Confirm-Condition ($r.Stdout.Contains("add '" + $recipePath.Replace("'", "''") + "'")) ('quoted add command missing: ' + $r.Stdout)
}

Invoke-TestCase 'A rebuild replaces the recipe' {
    param($work)
    $r = Invoke-BuildScript '-Arch x86_64' $work
    Confirm-Condition ($r.Code -eq 0) ('first build: ' + $r.Stderr)
    $outDir = Join-Path (Join-Path $work 'LocalAppData') 'openspec-toolchain'
    $recipePath = Join-Path $outDir 'openspec-2.4.1.json'
    $bundlePath = Join-Path $outDir 'openspec-2.4.1-bundle-0123456789ab.tar'
    Confirm-WindowsReadOnly $recipePath
    $r = Invoke-BuildScript '-Arch aarch64' $work
    Confirm-Condition ($r.Code -eq 0) ('second build: ' + $r.Stderr)
    $text = $utf8.GetString([IO.File]::ReadAllBytes($recipePath))
    Confirm-Condition ($text -ceq (Get-ExpectedRecipe 'aarch64' $bundlePath)) 'the rebuild did not replace the recipe'
    Confirm-WindowsReadOnly $recipePath
    # Ordinal order: Windows PowerShell 5.1 sorts the hyphen differently by culture.
    [string[]]$names = @(Get-ChildItem -LiteralPath $outDir -Force | ForEach-Object { $_.Name })
    [Array]::Sort($names, [StringComparer]::Ordinal)
    Confirm-Condition (($names -join ',') -ceq 'openspec-2.4.1-bundle-0123456789ab.tar,openspec-2.4.1.json') ('files: ' + ($names -join ','))
}

Invoke-TestCase 'A failed Windows replacement keeps the original read-only recipe' -WindowsOnly {
    param($work)
    $r = Invoke-BuildScript '-Arch x86_64' $work
    Confirm-Condition ($r.Code -eq 0) ('first build: ' + $r.Stderr)
    $outDir = Join-Path (Join-Path $work 'LocalAppData') 'openspec-toolchain'
    $recipePath = Join-Path $outDir 'openspec-2.4.1.json'
    $original = $utf8.GetString([IO.File]::ReadAllBytes($recipePath))
    Confirm-WindowsReadOnly $recipePath
    # A reader handle without FileShare.Delete prevents File.Replace of the
    # destination while the second build runs.
    $handle = [IO.File]::Open($recipePath, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try {
        $r = Invoke-BuildScript '-Arch aarch64' $work
    } finally {
        $handle.Dispose()
    }
    Confirm-Condition ($r.Code -ne 0) 'the build should fail when the recipe cannot be replaced'
    Confirm-Condition ($r.Stderr.Contains('cannot write ' + $recipePath)) ('stderr lacks the recipe diagnostic: ' + $r.Stderr)
    Confirm-Condition (-not $r.Stdout.Contains('--hull-toolchain add')) 'a failed build printed a command'
    Confirm-Condition (($utf8.GetString([IO.File]::ReadAllBytes($recipePath))) -ceq $original) 'the original recipe changed'
    Confirm-WindowsReadOnly $recipePath
    $staged = @(Get-ChildItem -LiteralPath $outDir -Force | Where-Object { $_.Name.EndsWith('.tmp') })
    Confirm-Condition ($staged.Count -eq 0) 'a staged file was left behind'
}

Invoke-TestCase 'Assembler failure prints no command and writes no recipe' {
    param($work)
    $r = Invoke-BuildScript '-Arch x86_64' $work @{ STUB_FAIL = '1' }
    Confirm-Condition ($r.Code -ne 0) 'the build should fail'
    Confirm-Condition ($r.Stderr.Contains('stub failure')) ('assembler message missing: ' + $r.Stderr)
    Confirm-Condition (-not $r.Stdout.Contains('--hull-toolchain add')) 'a failed build printed a command'
    $outDir = Join-Path (Join-Path $work 'LocalAppData') 'openspec-toolchain'
    Confirm-Condition (-not (Test-Path -LiteralPath (Join-Path $outDir 'openspec-2.4.1.json'))) 'a recipe was written'
}

Invoke-TestCase 'Missing Python is refused before writing' {
    param($work)
    # Only the empty stub directory on PATH: a system python, as on CI runners, must not be found.
    $r = Invoke-BuildScript '-Arch x86_64' $work @{ PATH = (Join-Path $work 'bin') } @()
    Confirm-Refused $r $work 'Python 3.9 or later is required'
}

Invoke-TestCase 'Too old Python is refused before writing' {
    param($work)
    $r = Invoke-BuildScript '-Arch x86_64' $work @{ STUB_PROBE_EXIT = '1' }
    Confirm-Refused $r $work 'Python 3.9 or later is required'
}

Invoke-TestCase 'Recipe directory inside the kit is refused' {
    param($work)
    $r = Invoke-BuildScript ('-RecipeDir ' + (ConvertTo-PsLiteral (Join-Path $kit 'out'))) $work
    Confirm-Refused $r $work 'is inside the kit'
    Confirm-Condition (-not (Test-Path -LiteralPath (Join-Path $kit 'out'))) 'a directory was created in the kit'
}

Invoke-TestCase 'A kit placed directly in the home directory without tests is refused' {
    param($work)
    $fakeHome = Join-Path $work 'home'
    $kitCopy = Join-Path $fakeHome 'openspec-toolchain-v1.1.0'
    [void][IO.Directory]::CreateDirectory($kitCopy)
    Copy-Item -LiteralPath $buildScript -Destination (Join-Path $kitCopy 'build.ps1')
    foreach ($name in @('recipes', 'tools', 'bundle')) {
        Copy-Item -LiteralPath (Join-Path $kit $name) -Destination (Join-Path $kitCopy $name) -Recurse
    }
    $buildScript = Join-Path $kitCopy 'build.ps1'
    $localAppData = Join-Path (Join-Path $fakeHome 'AppData') 'Local'
    $r = Invoke-BuildScript '-Arch x86_64' $work @{ LOCALAPPDATA = $localAppData }
    $expected = 'the kit has no tests directory (' + (Join-Path $kitCopy 'tests') + '); move the kit into a subdirectory such as C:\Kits\ and run the build again'
    Confirm-Condition ($r.Code -ne 0) 'the build should fail'
    Confirm-Condition ($r.Stderr.Contains($expected)) ('missing relocation guidance: ' + $r.Stderr)
    Confirm-Condition (-not $r.Stdout.Contains('--hull-toolchain add')) 'a failed build printed a command'
    Confirm-Condition (@(Get-StubCall $work).Count -eq 0) 'the assembler ran'
    Confirm-Condition (-not (Test-Path -LiteralPath (Join-Path $localAppData 'openspec-toolchain'))) 'the recipe directory was created'
}

Invoke-TestCase 'Unsupported architecture is refused' {
    param($work)
    Confirm-Refused (Invoke-BuildScript '-Arch riscv64' $work) $work "unsupported architecture 'riscv64'"
}

Invoke-TestCase 'Missing CA bundle is refused' {
    param($work)
    $r = Invoke-BuildScript ('-CaBundle ' + (ConvertTo-PsLiteral (Join-Path $work 'missing.pem'))) $work
    Confirm-Refused $r $work 'is not a readable file'
}

Invoke-TestCase 'Missing LOCALAPPDATA is refused' {
    param($work)
    Confirm-Refused (Invoke-BuildScript '' $work @{ LOCALAPPDATA = $null }) $work 'LOCALAPPDATA is not set'
}

Invoke-TestCase 'A UNC recipe directory is refused' -WindowsOnly {
    param($work)
    Confirm-Refused (Invoke-BuildScript "-RecipeDir '\\server\share\recipes'" $work) $work 'is not on a drive letter'
}

Write-Output ('Passed: ' + $script:Passed + ', failed: ' + $script:Failed + ', skipped: ' + $script:Skipped)
if ($script:Failed -gt 0) { exit 1 }
exit 0
