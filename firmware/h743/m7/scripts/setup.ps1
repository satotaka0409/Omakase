$ErrorActionPreference = "Stop"

$packages = @(
    @{ Id = "Kitware.CMake"; Command = "cmake" },
    @{ Id = "Ninja-build.Ninja"; Command = "ninja" },
    @{ Id = "xpack-dev-tools.openocd-xpack"; Command = "openocd" },
    @{ Id = "Arm.ArmGnuToolchain"; Command = "arm-none-eabi-gcc" }
)

function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$user;$machine"
    $links = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Links"
    if (Test-Path $links) { $env:Path = "$links;$env:Path" }
}

Refresh-Path
foreach ($package in $packages) {
    if (Get-Command $package.Command -ErrorAction SilentlyContinue) {
        Write-Output "ok $($package.Command)"
        continue
    }
    Write-Output "install $($package.Id)"
    winget install --id $package.Id -e --accept-package-agreements --accept-source-agreements --disable-interactivity --scope user
    if ($LASTEXITCODE -ne 0) {
        winget install --id $package.Id -e --accept-package-agreements --accept-source-agreements --disable-interactivity
    }
    Refresh-Path
}

. "$PSScriptRoot\env.ps1"

function Set-JsonValue([string]$path, [string]$key, [string]$value) {
    $escaped = $value.Replace("\", "\\")
    $raw = [System.IO.File]::ReadAllText($path)
    $pattern = '"' + [regex]::Escape($key) + '"\s*:\s*"[^"]*"'
    $replacement = '"' + $key + '": "' + $escaped + '"'
    $updated = [regex]::Replace($raw, $pattern, $replacement)
    if ($updated -eq $raw) {
        throw "json key not found: $key in $path"
    }
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [System.IO.File]::WriteAllText($path, $updated, $utf8)
}

$root = Split-Path $PSScriptRoot -Parent
$launch = Join-Path $root ".vscode\launch.json"
$folderSettings = Join-Path $root ".vscode\settings.json"
$workspace = "C:\proj\Omakase\Omakase-dev.code-workspace"

if ($env:OMAKASE_GDB) {
    Set-JsonValue $launch "gdbPath" $env:OMAKASE_GDB
    Set-JsonValue $folderSettings "cortex-debug.gdbPath" $env:OMAKASE_GDB
    Set-JsonValue $workspace "cortex-debug.gdbPath" $env:OMAKASE_GDB
}
if ($env:OMAKASE_OPENOCD) {
    Set-JsonValue $launch "serverpath" $env:OMAKASE_OPENOCD
    Set-JsonValue $folderSettings "cortex-debug.openocdPath" $env:OMAKASE_OPENOCD
    Set-JsonValue $workspace "cortex-debug.openocdPath" $env:OMAKASE_OPENOCD
}

Write-Output "gcc $($env:OMAKASE_GCC)"
Write-Output "gdb $($env:OMAKASE_GDB)"
Write-Output "openocd $($env:OMAKASE_OPENOCD)"
arm-none-eabi-gcc --version | Select-Object -First 1
openocd --version 2>&1 | Select-Object -First 1
