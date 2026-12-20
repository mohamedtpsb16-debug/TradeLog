@echo off
cd /d "%~dp0"
echo Recherche d'une mise a jour du connecteur TradeLog...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mise-a-jour.ps1"
echo.
echo Ouverture de TradeLog et jumelage automatique...
py connector.py
pause
