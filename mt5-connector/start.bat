@echo off
cd /d "%~dp0"
echo Recherche d'une mise a jour du connecteur TradeLog...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 15 -Uri 'https://raw.githubusercontent.com/mohamedtpsb16-debug/TradeLog/main/mt5-connector/connector.py' -OutFile 'connector.new.py'; if ((Get-Item 'connector.new.py').Length -gt 2000) { Move-Item -Force 'connector.new.py' 'connector.py'; Write-Host 'Connecteur a jour.' } else { Remove-Item 'connector.new.py' } } catch { Write-Host 'Pas de mise a jour (hors ligne) : version locale utilisee.' }"
py connector.py
pause
