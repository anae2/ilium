$source = "C:\Users\Illum\miniconda3"
$dest = "C:\Ilium\Helos-Shared\InstalledPrograms\miniconda3"

Write-Host "Copying miniconda3 (4.27 GB)..."
Write-Host "Source: $source"
Write-Host "Dest:   $dest"
Write-Host ""

# Use robocopy for large directory
$args = @("`"$source`"", "`"$dest`"", "/E", "/COPY:DAT", "/R:3", "/W:5", "/NP", "/NFL", "/NDL", "/MT:4")
$excludeDirs = @("pkgs")  # pkgs is cache, can be excluded to save time/space
foreach ($ex in $excludeDirs) { $args += "/XD"; $args += $ex }

$proc = Start-Process -FilePath "robocopy" -ArgumentList $args -Wait -PassThru -NoNewWindow
Write-Host ""
Write-Host "Robocopy exit code: $($proc.ExitCode)"

# Verify key files
$checks = @(
    "python.exe",
    "Scripts\hermes.exe",
    "Scripts\conda.exe",
    "Lib\site-packages\hermes_cli\__init__.py"
)
foreach ($c in $checks) {
    $p = Join-Path $dest $c
    if (Test-Path $p) { Write-Host "OK: $c" } else { Write-Host "MISSING: $c" }
}
