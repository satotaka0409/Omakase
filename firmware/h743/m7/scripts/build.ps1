$ErrorActionPreference = "Stop"
. "$PSScriptRoot\env.ps1"
Set-Location (Split-Path $PSScriptRoot -Parent)
cmake --preset debug
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
cmake --build --preset debug
exit $LASTEXITCODE
