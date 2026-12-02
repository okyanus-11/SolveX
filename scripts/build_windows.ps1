$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

& $python -m pip install -e ".[dev,ocr,build]"
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }

& $python -m ruff format --check .
if ($LASTEXITCODE -ne 0) { throw "Ruff formatting failed." }

& $python -m ruff check .
if ($LASTEXITCODE -ne 0) { throw "Ruff lint failed." }

& $python -m mypy
if ($LASTEXITCODE -ne 0) { throw "Mypy type-check failed." }

& $python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Tests failed." }

if (Test-Path "build\SOLVEX") { Remove-Item -Recurse -Force "build\SOLVEX" }
if (Test-Path "dist\SOLVEX") { Remove-Item -Recurse -Force "dist\SOLVEX" }

& $python -m PyInstaller "packaging\windows\solvex.spec" --noconfirm --clean
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

$exe = Join-Path $root "dist\SOLVEX\SOLVEX.exe"
if (-not (Test-Path $exe)) { throw "The packaged executable was not produced." }

Copy-Item "README.md" "dist\SOLVEX\README.md" -Force
Copy-Item "LICENSE" "dist\SOLVEX\LICENSE" -Force
Copy-Item "THIRD_PARTY_NOTICES.md" "dist\SOLVEX\THIRD_PARTY_NOTICES.md" -Force

$version = & $python -c "from solvex import __version__; print(__version__)"
if ($LASTEXITCODE -ne 0 -or -not $version) { throw "Could not read the package version." }

$tempRoot = if ($env:RUNNER_TEMP) { $env:RUNNER_TEMP } else { [System.IO.Path]::GetTempPath() }
$versionOutput = Join-Path $tempRoot "solvex-packaged-version.txt"
if (Test-Path $versionOutput) { Remove-Item -Force $versionOutput }
$previousVersionOutput = $env:SOLVEX_VERSION_OUTPUT
$env:SOLVEX_VERSION_OUTPUT = $versionOutput
try {
    $versionProcess = Start-Process -FilePath $exe -Wait -PassThru -WindowStyle Hidden
}
finally {
    if ($null -eq $previousVersionOutput) {
        Remove-Item Env:SOLVEX_VERSION_OUTPUT -ErrorAction SilentlyContinue
    }
    else {
        $env:SOLVEX_VERSION_OUTPUT = $previousVersionOutput
    }
}
if ($versionProcess.ExitCode -ne 0) {
    throw "The packaged executable version check exited with code $($versionProcess.ExitCode)."
}
if (-not (Test-Path $versionOutput)) {
    throw "The packaged executable did not write its version file."
}
$packagedVersion = Get-Content $versionOutput -Raw
$expectedVersion = "SOLVEX $version"
if ($packagedVersion.Trim() -ne $expectedVersion) {
    throw "Packaged version mismatch. Expected '$expectedVersion', got '$packagedVersion'."
}

$previousPlatform = $env:QT_QPA_PLATFORM
$env:QT_QPA_PLATFORM = "offscreen"
try {
    & $python -c "import subprocess, sys; sys.exit(subprocess.run([r'$exe', '--smoke-test']).returncode)"
    if ($LASTEXITCODE -ne 0) {
        throw "The packaged GUI smoke test exited with code $LASTEXITCODE."
    }
    & $python -c "import subprocess, sys; sys.exit(subprocess.run([r'$exe', '--ocr-self-test']).returncode)"
    if ($LASTEXITCODE -ne 0) {
        throw "The packaged OCR self-test exited with code $LASTEXITCODE."
    }
}
finally {
    $env:QT_QPA_PLATFORM = $previousPlatform
}

$zip = Join-Path $root "dist\SOLVEX-$version-windows-x64.zip"
if (Test-Path $zip) { Remove-Item -Force $zip }
Compress-Archive -Path "dist\SOLVEX" -DestinationPath $zip -CompressionLevel Optimal

$hash = Get-FileHash -Algorithm SHA256 $zip
"$($hash.Hash.ToLower())  $(Split-Path -Leaf $zip)" | Set-Content -Encoding ascii "$zip.sha256"
Write-Host "Built $zip"
