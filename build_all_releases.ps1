param(
    [string]$Version = "",
    [string]$WslDistro = "",
    [switch]$SkipWindows,
    [switch]$SkipWsl,
    [switch]$SkipTests,
    [switch]$Clean
)

$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot

# Auto-compute Year.Month.Day.Commit version (matching MCE: The Suite) when -Version is omitted
if ([string]::IsNullOrWhiteSpace($Version)) {
    $DatePart = Get-Date -Format "yyyy.MM.dd"
    $CommitNum = 0
    if ((Test-Path -LiteralPath (Join-Path $Root ".git")) -and ($null -ne (Get-Command "git" -ErrorAction SilentlyContinue))) {
        Push-Location $Root
        try {
            $cnt = (& git rev-list --count --since="00:00:00" HEAD 2>$null)
            if ($LASTEXITCODE -eq 0 -and $cnt -match '^\d+$') {
                $CommitNum = [int]$cnt
            }
        } finally {
            Pop-Location
        }
    }
    $Version = "$DatePart.$CommitNum"
}
$DistDir = Join-Path $Root "dist"
$WinStage = Join-Path $DistDir "_stage_win64"
$LinuxStage = Join-Path $DistDir "_stage_ubuntu_x64"
$SrcStage = Join-Path $DistDir "_stage_source"
$AllStage = Join-Path $DistDir "_stage_all"

Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "  MCE: The Suite — Mod Creator Release Builder (v$Version)" -ForegroundColor Cyan
Write-Host "  Project: $Root" -ForegroundColor Cyan
Write-Host "  Output:  $DistDir" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan

# Verify 7z on PATH
$SevenZip = Get-Command "7z" -ErrorAction SilentlyContinue
if ($null -eq $SevenZip) {
    throw "7z was not found on PATH. Install 7-Zip and ensure 7z.exe is on PATH."
}
Write-Host "  [OK] 7z: $($SevenZip.Source)" -ForegroundColor Green

