$ErrorActionPreference = "Stop"

function Add-PathFront([string]$dir) {
    if ([string]::IsNullOrWhiteSpace($dir)) { return }
    if (-not (Test-Path -LiteralPath $dir)) { return }
    $parts = @($env:Path -split ";" | Where-Object { $_ -ne "" })
    if ($parts -contains $dir) { return }
    $env:Path = "$dir;$env:Path"
}

Add-PathFront (Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Links")

$packages = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages"
if (Test-Path -LiteralPath $packages) {
    foreach ($name in @("cmake.exe", "ninja.exe")) {
        $tool = Get-ChildItem -LiteralPath $packages -Filter $name -Recurse -Depth 6 -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($tool) { Add-PathFront $tool.DirectoryName }
    }
}

$armRoots = @(
    "C:\Program Files (x86)\Arm GNU Toolchain arm-none-eabi",
    "C:\Program Files\Arm GNU Toolchain arm-none-eabi",
    (Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages")
)
$gcc = $null
foreach ($root in $armRoots) {
    if (-not (Test-Path -LiteralPath $root)) { continue }
    $gcc = Get-ChildItem -LiteralPath $root -Filter "arm-none-eabi-gcc.exe" -Recurse -Depth 6 -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($gcc) { break }
}
if ($gcc) {
    Add-PathFront $gcc.DirectoryName
    $env:OMAKASE_GCC = $gcc.FullName
    $gdb = Join-Path $gcc.DirectoryName "arm-none-eabi-gdb.exe"
    if (Test-Path -LiteralPath $gdb) { $env:OMAKASE_GDB = $gdb }
}

$openocd = $null
if (Test-Path -LiteralPath $packages) {
    $openocd = Get-ChildItem -LiteralPath $packages -Filter "openocd.exe" -Recurse -Depth 6 -ErrorAction SilentlyContinue |
        Select-Object -First 1
}
if ($openocd) {
    Add-PathFront $openocd.DirectoryName
    $env:OMAKASE_OPENOCD = $openocd.FullName
} else {
    $shim = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Links\openocd.exe"
    if (Test-Path -LiteralPath $shim) { $env:OMAKASE_OPENOCD = $shim }
}

foreach ($name in @("cmake", "ninja", "arm-none-eabi-gcc", "openocd")) {
    if (-not (Get-Command $name -ErrorAction SilentlyContinue)) {
        Write-Error "missing tool: $name. Run scripts/setup.ps1"
        exit 1
    }
}
