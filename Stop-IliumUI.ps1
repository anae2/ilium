# Stop Ilium UI Protocol
# Stops both Event Bus and Frontend dev server

Write-Host "Stopping Ilium UI processes..."

# Stop Event Bus (node server.js in event-bus directory)
Get-Process -Name node -ErrorAction SilentlyContinue | Where-Object {
    $_.Path -like "*src\\event-bus*server.js*" -or 
    $_.Path -like "*src\\event-bus\\*" -and $_.MainWindowTitle -like "*node*"
} | Stop-Process -Force -ErrorAction SilentlyContinue

# Stop Frontend (npm start in frontend directory)
Get-Process -Name node -ErrorAction SilentlyContinue | Where-Object {
    $_.Path -like "*frontend*" -and 
    ($_.Path -like "*npm*" -or $_.Path -like "*node*" -and $_.MainWindowTitle -like "*webpack*" -or $_.MainWindowTitle -like "*node*") 
} | Stop-Process -Force -ErrorAction SilentlyContinue

Write-Host "Ilium UI processes stopped."

