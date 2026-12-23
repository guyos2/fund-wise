# GemelWise installer for Windows (PowerShell).
#
#   irm https://raw.githubusercontent.com/guyos2/fund-wise/main/docs/install.ps1 | iex
#
# What it does (no admin rights, nothing installed system-wide):
#   1. Uses uv (https://docs.astral.sh/uv) to get Python. If uv is missing it is installed
#      into %USERPROFILE%\.local\bin. If a suitable Python (3.10+) already exists it is reused,
#      otherwise uv downloads a private copy. Node is not needed.
#   2. Downloads the latest GemelWise release into %LOCALAPPDATA%\GemelWise\app and installs
#      its dependencies in a private virtual environment.
#   3. Creates GemelWise shortcuts on the Desktop and in the Start menu.
#   4. Starts GemelWise and opens it in the browser.
# Running it again updates to the latest version. Your portfolio (funds.db) lives next to
# the app folder, not inside it, so updates never touch it.
#
# Messages are in English on purpose: the Windows console does not render Hebrew correctly.
# Everything runs inside a function and reports errors with throw (never exit), so a failure
# does not close the PowerShell window it was pasted into.

# Pasted with "| iex" this runs in the user's own session: remember their settings and restore
# them at the end.
$GwSavedEap = $ErrorActionPreference
$GwSavedProgress = $ProgressPreference
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # Invoke-WebRequest is much faster without the progress bar
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

function Say([string]$Message) { Write-Host "==> $Message" -ForegroundColor Yellow }

# Runs a native program and returns its exit code. With ErrorActionPreference=Stop, Windows
# PowerShell 5.1 turns anything a native program writes to stderr into a terminating error,
# so it is relaxed for the duration of the call.
function Invoke-Native([string]$Exe, [string[]]$Arguments) {
    $saved = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { & $Exe @Arguments | Out-Host; return $LASTEXITCODE }
    finally { $ErrorActionPreference = $saved }
}

function Install-GemelWise {
    $Repo   = 'guyos2/fund-wise'
    $ZipUrl = if ($env:GEMELWISE_ZIP_URL) { $env:GEMELWISE_ZIP_URL } else { "https://github.com/$Repo/releases/latest/download/gemelwise.zip" }
    $PyReq  = '>=3.10,<3.16'   # tested up to 3.15
    $Base   = if ($env:GEMELWISE_HOME) { $env:GEMELWISE_HOME } else { Join-Path $env:LOCALAPPDATA 'GemelWise' }
    $App    = Join-Path $Base 'app'
    $New    = Join-Path $Base 'app.new'
    $Old    = Join-Path $Base 'app.old'

    Say "Installing GemelWise into: $Base"
    New-Item -ItemType Directory -Force -Path $Base | Out-Null
    # Marks the data folder; start.py keeps funds.db here.
    New-Item -ItemType File -Force -Path (Join-Path $Base '.gemelwise') | Out-Null

    # --- 1. uv (provides Python without admin rights) ---
    $uv = $null
    $found = Get-Command uv -ErrorAction SilentlyContinue
    if ($found) { $uv = $found.Source }
    if (-not $uv) {
        foreach ($c in @((Join-Path $HOME '.local\bin\uv.exe'), (Join-Path $HOME '.cargo\bin\uv.exe'))) {
            if (Test-Path $c) { $uv = $c; break }
        }
    }
    if (-not $uv) {
        Say 'Installing uv (Python manager, user folder only)...'
        $env:UV_NO_MODIFY_PATH = '1'
        # A separate process, so anything the uv installer does cannot end this script.
        powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" | Out-Null
        $uv = Join-Path $HOME '.local\bin\uv.exe'
        if (-not (Test-Path $uv)) { throw 'uv installation failed.' }
    }

    # --- 2. Download the app (extracted next to the final folder, then swapped in) ---
    Say 'Downloading the latest version...'
    $Zip = Join-Path $Base 'gemelwise.zip'
    if (Test-Path $New) { Remove-Item -Recurse -Force $New }
    if (Test-Path $ZipUrl) { Copy-Item $ZipUrl $Zip }   # local file (testing)
    else { Invoke-WebRequest -Uri $ZipUrl -OutFile $Zip -UseBasicParsing }
    Expand-Archive -Path $Zip -DestinationPath $New -Force
    Remove-Item -Force $Zip
    if (-not (Test-Path (Join-Path $New 'start.py'))) { throw 'The downloaded package is invalid.' }

    # Stop a running copy before replacing its files.
    $OldPy = Join-Path $App '.venv\Scripts\python.exe'
    if ((Test-Path $OldPy) -and (Test-Path (Join-Path $App 'start.py'))) {
        Invoke-Native $OldPy @((Join-Path $App 'start.py'), 'stop') | Out-Null
    }

    if (Test-Path $Old) { Remove-Item -Recurse -Force $Old }
    if (Test-Path $App) { Move-Item $App $Old }
    Move-Item $New $App

    $Py  = Join-Path $App '.venv\Scripts\python.exe'
    $Pyw = Join-Path $App '.venv\Scripts\pythonw.exe'
    try {
        Say 'Setting up Python and dependencies (first time can take a minute)...'
        if ((Invoke-Native $uv @('venv', '-q', '--python', $PyReq, (Join-Path $App '.venv'))) -ne 0) {
            throw 'Creating the Python environment failed.'
        }
        if ((Invoke-Native $uv @('pip', 'install', '-q', '--python', $Py, '-r', (Join-Path $App 'requirements-local.txt'))) -ne 0) {
            throw 'Installing dependencies failed.'
        }
    } catch {
        # Put the previous version back so an update never leaves a broken install.
        if (Test-Path $App) { Remove-Item -Recurse -Force $App }
        if (Test-Path $Old) { Move-Item $Old $App }
        throw "$_ The previous version was kept."
    }
    if (Test-Path $Old) { Remove-Item -Recurse -Force $Old }

    # --- 3. Shortcuts (Desktop + Start menu). pythonw = no console window. ---
    $shell = New-Object -ComObject WScript.Shell
    foreach ($dir in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {
        if (-not $dir) { continue }
        $lnk = $shell.CreateShortcut((Join-Path $dir 'GemelWise.lnk'))
        $lnk.TargetPath = $Pyw
        $lnk.Arguments = '"' + (Join-Path $App 'start.py') + '"'
        $lnk.WorkingDirectory = $App
        $lnk.IconLocation = (Join-Path $App 'icons\gemelwise.ico') + ',0'
        $lnk.Description = 'GemelWise'
        $lnk.Save()
    }

    # --- 4. Start ---
    Say 'Starting GemelWise...'
    Invoke-Native $Py @((Join-Path $App 'start.py')) | Out-Null
    Write-Host ''
    Say 'Done! Next time, open GemelWise from the Desktop or the Start menu.'
    Say 'To update later, run the same install command again.'
}

try { Install-GemelWise }
catch { Write-Host "Error: $_" -ForegroundColor Red }
finally {
    $ErrorActionPreference = $GwSavedEap
    $ProgressPreference = $GwSavedProgress
}