if ($Clean -and (Test-Path -LiteralPath $DistDir)) {
    Remove-Item -LiteralPath $DistDir -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $DistDir | Out-Null

# 1. Run unit tests
if (-not $SkipTests) {
    Write-Host "`n[1/5] Running Python unit tests..." -ForegroundColor Yellow
    Push-Location $Root
    try {
        & python -m unittest discover -s tests -v
        if ($LASTEXITCODE -ne 0) { throw "Unit tests failed." }
    } finally {
        Pop-Location
    }
}

# 2. Build Windows standalone .exe via PyInstaller
$WinExeOut = Join-Path $WinStage "MCE-TheSuite-ModCreator.exe"
if (-not $SkipWindows) {
    Write-Host "`n[2/5] Building Windows standalone .exe (PyInstaller)..." -ForegroundColor Yellow
    $VenvDir = Join-Path $Root ".build_venv"
    $VenvPy = Join-Path $VenvDir "Scripts\python.exe"
    $VenvPyInst = Join-Path $VenvDir "Scripts\pyinstaller.exe"

    if (-not (Test-Path -LiteralPath $VenvPy)) {
        & python -m venv $VenvDir
        if ($LASTEXITCODE -ne 0) { throw "Failed to create Windows .build_venv." }
    }
    & $VenvPy -m pip install --upgrade pip pyinstaller
    if ($LASTEXITCODE -ne 0) { throw "Failed to install PyInstaller in Windows venv." }

    if (Test-Path -LiteralPath $WinStage) { Remove-Item -LiteralPath $WinStage -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $WinStage | Out-Null

    Push-Location $Root
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $VenvPy -m PyInstaller --noconfirm --clean --onefile --windowed --noupx --name "MCE-TheSuite-ModCreator" --hidden-import "mce_mod_core" --distpath $WinStage mod_creator.py
        $rc = $LASTEXITCODE
        $exists = Test-Path -LiteralPath $WinExeOut
        if ($rc -ne 0 -or -not $exists) {
            throw "Windows PyInstaller build failed (exit code=$rc, exe_exists=$exists, expected='$WinExeOut')."
        }
    } finally {
        $ErrorActionPreference = $prevEap
        Pop-Location
    }
    Copy-Item -LiteralPath (Join-Path $Root "LICENSE") -Destination (Join-Path $WinStage "LICENSE.txt") -Force
    Copy-Item -LiteralPath (Join-Path $Root "README.md") -Destination (Join-Path $WinStage "README.md") -Force
    Write-Host "  [OK] Built Windows executable: $WinExeOut" -ForegroundColor Green
} else {
    Write-Host "`n[2/5] Skipping Windows .exe build (-SkipWindows)." -ForegroundColor DarkGray
}

# 3. Build Ubuntu / Linux standalone binary via WSL
$LinuxBinOut = Join-Path $LinuxStage "MCE-TheSuite-ModCreator"
if (-not $SkipWsl) {
    Write-Host "`n[3/5] Building Ubuntu / Linux standalone binary via WSL..." -ForegroundColor Yellow
    if ($null -eq (Get-Command "wsl" -ErrorAction SilentlyContinue)) {
        throw "wsl.exe was not found. Enable WSL with Ubuntu or pass -SkipWsl."
    }

    if (Test-Path -LiteralPath $LinuxStage) { Remove-Item -LiteralPath $LinuxStage -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $LinuxStage | Out-Null

    # Convert Windows paths to /mnt/<drive>/... for WSL
    function Convert-ToWslPath([string]$WinPath) {
        $full = [System.IO.Path]::GetFullPath($WinPath)
        $drive = $full.Substring(0, 1).ToLowerInvariant()
        $rest = $full.Substring(2) -replace '\\', '/'
        return "/mnt/$drive$rest"
    }

    $WslRoot = Convert-ToWslPath $Root
    $WslOut = Convert-ToWslPath $LinuxStage

    # Write a clean LF-only temp .sh script so PowerShell/wsl.exe argument quoting never mangles $WORK
    $TmpShWin = Join-Path $DistDir "_wsl_build.sh"
    $TmpShWsl = Convert-ToWslPath $TmpShWin
    $WslScript = @"
#!/usr/bin/env bash
set -euo pipefail
WORK="/tmp/mce_mod_creator_wsl_build"
rm -rf "`$WORK"
mkdir -p "`$WORK"
cp "$WslRoot/mod_creator.py" "$WslRoot/mce_mod_core.py" "`$WORK/"
cd "`$WORK"

if ! python3 -c "import tkinter, venv" 2>/dev/null; then
    echo "[WSL] Installing python3-venv and python3-tk in Ubuntu..."
    sudo apt-get update && sudo apt-get install -y python3-venv python3-tk
fi

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip pyinstaller
.venv/bin/python -m PyInstaller --noconfirm --clean --onefile --windowed --noupx --name "MCE-TheSuite-ModCreator" --hidden-import "mce_mod_core" mod_creator.py

cp -f "`$WORK/dist/MCE-TheSuite-ModCreator" "$WslOut/MCE-TheSuite-ModCreator"
chmod +x "$WslOut/MCE-TheSuite-ModCreator"
rm -rf "`$WORK"
"@
    [System.IO.File]::WriteAllText($TmpShWin, ($WslScript -replace "`r`n", "`n"), [System.Text.UTF8Encoding]::new($false))

    # Auto-detect Ubuntu/Debian WSL distro when -WslDistro is omitted (avoids docker-desktop default)
    $TargetDistro = $WslDistro.Trim()
    if ([string]::IsNullOrWhiteSpace($TargetDistro)) {
        $rawList = (& wsl -l -q 2>$null) -join "`n"
        $cleanList = ($rawList -replace "`0", "") -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne "" }
        $TargetDistro = ($cleanList | Where-Object { $_ -match "(?i)ubuntu" } | Select-Object -First 1)
        if ([string]::IsNullOrWhiteSpace($TargetDistro)) {
            $TargetDistro = ($cleanList | Where-Object { $_ -notmatch "(?i)docker-desktop" } | Select-Object -First 1)
        }
        if ([string]::IsNullOrWhiteSpace($TargetDistro)) {
            throw "No Ubuntu/Linux WSL distro found (detected: $($cleanList -join ', ')). Install Ubuntu via 'wsl --install -d Ubuntu' or pass -WslDistro <Name>."
        }
    }
    Write-Host "  Using WSL Distro: $TargetDistro" -ForegroundColor Cyan

    $prevWslEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & wsl -d $TargetDistro -- bash $TmpShWsl
        $wslRc = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevWslEap
        if (Test-Path -LiteralPath $TmpShWin) { Remove-Item -LiteralPath $TmpShWin -Force -ErrorAction SilentlyContinue }
    }
    if ($wslRc -ne 0 -or -not (Test-Path -LiteralPath $LinuxBinOut)) {
        throw "WSL Ubuntu PyInstaller build failed in '$TargetDistro' (exit code $wslRc)."
    }

    Copy-Item -LiteralPath (Join-Path $Root "LICENSE") -Destination (Join-Path $LinuxStage "LICENSE.txt") -Force
    Copy-Item -LiteralPath (Join-Path $Root "README.md") -Destination (Join-Path $LinuxStage "README.md") -Force
    Copy-Item -LiteralPath (Join-Path $Root "INSTALL.md") -Destination (Join-Path $LinuxStage "INSTALL.md") -Force
    Write-Host "  [OK] Built Ubuntu Linux binary: $LinuxBinOut" -ForegroundColor Green
} else {
    Write-Host "`n[3/5] Skipping WSL Ubuntu build (-SkipWsl)." -ForegroundColor DarkGray
}

