@echo off
echo Desactivation du demarrage automatique du connecteur TradeLog...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Remove-Item -ErrorAction SilentlyContinue ([Environment]::GetFolderPath('Startup')+'\TradeLog connecteur MT5.lnk')"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*connector.py*' } | Invoke-CimMethod -MethodName Terminate | Out-Null"
echo Fait. Le connecteur est arrete et ne demarrera plus avec Windows.
pause
