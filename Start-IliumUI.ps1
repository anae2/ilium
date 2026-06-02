# Start Ilium UI Protocol
# Starts both Event Bus and Frontend dev server

# Start Event Bus (port 3001)
Write-Host "Starting Event Bus on port 3001..."
Start-Process -FilePath "node" -ArgumentList "server.js" -WorkingDirectory "C:\Ilium\src\event-bus" -WindowStyle Hidden

# Start Frontend (port 3000)
Write-Host "Starting Frontend on port 3000..."
Start-Process -FilePath "npm" -ArgumentList "start" -WorkingDirectory "C:\Ilium\frontend" -WindowStyle Hidden

Write-Host "Ilium UI started. Event Bus: http://localhost:3001, Frontend: http://localhost:3000"