# 4. Stage clean raw source copy & All-in-One bundle
Write-Host "`n[4/5] Staging source & all-in-one release trees..." -ForegroundColor Yellow
foreach ($dir in @($SrcStage, $AllStage)) {
    if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
}

$SrcFiles = @(
    "mod_creator.py",
    "mce_mod_core.py",
    "README.md",
    "INSTALL.md",
    "LICENSE",
    "run_windows.bat",
    "run_linux.sh",
    "build_exe_windows.bat",
    "build_linux.sh"
)
foreach ($f in $SrcFiles) {
    $p = Join-Path $Root $f
    if (Test-Path -LiteralPath $p) {
        Copy-Item -LiteralPath $p -Destination (Join-Path $SrcStage $f) -Force
    }
}
$TestsSrc = Join-Path $Root "tests"
if (Test-Path -LiteralPath $TestsSrc) {
    Copy-Item -LiteralPath $TestsSrc -Destination (Join-Path $SrcStage "tests") -Recurse -Force
}

# All-in-one bundle combines Windows .exe + Ubuntu binary + Raw Source
Copy-Item -Path (Join-Path $SrcStage "*") -Destination (Join-Path $AllStage "source") -Recurse -Force
if (Test-Path -LiteralPath $WinExeOut) {
    New-Item -ItemType Directory -Force -Path (Join-Path $AllStage "windows") | Out-Null
    Copy-Item -Path (Join-Path $WinStage "*") -Destination (Join-Path $AllStage "windows") -Recurse -Force
}
if (Test-Path -LiteralPath $LinuxBinOut) {
    New-Item -ItemType Directory -Force -Path (Join-Path $AllStage "ubuntu-linux") | Out-Null
    Copy-Item -Path (Join-Path $LinuxStage "*") -Destination (Join-Path $AllStage "ubuntu-linux") -Recurse -Force
}
Copy-Item -LiteralPath (Join-Path $Root "README.md") -Destination (Join-Path $AllStage "README.md") -Force
Copy-Item -LiteralPath (Join-Path $Root "INSTALL.md") -Destination (Join-Path $AllStage "INSTALL.md") -Force
Copy-Item -LiteralPath (Join-Path $Root "LICENSE") -Destination (Join-Path $AllStage "LICENSE.txt") -Force

# 5. Create recommended release archives in dist/ using 7z
Write-Host "`n[5/5] Creating release archives in dist/ with 7z..." -ForegroundColor Yellow
$CreatedArchives = New-Object System.Collections.Generic.List[string]

