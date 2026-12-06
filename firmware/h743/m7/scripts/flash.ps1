$ErrorActionPreference = "Stop"
. "$PSScriptRoot\env.ps1"
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path "build\h743_m7.elf")) {
    cmake --preset debug
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    cmake --build --preset debug
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
& $env:OMAKASE_OPENOCD -f "openocd\stm32h743_stlink_v2.cfg" -c "program build/h743_m7.elf verify reset exit"
exit $LASTEXITCODE
