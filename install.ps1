$ErrorActionPreference = "Stop"

function Fail([string]$Message) {
    Write-Error "ContextLedger install failed: $Message"
    exit 1
}

$pythonCommand = $null
$pythonArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    $pythonCommand = "py"
    $pythonArgs = @("-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonCommand = "python"
} else {
    Fail "Python 3.11+ was not found. Install Python from https://www.python.org/downloads/windows/ and enable the Python launcher or PATH option."
}

$versionText = & $pythonCommand @pythonArgs -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0) { Fail "Could not run Python." }
$version = [version]$versionText
if ($version -lt [version]"3.11") {
    Fail "Python 3.11+ is required; found $versionText. Install a newer Python and rerun this script."
}

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$installRoot = Join-Path $env:LOCALAPPDATA "ContextLedger"
$venv = Join-Path $installRoot "venv"
$binDir = Join-Path $HOME ".local\bin"
$launcher = Join-Path $binDir "memory.cmd"

New-Item -ItemType Directory -Force -Path $installRoot, $binDir | Out-Null
Write-Host "Creating isolated environment at $venv ..."
if (Test-Path $venv) { Remove-Item -Recurse -Force $venv }
& $pythonCommand @pythonArgs -m venv $venv
if ($LASTEXITCODE -ne 0) { Fail "Could not create the virtual environment. Verify that the Python installation includes venv support." }

$venvPython = Join-Path $venv "Scripts\python.exe"
Write-Host "Installing ContextLedger and runtime dependencies ..."
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { Fail "pip upgrade failed. Check your network connection and retry." }
& $venvPython -m pip install $repoRoot
if ($LASTEXITCODE -ne 0) { Fail "Project installation failed. Check the error above and retry." }

@"
@echo off
"$venv\Scripts\memory.exe" %*
"@ | Set-Content -Encoding Ascii -Path $launcher

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$pathEntries = @()
if ($userPath) { $pathEntries = $userPath -split ";" }
if (-not ($pathEntries | Where-Object { $_.TrimEnd("\") -ieq $binDir.TrimEnd("\") })) {
    $newPath = if ([string]::IsNullOrWhiteSpace($userPath)) { $binDir } else { "$userPath;$binDir" }
    [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
}
if (($env:Path -split ";") -notcontains $binDir) { $env:Path = "$binDir;$env:Path" }

Write-Host ""
Write-Host "ContextLedger installed successfully."
Write-Host "Run: memory --help"
Write-Host "If another terminal was already open, restart it to load the updated user PATH."
