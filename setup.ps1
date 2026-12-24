# Sets up the toolkit: checks the programs it needs, makes its own Python folder (.venv), installs
# the packages, and downloads the models. Run it through setup.cmd. Safe to run again.
param([switch]$Install, [switch]$Vietnamese, [switch]$SkipModels)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:PYTHONUTF8 = '1'
$env:HF_HUB_DISABLE_XET = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = '1'
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'

function Update-ToolPath {
    # New programs are on the saved PATH, but not yet on this window's.
    $saved = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
    foreach ($folder in $saved -split ';') {
        if ($folder -and (($env:Path -split ';') -notcontains $folder)) { $env:Path += ";$folder" }
    }
}

function Test-Tool([string]$name) { return [bool](Get-Command $name -ErrorAction SilentlyContinue) }

function Get-Python313 {
    # The Windows "py" launcher finds every installed Python.
    if (Test-Tool 'py') {
        $path = & py -3.13 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $path) { return "$path".Trim() }
    }
    foreach ($path in @("$env:LOCALAPPDATA\Programs\Python\Python313\python.exe", "$env:ProgramFiles\Python313\python.exe")) {
        if (Test-Path $path) { return $path }
    }
    return $null
}

function Test-Browser {
    foreach ($root in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA)) {
        if ($root -and ((Test-Path "$root\Google\Chrome\Application\chrome.exe") -or (Test-Path "$root\Microsoft\Edge\Application\msedge.exe"))) { return $true }
    }
    return $false
}

function Test-Node {
    if (-not (Test-Tool 'node')) { return $false }
    return [int]((& node --version) -replace '^v(\d+).*', '$1') -ge 22
}

$programs = @(
    @{ Name = 'Python 3.13'; Id = 'Python.Python.3.13'; Why = 'runs the scripts'; Have = { [bool](Get-Python313) } },
    @{ Name = 'FFmpeg'; Id = 'Gyan.FFmpeg'; Why = 'cuts and joins video and sound'; Have = { (Test-Tool 'ffmpeg') -and (Test-Tool 'ffprobe') } },
    @{ Name = 'Node.js'; Id = 'OpenJS.NodeJS.LTS'; Why = 'runs the drawings and some renders'; Have = { Test-Node } },
    @{ Name = 'Google Chrome'; Id = 'Google.Chrome'; Why = 'draws the frames'; Have = { Test-Browser } }
)

Write-Host "Step 1 of 4: programs"
Update-ToolPath
$canAsk = [Environment]::UserInteractive -and -not [Console]::IsInputRedirected
$left = @()
foreach ($program in $programs) {
    if (& $program.Have) { Write-Host "  have $($program.Name)"; continue }
    $command = "winget install --id $($program.Id) -e --source winget"
    $yes = $Install
    if (-not $yes -and $canAsk) {
        Write-Host "  $($program.Name) is missing. It $($program.Why)."
        $yes = (Read-Host "  Install it now with '$command'? Type y or n") -match '^\s*y'
    }
    if ($yes) {
        if (-not (Test-Tool 'winget')) { Write-Host "  Windows' installer (winget) is missing. Get 'App Installer' from the Microsoft Store."; $left += $command; continue }
        & winget install --id $program.Id -e --source winget --accept-package-agreements --accept-source-agreements | Out-Host
        Update-ToolPath
        if (& $program.Have) { Write-Host "  installed $($program.Name)"; continue }
        Write-Host "  $($program.Name) still can't be found. Close this window, open a new one and run setup.cmd again."
    }
    $left += $command
}
if ($left.Count) {
    Write-Host "`nNothing else was changed. These programs are still needed:"
    $left | ForEach-Object { Write-Host "  $_" }
    Write-Host "Install them, open a new window, and run setup.cmd again. To let setup install them: setup.cmd -Install"
    exit 1
}

Write-Host "Step 2 of 4: Python packages (about 0.5 GB the first time)"
$python = Join-Path $here '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    & (Get-Python313) -m venv (Join-Path $here '.venv')
    if ($LASTEXITCODE -ne 0) { Write-Host 'Python could not make the .venv folder.'; exit 1 }
}
$lists = @('-r', (Join-Path $here 'requirements.txt'))
if ($Vietnamese) { $lists += @('-r', (Join-Path $here 'requirements-vietnamese.txt')) }
& $python -m pip install --quiet @lists
if ($LASTEXITCODE -ne 0) { Write-Host 'The packages did not install. Check your internet connection and run setup.cmd again.'; exit 1 }
Write-Host '  packages ready'

Write-Host "Step 3 of 4: models (about 2 GB the first time)"
if ($SkipModels) { Write-Host '  skipped' }
else {
    $options = @()
    if ($Vietnamese) { $options += '--vietnamese' }
    & $python (Join-Path $here 'scripts\get_models.py') @options
    if ($LASTEXITCODE -ne 0) { Write-Host 'The models did not download. Run setup.cmd again to carry on.'; exit 1 }
}

Write-Host "Step 4 of 4: check"
& $python (Join-Path $here 'scripts\doctor.py')
exit $LASTEXITCODE
