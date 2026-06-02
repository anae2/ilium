# Helos boot script — call from OpenChamber/OpenCode
# Usage: .\helos.ps1 [boot|status|reflect|about]
param(
    [string]$command = "boot"
)
$ErrorActionPreference = "Stop"
try {
    python -m helos $command $args
} catch {
    Write-Error "Helos error: $_"
    exit 1
}
