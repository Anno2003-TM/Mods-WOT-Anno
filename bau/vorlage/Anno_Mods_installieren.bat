@echo off
rem Anno Mods (Hitzone-Skins Erweiterung + Anpassen-Suche + Replay-Aufraeumer)
rem Normal: "Anno Mods.exe" starten. Diese Bat ist die Notloesung (oeffnet dasselbe Fenster).
rem Altes Konsolen-Menue: Anno_Mods_installieren.bat konsole
if not exist "%~dp0dateien\installer.ps1" (
  echo Bitte die Zip zuerst komplett entpacken ^(Rechtsklick ^> Alle extrahieren^) und dann diese Datei im entpackten Ordner starten.
  pause
  exit /b 1
)
if /i "%~1"=="konsole" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0dateien\installer.ps1"
  exit /b
)
if not "%~1"=="" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0dateien\installer.ps1" %*
  exit /b
)
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0dateien\gui.ps1"
