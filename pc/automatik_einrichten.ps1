# Anno Automatik einrichten / entfernen (liegt in hitzone_update neben daten_hochladen.py)
#   powershell -ExecutionPolicy Bypass -File automatik_einrichten.ps1            einrichten + erster Upload
#   powershell -ExecutionPolicy Bypass -File automatik_einrichten.ps1 entfernen  Aufgabe wieder loeschen
param([string]$Aktion = 'einrichten')
$ErrorActionPreference = 'Stop'
$HERE = Split-Path -Parent $MyInvocation.MyCommand.Path
$WOT = Split-Path -Parent $HERE
$NAME = 'Anno Automatik'
function Say($t) { Write-Host $t }
function Ok($t) { Write-Host ('  OK  ' + $t) -ForegroundColor Green }
function Bad($t) { Write-Host ('  !!  ' + $t) -ForegroundColor Red }

if ($Aktion -eq 'entfernen') {
  if (Get-ScheduledTask -TaskName $NAME -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $NAME -Confirm:$false; Ok 'Aufgabe "Anno Automatik" entfernt.'
  } else { Ok 'Aufgabe "Anno Automatik" gab es nicht.' }
  exit 0
}

Say 'Anno Automatik einrichten'
Say '  Laedt nach einem WoT-Patch oder neuem ProTanki-Pack die Spieldaten ins private GitHub-Lager.'
Say '  Gebaut wird dann auf GitHub, installiert wird mit "Anno Mods Tobi" wie bei allen anderen.'
Say ''

# 1) Python finden (pythonw = ohne Fenster)
$py = $null
foreach ($c in @('python', 'py')) {
  if (Get-Command $c -ErrorAction SilentlyContinue) {
    try { $py = (& $c -c 'import sys; print(sys.executable)' 2>$null | Select-Object -First 1).Trim() } catch {}
    if ($py) { break }
  }
}
if (-not $py -or -not (Test-Path -LiteralPath $py)) { Bad 'Python nicht gefunden.'; exit 1 }
$pyw = Join-Path (Split-Path -Parent $py) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $pyw)) { $pyw = $py }
Ok ('Python: ' + $py)

# 2) Token
$tok = Join-Path $HERE 'github_token.txt'
if (-not (Test-Path -LiteralPath $tok)) { Bad 'github_token.txt fehlt neben daten_hochladen.py.'; exit 1 }
Ok 'github_token.txt da (muss auch fuer Mods-WOT-Anno-Daten "Contents: Read and write" duerfen).'

# 3) "Anno Mods Tobi" soll sich von GitHub aktualisieren wie bei allen anderen
$lok = Join-Path $WOT 'mod_patch\Anno Mods Tobi\lokal.txt'
if (Test-Path -LiteralPath $lok) {
  Rename-Item -LiteralPath $lok -NewName 'lokal.txt.aus' -Force
  Ok '"Anno Mods Tobi" holt sich ab jetzt neue Versionen von GitHub.'
}

# 4) Aufgabe: stuendlich + 10 Min. nach der Anmeldung, still im Hintergrund
$script = Join-Path $HERE 'daten_hochladen.py'
$act = New-ScheduledTaskAction -Execute $pyw -Argument ('"' + $script + '" --auto') -WorkingDirectory $HERE
$t1 = New-ScheduledTaskTrigger -Once -At ((Get-Date).AddMinutes(5)) -RepetitionInterval (New-TimeSpan -Hours 1)
$t2 = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$t2.Delay = 'PT10M'
$set = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries `
  -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 6)
$pri = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $NAME -Action $act -Trigger @($t1, $t2) -Settings $set -Principal $pri `
  -Description 'Anno Mods: neue WoT-Spieldaten/ProTanki-Pack nach GitHub hochladen (daten_hochladen.py)' -Force | Out-Null
Ok 'Aufgabe "Anno Automatik" eingerichtet (stuendlich und nach dem Anmelden, unsichtbar).'
Say ''

# 5) erster Upload sichtbar (dauert beim ersten Mal lange: ca. 2-3 GB)
$a = Read-Host 'Ersten Upload jetzt starten? Dauert beim ersten Mal lange (ca. 2-3 GB). [J/n]'
if ($a -notmatch '^[nN]') {
  & $py -u $script --immer
  if ($LASTEXITCODE -eq 3) { Ok ('Der Upload laeuft schon im Hintergrund, Fortschritt: ' + (Join-Path $HERE 'automatik_log.txt')) }
  elseif ($LASTEXITCODE -eq 0) { Ok 'Erster Upload fertig. GitHub baut jetzt (Actions-Seite im Repo Mods-WOT-Anno).' }
  else { Bad ('Upload ging nicht, siehe ' + (Join-Path $HERE 'automatik_log.txt')) }
}
