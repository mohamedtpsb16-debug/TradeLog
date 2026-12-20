@echo off
cd /d "%~dp0"
echo Activation du demarrage automatique du connecteur TradeLog avec Windows...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\TradeLog connecteur MT5.lnk'); $s.TargetPath='wscript.exe'; $s.Arguments='\"%~dp0demarrage-auto.vbs\"'; $s.WorkingDirectory='%~dp0'; $s.Description='Connecteur TradeLog (lecture seule)'; $s.Save()"
echo.
echo Lancement immediat en arriere-plan...
wscript.exe "%~dp0demarrage-auto.vbs"
echo.
echo C'est fait : le connecteur demarrera tout seul a chaque ouverture de session Windows.
echo Pour le desactiver : desactiver-demarrage-auto.bat
pause
