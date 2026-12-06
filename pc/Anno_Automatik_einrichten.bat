@echo off
rem Anno Automatik einrichten.  "Anno_Automatik_einrichten.bat entfernen" = wieder abschalten
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0automatik_einrichten.ps1" %1
pause
