# Run this script as Administrator to allow Flask through Windows Firewall
# Right-click -> Run with PowerShell (as Administrator)

Write-Host "Opening firewall port 5000 for Flask..." -ForegroundColor Green

New-NetFirewallRule -DisplayName "Flask App Port 5000" -Direction Inbound -LocalPort 5000 -Protocol TCP -Action Allow

Write-Host "Done! Port 5000 is now open." -ForegroundColor Green
Write-Host "You can now access the app from other devices on your network." -ForegroundColor Yellow
