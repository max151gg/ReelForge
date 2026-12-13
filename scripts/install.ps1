$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    $localPython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    if (Test-Path -LiteralPath $localPython) {
        & $localPython -m venv .venv
    } elseif (Get-Command py.exe -ErrorAction SilentlyContinue) {
        & py.exe -3.12 -m venv .venv
    } else {
        throw 'Install 64-bit Python 3.12 from python.org and run Install.cmd again.'
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python 3.12 environment.' }
}
if (-not (Get-Command ffmpeg.exe -ErrorAction SilentlyContinue) -or -not (Get-Command ffprobe.exe -ErrorAction SilentlyContinue)) {
    if (Get-Command winget.exe -ErrorAction SilentlyContinue) {
        & winget.exe install --id Gyan.FFmpeg --exact --source winget --scope user
        if ($LASTEXITCODE -ne 0) { throw 'Install the FFmpeg full build with FFprobe and add its bin directory to PATH.' }
        $env:PATH = [Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User')
    } else { throw 'Install FFmpeg and FFprobe on PATH. See INSTALLATION.md.' }
}
& .\.venv\Scripts\python.exe -m pip install --quiet --disable-pip-version-check --only-binary=:all: -r requirements.lock
if ($LASTEXITCODE -ne 0) { throw 'Could not install the locked dependencies.' }
& .\.venv\Scripts\python.exe -m scripts.check
if ($LASTEXITCODE -ne 0) { throw 'A runtime dependency is missing.' }
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
