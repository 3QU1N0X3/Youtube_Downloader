$ErrorActionPreference = 'Stop'
$InstallDir = Join-Path $env:LOCALAPPDATA '3qu1n0x3\Youtube Downloader'
$VenvPythonw = Join-Path $InstallDir '.venv\Scripts\pythonw.exe'
$AppFile = Join-Path $InstallDir 'app.py'

if (-not (Test-Path $VenvPythonw) -or -not (Test-Path $AppFile)) {
    throw 'Run .\install-windows.ps1 first.'
}

$BundledFfmpeg = Join-Path $InstallDir 'ffmpeg'
if (Test-Path (Join-Path $BundledFfmpeg 'ffmpeg.exe')) {
    $env:Path = "$BundledFfmpeg;$env:Path"
}
Start-Process -FilePath $VenvPythonw -ArgumentList ('"' + $AppFile + '"') -WorkingDirectory $InstallDir