function Invoke-7zArchive([string]$OutFile, [string]$SourceDir, [string]$TypeFlag) {
    if (Test-Path -LiteralPath $OutFile) { Remove-Item -LiteralPath $OutFile -Force }
    & 7z a $TypeFlag -mx=9 $OutFile (Join-Path $SourceDir "*") | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "7z failed creating $OutFile" }
    $CreatedArchives.Add($OutFile)
    $mb = [math]::Round((Get-Item -LiteralPath $OutFile).Length / 1MB, 2)
    Write-Host "  [ARCHIVE] $(Split-Path -Leaf $OutFile) ($mb MB)" -ForegroundColor Green
}

$Prefix = "MCE-TheSuite-ModCreator-v$Version"

# Windows archives (.zip for universal compatibility + .7z for smallest size)
if (Test-Path -LiteralPath $WinExeOut) {
    Invoke-7zArchive (Join-Path $DistDir "$Prefix-win64.zip") $WinStage "-tzip"
    Invoke-7zArchive (Join-Path $DistDir "$Prefix-win64.7z") $WinStage "-t7z"
}

# Ubuntu / Linux archives (.tar.gz standard Linux + .7z)
if (Test-Path -LiteralPath $LinuxBinOut) {
    $TarTmp = Join-Path $DistDir "$Prefix-ubuntu-x64.tar"
    $TarGz = Join-Path $DistDir "$Prefix-ubuntu-x64.tar.gz"
    if (Test-Path -LiteralPath $TarTmp) { Remove-Item -LiteralPath $TarTmp -Force }
    if (Test-Path -LiteralPath $TarGz) { Remove-Item -LiteralPath $TarGz -Force }
    & 7z a -ttar $TarTmp (Join-Path $LinuxStage "*") | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "7z tar step failed." }
    & 7z a -tgzip -mx=9 $TarGz $TarTmp | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "7z gzip step failed." }
    Remove-Item -LiteralPath $TarTmp -Force
    $CreatedArchives.Add($TarGz)
    $mb = [math]::Round((Get-Item -LiteralPath $TarGz).Length / 1MB, 2)
    Write-Host "  [ARCHIVE] $(Split-Path -Leaf $TarGz) ($mb MB)" -ForegroundColor Green

    Invoke-7zArchive (Join-Path $DistDir "$Prefix-ubuntu-x64.7z") $LinuxStage "-t7z"
}

# Raw Python source archive (.zip)
Invoke-7zArchive (Join-Path $DistDir "$Prefix-source.zip") $SrcStage "-tzip"

# All-in-one bundle (.zip + .7z)
Invoke-7zArchive (Join-Path $DistDir "$Prefix-all-in-one.zip") $AllStage "-tzip"
Invoke-7zArchive (Join-Path $DistDir "$Prefix-all-in-one.7z") $AllStage "-t7z"

# Generate SHA256SUMS.txt for GitHub Releases
$ShaLines = New-Object System.Collections.Generic.List[string]
foreach ($arch in $CreatedArchives) {
    $h = (Get-FileHash -LiteralPath $arch -Algorithm SHA256).Hash.ToLowerInvariant()
    $ShaLines.Add("$h  $(Split-Path -Leaf $arch)")
}
$ShaFile = Join-Path $DistDir "SHA256SUMS.txt"
Set-Content -LiteralPath $ShaFile -Value ($ShaLines -join "`r`n") -Encoding ASCII

# Clean temporary staging folders (leave clean release artifacts in dist/)
foreach ($dir in @($WinStage, $LinuxStage, $SrcStage, $AllStage)) {
    if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }
}

Write-Host "`n============================================================================" -ForegroundColor Green
Write-Host "  RELEASE BUILD COMPLETE! Upload these files from dist/ to GitHub Releases:" -ForegroundColor Green
Write-Host "============================================================================" -ForegroundColor Green
foreach ($arch in $CreatedArchives) {
    Write-Host "  - $(Split-Path -Leaf $arch)" -ForegroundColor Cyan
}
Write-Host "  - SHA256SUMS.txt" -ForegroundColor Cyan
