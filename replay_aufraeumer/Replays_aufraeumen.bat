@echo off
rem Replay-Aufraeumer von Anno: erst Probelauf, dann Frage J/N. Nichts wird geloescht.
cd /d "%~dp0"
python replay_aufraeumer.py %*
if errorlevel 9009 py replay_aufraeumer.py %*
echo.
pause
