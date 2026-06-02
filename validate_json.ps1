$files = @(
    'C:\Ilium\helos\opencode.json',
    'C:\Users\Illum\.config\opencode\opencode.jsonc'
)
foreach ($f in $files) {
    Write-Host "Checking: $f"
    try {
        $null = Get-Content $f -Raw | ConvertFrom-Json
        Write-Host "  VALID"
    } catch {
        Write-Host "  ERROR: $($_.Exception.Message)"
    }
}
