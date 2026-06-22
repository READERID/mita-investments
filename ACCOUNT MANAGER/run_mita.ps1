# run_mita.ps1
# Dot-sources venv activate if found, otherwise falls back to system python.
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$venvCandidates = @(
    (Join-Path $env:USERPROFILE 'AppData\Roaming\uv\python\cpython-3.14.5-windows-x86_64-none'),
    (Join-Path $scriptDir 'venv'),
    (Join-Path $scriptDir 'env')
)
$pythonExe = $null
foreach ($v in $venvCandidates) {
    $scripts = Join-Path $v 'Scripts'
    $activate = Join-Path $scripts 'Activate.ps1'
        $pyexe = Join-Path $scripts 'python.exe'
        $pyexeRoot = Join-Path $v 'python.exe'
    if (Test-Path $activate) {
        Write-Host "Activating venv: $v" -ForegroundColor Green
        . $activate
        $pythonExe = 'python'
        break
    }
        if (Test-Path $pyexe) {
        Write-Host "Found python.exe in: $v" -ForegroundColor Green
        $pythonExe = $pyexe
        break
    }
        if (Test-Path $pyexeRoot) {
            Write-Host "Found python.exe in venv root: $v" -ForegroundColor Green
            $pythonExe = $pyexeRoot
            break
        }
}
if (-not $pythonExe) {
    Write-Host "No venv activation found - using system python." -ForegroundColor Yellow
    $pythonExe = 'python'
}

$scriptPath = Join-Path $scriptDir 'ACCOUNT MANAGER.py'
Write-Host "Running: $pythonExe $scriptPath" -ForegroundColor Cyan
& $pythonExe $scriptPath
