$ErrorActionPreference = 'Stop'

$InstallDir = Join-Path $env:LOCALAPPDATA '3qu1n0x3\Youtube Downloader'
$VenvDir = Join-Path $InstallDir '.venv'
$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'
$VenvPythonw = Join-Path $VenvDir 'Scripts\pythonw.exe'
$BundledFfmpegDir = Join-Path $InstallDir 'ffmpeg'

if (-not (Get-Command py -ErrorAction SilentlyContinue) -and -not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw 'Python 3 is required. Install it from python.org, enable the Python Launcher, then run this script again.'
}
$PythonVersion = if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
} else {
    & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
}
if ($LASTEXITCODE -ne 0 -or [version]$PythonVersion -lt [version]'3.11') {
    throw 'Python 3.11 or newer is required.'
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Copy-Item -Force (Join-Path $PSScriptRoot 'app.py') (Join-Path $InstallDir 'app.py')
Copy-Item -Force (Join-Path $PSScriptRoot 'requirements.txt') (Join-Path $InstallDir 'requirements.txt')

if (-not (Test-Path $VenvPython)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 -m venv $VenvDir
    } else {
        & python -m venv $VenvDir
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python environment.' }
}

& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install --upgrade -r (Join-Path $InstallDir 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Could not install yt-dlp.' }

$FfmpegExe = $null
$ExistingFfmpeg = Get-Command ffmpeg.exe -ErrorAction SilentlyContinue
if ($ExistingFfmpeg) {
    $FfmpegExe = Get-Item $ExistingFfmpeg.Source
} else {
    $Winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $Winget) {
        throw 'FFmpeg is required for format conversion. Install winget or install FFmpeg and add it to PATH, then run this script again.'
    }
    & $Winget.Source install --id Gyan.FFmpeg.Essentials --exact --accept-source-agreements --accept-package-agreements --silent
    if ($LASTEXITCODE -ne 0) { throw 'winget could not install FFmpeg.' }

    $PackageRoots = @(
        (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages'),
        (Join-Path $env:ProgramFiles 'WinGet\Packages')
    )
    foreach ($PackageRoot in $PackageRoots) {
        $PackagePattern = Join-Path $PackageRoot 'Gyan.FFmpeg.Essentials_*'
        if (Test-Path $PackageRoot) {
            $Found = Get-ChildItem -Path $PackagePattern -Filter 'ffmpeg.exe' -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($Found) { $FfmpegExe = $Found; break }
        }
    }
}

if ($FfmpegExe) {
    New-Item -ItemType Directory -Force -Path $BundledFfmpegDir | Out-Null
    Copy-Item -Force $FfmpegExe.FullName (Join-Path $BundledFfmpegDir 'ffmpeg.exe')
    $Ffprobe = Join-Path $FfmpegExe.DirectoryName 'ffprobe.exe'
    if (Test-Path $Ffprobe) { Copy-Item -Force $Ffprobe (Join-Path $BundledFfmpegDir 'ffprobe.exe') }
}

$StartMenu = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'
New-Item -ItemType Directory -Force -Path $StartMenu | Out-Null
$ShortcutPath = Join-Path $StartMenu '3qu1n0x3 - Youtube Downloader.lnk'
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $VenvPythonw
$Shortcut.Arguments = '"' + (Join-Path $InstallDir 'app.py') + '"'
$Shortcut.WorkingDirectory = $InstallDir
$Shortcut.Description = '3qu1n0x3 | Youtube Downloader'
$Shortcut.Save()

Write-Host 'Installation complete. Open 3qu1n0x3 - Youtube Downloader from the Start menu, or run .\run-windows.ps1.'
