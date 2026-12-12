# Anno Mods fuer World of Tanks - Installer (Hitzone-Skins Erweiterung + Anpassen-Suche + Replay-Aufraeumer + Minimap groesser)
# Installiert das ProTanki-Hitzone-Pack (laedt es selbst von hjundaj.com, falls keine Zip in Downloads liegt)
# und die Hitzone-Erweiterung fuer alle Panzer, die ProTanki nicht hat (+ optional hitzone.nostyle).
# Einfach nach jedem Aslain-Lauf oder WoT-Patch nochmal starten.
#
# Normalerweise startet man "Anno Mods.exe" (Fenster mit Haekchen, dateien\gui.ps1), das ruft dieses Skript auf.
# Aufruf ohne Parameter = Konsolen-Menue. Fuer Profis:
#   installer.ps1 -Aktion installieren|pruefen|entfernen|update|status [-Wot <Ordner>] [-Hitzone ja|nein] [-Anpassen ja|nein] [-Replays ja|nein] [-ReplayFaktor 1.25] [-Minimap ja|nein] [-MinimapFaktor 1.5] [-Elo ja|nein] [-Gunmarks ja|nein] [-Eigene ja|nein] [-KeinPause]
#   Gunmarks/Eigene gibt es nur in Tobis eigener Kopie (mod_patch\Anno Mods Tobi, Ordner privat\, vom Anno Updater gefuellt).
# Der Tarnungs-Entferner (hitzone.nostyle) gehoert fest zur Hitzone-Erweiterung (kein eigenes Haekchen mehr).
# -Gui: keine Rueckfragen (Fenster fragt vorher), Fortschritt als ##-Zeilen ins Log; -NurUpdate: nur neue Version holen.
param(
  [string]$Aktion = '',
  [string]$Wot = '',
  [string]$Hitzone = '',
  [string]$NoStyle = '',     # alt, wird ignoriert (nostyle kommt immer mit Hitzone)
  [string]$Anpassen = '',
  [string]$Replays = '',
  [string]$Minimap = '',
  [string]$MinimapFaktor = '',
  [string]$ReplayFaktor = '',   # Replay-Aufraeumer: behalten ab Faktor x eigene HP (Schaden und Aufklaerung)
  [string]$Elo = '',        # ELO-Rechner (CalculationElo-Original von wgmods + unser Zusatz)
  [string]$Gunmarks = '',    # nur in Tobis eigener Kopie (Ordner privat\)
  [string]$Eigene = '',      # nur in Tobis eigener Kopie (Ordner privat\)
  [switch]$KeinPause,
  [switch]$OhneUpdate,
  [switch]$Gui,
  [switch]$NurUpdate,
  [string]$LogDatei = ''
)
if ($Gui) { $KeinPause = $true }

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem

$DATA = Split-Path -Parent $MyInvocation.MyCommand.Path      # ...\dateien
$ROOT = Split-Path -Parent $DATA                              # Installer-Ordner
$SETF = Join-Path $ROOT 'hitzone_einstellungen.txt'
$LOGF = Join-Path $ROOT 'hitzone_installer_log.txt'
if ($LogDatei) { $LOGF = $LogDatei }
$SRC_FRIENDS = Join-Path $DATA 'zz_hitzone_friends.wotmod'
$SRC_NOSTYLE = Join-Path $DATA 'hitzone.nostyle_1.1.0.wotmod'
$SRC_T832    = Join-Path $DATA 't832'
$SRC_ANNO    = Get-ChildItem -LiteralPath $DATA -Filter 'anno.c11n_search_*.wotmod' -File -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
$SRC_REPL    = Get-ChildItem -LiteralPath $DATA -Filter 'anno.replays_*.wotmod' -File -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
$SRC_MM      = Get-ChildItem -LiteralPath $DATA -Filter 'anno.minimap_*.wotmod' -File -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
$SRC_ELO     = Get-ChildItem -LiteralPath $DATA -Filter 'anno.elo_zusatz_*.wotmod' -File -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
$ELO_WGMODS  = 7415   # CalculationElo von _Under_Pressure_ - wird nicht mitgeliefert, sondern beim Installieren von wgmods.net geladen
$SRC_RA_DIR  = Join-Path $DATA 'replay_aufraeumer'
# Private Mods (nur in Tobis eigener Kopie, nie in der Anno-Mods-Zip)
$PRIV        = Join-Path $ROOT 'privat'
$SRC_GM      = Get-ChildItem -LiteralPath (Join-Path $PRIV 'gunmarks') -Filter 'app.gunmarks.*.wotmod' -File -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
$SRC_GF      = Get-ChildItem -LiteralPath (Join-Path $PRIV 'gunmarks') -Filter 'net.openwg.gameface_*.wotmod' -File -ErrorAction SilentlyContinue | Select-Object -First 1
$SRC_EIG     = @(Get-ChildItem -LiteralPath (Join-Path $PRIV 'eigene') -Filter '*.wotmod' -File -ErrorAction SilentlyContinue)
$IS_PRIV     = $false   # private Karten (Gunmarks/Eigene) seit 06.12. abgeschafft: Gunmarks kommt aus Aslain, ELO ist fuer alle.
                       # Ein alter privat\-Ordner wird ignoriert, damit nichts (z.B. Aslains Gunmarks) als 'abgewaehlt' entfernt wird.
$N_FRIENDS = 'zz_hitzone_friends.wotmod'
$N_T832    = 'zz_hitzone_t832.wotmod'
$N_NOSTYLE = 'hitzone.nostyle_1.1.0.wotmod'
$NOSTYLE_PYC = 'res/scripts/client/gui/mods/mod_hitzone_nostyle.pyc'
$SKINPFX = 'res/vehicles/tv.protanki.skinner/'
$GH_REPO  = 'Anno2003-TM/Mods-WOT-Anno'
$GH_ASSET = 'Anno_Mods_WoT.zip'
$VERF     = Join-Path $DATA 'version.txt'
# T-832 = T32-Reskin mit gleicher Texturaufteilung: Ziel <- Quelle
$T832_MAP = [ordered]@{
  'res/vehicles/tv.protanki.skinner/american/A158_T832/T832_hull_01_AM.dds'   = 'res/vehicles/tv.protanki.skinner/american/A12_T32/T32_hull_01_AM.dds'
  'res/vehicles/tv.protanki.skinner/american/A158_T832/T832_turret_01_AM.dds' = 'res/vehicles/tv.protanki.skinner/american/A12_T32/T32_turret_02_AM.dds'
}

try { Set-Content -LiteralPath $LOGF -Value ("Anno-Mods-Installer " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -Encoding UTF8 } catch {}
function Say([string]$t, [string]$c = 'Gray') {
  Write-Host $t -ForegroundColor $c
  try { Add-Content -LiteralPath $LOGF -Value $t -Encoding UTF8 } catch {}
}
function Ok([string]$t)   { Say ("  OK      " + $t) 'Green' }
function Warn([string]$t) { Say ("  ACHTUNG " + $t) 'Yellow' }
function Bad([string]$t)  { Say ("  FEHLER  " + $t) 'Red' }
function Done([int]$code) {
  if ($Gui) { Emit ('##ENDE ' + $code) }
  if (-not $KeinPause) { Write-Host ''; Read-Host 'Enter zum Schliessen' | Out-Null }
  exit $code
}
# Maschinenlesbare Zeilen fuer das Fenster (gui.ps1 liest das Log mit), in der Konsole unsichtbar
function Emit([string]$t) { if ($Gui) { try { Add-Content -LiteralPath $LOGF -Value $t -Encoding UTF8 } catch {} } }
function Prog([int]$pct, [string]$t = '') { Emit ('##P ' + $pct + ' ' + $t) }
# Datei herunterladen, mit Fortschritt fuers Fenster
function Get-Download([string]$url, [string]$ziel, [string]$ua, [string]$was) {
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  $req = [Net.HttpWebRequest]::Create($url)
  $req.UserAgent = $ua; $req.AllowAutoRedirect = $true; $req.Timeout = 30000; $req.ReadWriteTimeout = 60000
  $resp = $req.GetResponse()
  try {
    $len = $resp.ContentLength
    $in = $resp.GetResponseStream()
    $out = [IO.File]::Create($ziel)
    try {
      $buf = New-Object byte[] 262144; $sum = 0L; $last = -1
      while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
        $out.Write($buf, 0, $n); $sum += $n
        if ($len -gt 0) {
          $pct = [int](100L * $sum / $len)
          if ($pct -ne $last) { $last = $pct; Prog $pct ($was + ': ' + [math]::Round($sum / 1MB) + ' von ' + [math]::Round($len / 1MB) + ' MB') }
        }
      }
    } finally { $out.Close(); $in.Close() }
  } finally { $resp.Close() }
}

# ---------- kleiner ZIP-Schreiber: unkomprimiert (Methode 0), wie WoT es fuer .wotmod braucht ----------
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
public static class HzZip {
  static uint[] table;
  static uint Crc(byte[] d) {
    if (table == null) {
      table = new uint[256];
      for (uint i = 0; i < 256; i++) {
        uint c = i;
        for (int k = 0; k < 8; k++) c = ((c & 1) != 0) ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
        table[i] = c;
      }
    }
    uint r = 0xFFFFFFFFu;
    for (int i = 0; i < d.Length; i++) r = table[(r ^ d[i]) & 0xFF] ^ (r >> 8);
    return r ^ 0xFFFFFFFFu;
  }
  public static void Write(string path, string[] names, byte[][] data) {
    List<string> all = new List<string>();
    List<byte[]> dat = new List<byte[]>();
    HashSet<string> dirs = new HashSet<string>();
    for (int i = 0; i < names.Length; i++) {
      string n = names[i].Replace('\\', '/');
      string[] p = n.Split('/');
      string acc = "";
      for (int j = 0; j < p.Length - 1; j++) {
        acc += p[j] + "/";
        if (dirs.Add(acc)) { all.Add(acc); dat.Add(new byte[0]); }
      }
      all.Add(n); dat.Add(data[i]);
    }
    ushort dtime = 0;
    ushort ddate = (ushort)(((2026 - 1980) << 9) | (1 << 5) | 1);
    List<long> offs = new List<long>();
    List<uint> crcs = new List<uint>();
    using (FileStream fs = new FileStream(path, FileMode.Create, FileAccess.Write))
    using (BinaryWriter w = new BinaryWriter(fs)) {
      for (int i = 0; i < all.Count; i++) {
        byte[] nb = Encoding.UTF8.GetBytes(all[i]);
        byte[] d = dat[i];
        uint crc = Crc(d);
        offs.Add(fs.Position); crcs.Add(crc);
        w.Write((uint)0x04034b50); w.Write((ushort)10); w.Write((ushort)0); w.Write((ushort)0);
        w.Write(dtime); w.Write(ddate); w.Write(crc); w.Write((uint)d.Length); w.Write((uint)d.Length);
        w.Write((ushort)nb.Length); w.Write((ushort)0); w.Write(nb); w.Write(d);
      }
      long cd = fs.Position;
      for (int i = 0; i < all.Count; i++) {
        byte[] nb = Encoding.UTF8.GetBytes(all[i]);
        bool isDir = all[i].EndsWith("/");
        w.Write((uint)0x02014b50); w.Write((ushort)20); w.Write((ushort)10); w.Write((ushort)0); w.Write((ushort)0);
        w.Write(dtime); w.Write(ddate); w.Write(crcs[i]); w.Write((uint)dat[i].Length); w.Write((uint)dat[i].Length);
        w.Write((ushort)nb.Length); w.Write((ushort)0); w.Write((ushort)0); w.Write((ushort)0); w.Write((ushort)0);
        w.Write((uint)(isDir ? 0x10 : 0)); w.Write((uint)offs[i]); w.Write(nb);
      }
      long cdEnd = fs.Position;
      w.Write((uint)0x06054b50); w.Write((ushort)0); w.Write((ushort)0);
      w.Write((ushort)all.Count); w.Write((ushort)all.Count);
      w.Write((uint)(cdEnd - cd)); w.Write((uint)cd); w.Write((ushort)0);
    }
  }
}
'@

# ---------- Hilfsfunktionen ----------
function Read-Settings {
  $h = @{}
  if (Test-Path -LiteralPath $SETF) {
    foreach ($l in Get-Content -LiteralPath $SETF) { if ($l -match '^\s*([^=#]+?)\s*=\s*(.*)$') { $h[$Matches[1]] = $Matches[2].Trim() } }
  }
  return $h
}
function Save-Settings($h) {
  try { $h.GetEnumerator() | Sort-Object Name | ForEach-Object { "$($_.Name)=$($_.Value)" } | Set-Content -LiteralPath $SETF -Encoding UTF8 } catch {}
}
function Is-WotDir([string]$p) {
  if (-not $p) { return $false }
  return (Test-Path -LiteralPath (Join-Path $p 'paths.xml')) -and (Test-Path -LiteralPath (Join-Path $p 'mods'))
}
function Find-WotDirs {
  $c = New-Object System.Collections.Generic.List[string]
  # 1) Installer liegt im WoT-Ordner (oder einem Unterordner davon)
  foreach ($p in @($ROOT, (Split-Path -Parent $ROOT))) { if ($p) { $c.Add($p) } }
  # 2) Wargaming Game Center merkt sich die Spielordner
  foreach ($f in @("$env:APPDATA\Wargaming.net\GameCenter\preferences.xml", "$env:ProgramData\Wargaming.net\GameCenter\preferences.xml")) {
    if (Test-Path -LiteralPath $f) {
      try { foreach ($m in [regex]::Matches((Get-Content -LiteralPath $f -Raw), '<working_dir>\s*([^<]+?)\s*</working_dir>')) { $c.Add($m.Groups[1].Value) } } catch {}
    }
  }
  # 3) uebliche Orte auf allen Laufwerken
  $drives = Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue | ForEach-Object { $_.Root }
  foreach ($d in $drives) {
    foreach ($sub in @('Games\World_of_Tanks_EU', 'World_of_Tanks_EU', 'Wargaming.net\World_of_Tanks_EU', 'Program Files (x86)\World_of_Tanks_EU',
                       'Program Files\World_of_Tanks_EU', 'World of tanks\World_of_Tanks_EU', 'Spiele\World_of_Tanks_EU', 'Games\World_of_Tanks',
                       'World_of_Tanks', 'Games\World_of_Tanks_NA', 'World_of_Tanks_NA')) {
      $c.Add((Join-Path $d $sub))
    }
  }
  $seen = @{}; $out = @()
  foreach ($p in $c) {
    try { $full = [IO.Path]::GetFullPath($p.Trim('"').TrimEnd('\')) } catch { continue }
    if ($seen.ContainsKey($full.ToLower())) { continue }
    $seen[$full.ToLower()] = 1
    if (Is-WotDir $full) { $out += $full }
  }
  return ,$out
}
function Get-ModsDir([string]$wot) {
  # Den Ordner nehmen, den das Spiel wirklich laedt (paths.xml), nicht die hoechste Versionsnummer:
  # vor einem Patch liegt oft schon ein Ordner fuer die naechste Version da.
  try {
    $txt = Get-Content -LiteralPath (Join-Path $wot 'paths.xml') -Raw
    $m = [regex]::Match($txt, '<Path[^>]*\*\.wotmod[^>]*>\s*\./mods/([^<\s]+)\s*</Path>')
    if ($m.Success) {
      $d = Join-Path (Join-Path $wot 'mods') ($m.Groups[1].Value -replace '/', '\')
      if (-not (Test-Path -LiteralPath $d)) { New-Item -ItemType Directory -Path $d | Out-Null }
      return $d
    }
  } catch {}
  $v = Get-ChildItem -LiteralPath (Join-Path $wot 'mods') -Directory | Where-Object { $_.Name -match '^\d+(\.\d+)+$' } |
       Sort-Object { [version]$_.Name } | Select-Object -Last 1
  if ($v) { return $v.FullName }
  return $null
}
function Open-Zip([string]$p) { try { return [IO.Compression.ZipFile]::OpenRead($p) } catch { return $null } }
function Entry-Bytes($e) {
  $s = $e.Open(); $ms = New-Object IO.MemoryStream
  try { $s.CopyTo($ms) } finally { $s.Close() }
  return ,$ms.ToArray()
}
function Same-File([string]$a, [string]$b) {
  if (-not (Test-Path -LiteralPath $a) -or -not (Test-Path -LiteralPath $b)) { return $false }
  $x = Get-Item -LiteralPath $a; $y = Get-Item -LiteralPath $b
  return ($x.Length -eq $y.Length) -and ([math]::Abs(($x.LastWriteTimeUtc - $y.LastWriteTimeUtc).TotalSeconds) -lt 3)
}
function Rel([string]$p) { if ($p.StartsWith($script:WOTDIR)) { return $p.Substring($script:WOTDIR.Length).TrimStart('\') } return $p }

# Alte Emets-Hitzone-Skins (Aslain bis 2.4.2.0) und deren Lader wegraeumen: nur noch ProTanki.
# Wird nach <WoT>\hitzone_backup\<Datum>\ verschoben, nichts geloescht.
function Move-Emets([string]$bak) {
  $n = 0
  $reste = @()
  if (Test-Path -LiteralPath $SK) { $reste += @(Get-ChildItem -LiteralPath $SK -File -Filter '*.wotmod' | Where-Object { $_.Name -notlike 'zz_hitzone*' -and $_.Name -notlike 'hitzone.nostyle*' }) }
  $reste += @(Get-ChildItem -LiteralPath $MODS -Recurse -File -Filter 'tv.protanki.skinner*.wotmod' -ErrorAction SilentlyContinue)
  foreach ($f in $reste) {
    if (-not $f) { continue }
    $dst = Join-Path $bak (Rel $f.FullName)
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
    Move-Item -LiteralPath $f.FullName -Destination $dst -Force; $n++
  }
  if ($n) { Ok ("alte Emets-Skins weggeraeumt (" + $n + " Dateien) -> " + (Rel $bak)) }
}

function Find-Extra([string]$mods, [string[]]$targets) {
  $t = @{}; foreach ($x in $targets) { $t[$x.ToLower()] = 1 }
  $out = @()
  foreach ($f in Get-ChildItem -LiteralPath $mods -Recurse -File -Filter '*.wotmod' -ErrorAction SilentlyContinue) {
    if ($t.ContainsKey($f.FullName.ToLower())) { continue }
    $n = $f.Name.ToLower()
    $own = ($n -like 'zz_hitzone_friends*') -or ($n -like 'zz_hitzone_t832*') -or ($n -like 'hitzone.nostyle*')
    $hit = $own -or ($n -like 'zz_hitzone*')
    if (-not $hit) {
      $z = Open-Zip $f.FullName
      if ($z) { try { foreach ($e in $z.Entries) { if ($e.FullName -eq $NOSTYLE_PYC) { $hit = $true; break } } } finally { $z.Dispose() } }
    }
    if ($hit) { $out += [pscustomobject]@{ Path = $f.FullName; Own = $own } }
  }
  return ,$out
}

# Dateien, die in einem unserer Pakete UND in einem anderen Paket stecken (fuehrt zu Konflikten im Log)
function Find-Conflicts([string]$mods, [string[]]$ours) {
  $mine = @{}
  foreach ($p in $ours) {
    if (-not (Test-Path -LiteralPath $p)) { continue }
    $z = Open-Zip $p; if (-not $z) { continue }
    try { foreach ($e in $z.Entries) { if ($e.FullName -notlike '*/') { $mine[$e.FullName.ToLower()] = 1 } } } finally { $z.Dispose() }
  }
  $o = @{}; foreach ($x in $ours) { $o[$x.ToLower()] = 1 }
  $hits = @{}; $n = 0
  foreach ($f in Get-ChildItem -LiteralPath $mods -Recurse -File -Filter '*.wotmod' -ErrorAction SilentlyContinue) {
    if ($o.ContainsKey($f.FullName.ToLower())) { continue }
    $z = Open-Zip $f.FullName; if (-not $z) { continue }
    try {
      foreach ($e in $z.Entries) {
        $k = $e.FullName.ToLower()
        if ($k -like '*/' ) { continue }
        if ($mine.ContainsKey($k)) {
          $n++
          $parts = $e.FullName.Split('/')
          if ($parts.Length -gt 5) { $hits[$parts[4]] = $f.Name }
        }
      }
    } finally { $z.Dispose() }
  }
  return @{ Count = $n; Tanks = $hits }
}

function Wait-WotClosed {
  if ($Gui -and (Get-Process -Name 'WorldOfTanks' -ErrorAction SilentlyContinue)) { Bad 'World of Tanks laeuft noch. Bitte WoT schliessen und nochmal versuchen.'; Done 1 }
  while (Get-Process -Name 'WorldOfTanks' -ErrorAction SilentlyContinue) {
    Warn 'World of Tanks laeuft noch. Bitte WoT schliessen (Hangar beenden), dann Enter druecken.'
    Read-Host | Out-Null
  }
}

# ---------- ProTanki-Hitzone-Pack (Grund-Skins) ----------
# "Hit Zones by ProTanki" von hjundaj.com: Lader mods\<ver>\skinner.wotmod + Skins in res_mods\<ver>\skins\standard.
# Unsere Erweiterung kommt dann als Ordner daneben (jeder mit anno_hitzone.txt, daran erkennen wir unsere).
$PTURL = 'https://hjundaj.com/hit-zones-zoom-effect-protanki/'
$MARK = 'anno_hitzone.txt'
$T832_STD = [ordered]@{ 'T832_hull_01_AM.dds' = 'T32_hull_01_AM.dds'; 'T832_turret_01_AM.dds' = 'T32_turret_02_AM.dds' }
function Std-Dir { return (Join-Path $script:WOTDIR ('res_mods\' + (Split-Path -Leaf $MODS) + '\skins\standard')) }
function Has-ProTanki { return ((Test-Path -LiteralPath (Join-Path $MODS 'skinner.wotmod')) -and (Test-Path -LiteralPath (Std-Dir))) }
function Find-ProTankiZip {
  $c = @()
  foreach ($d in @((Join-Path $env:USERPROFILE 'Downloads'), $ROOT, $DATA, (Join-Path (Split-Path -Parent $ROOT) 'protanki'))) {
    if ($d -and (Test-Path -LiteralPath $d)) { $c += @(Get-ChildItem -LiteralPath $d -Filter 'Hit_Zones_By_ProTanki*.zip' -File -ErrorAction SilentlyContinue) }
  }
  return ($c | Sort-Object LastWriteTime -Descending | Select-Object -First 1)
}
$PTZIPURL = 'https://hjundaj.com/files/skins/HitZonesByProTanki/Hit_Zones_By_ProTanki.zip'
# ProTanki-Zip selbst herunterladen (in den Downloads-Ordner). Gibt die Datei zurueck oder $null.
function Download-ProTanki {
  $dir = Join-Path $env:USERPROFILE 'Downloads'
  if (-not (Test-Path -LiteralPath $dir)) { $dir = $ROOT }
  $ziel = Join-Path $dir 'Hit_Zones_By_ProTanki.zip'
  Say ('  lade das ProTanki-Hitzone-Pack herunter (ca. 230 MB) von ' + $PTZIPURL + ' ...')
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    Get-Download $PTZIPURL ($ziel + '.part') 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)' 'ProTanki-Pack laden'
    $z = Open-Zip ($ziel + '.part')
    if (-not $z) { throw 'heruntergeladene Datei ist keine Zip' }
    $ok = [bool]($z.Entries | Where-Object { $_.FullName -like 'mods/*/skinner.wotmod' } | Select-Object -First 1)
    $z.Dispose()
    if (-not $ok) { throw 'in der Zip fehlt skinner.wotmod' }
    Move-Item -LiteralPath ($ziel + '.part') -Destination $ziel -Force
    Ok ('heruntergeladen: ' + $ziel)
    return (Get-Item -LiteralPath $ziel)
  } catch {
    Remove-Item -LiteralPath ($ziel + '.part') -Force -ErrorAction SilentlyContinue
    Warn ('Download ging nicht: ' + $_.Exception.Message)
    return $null
  }
}
function Same-Bytes([byte[]]$a, [byte[]]$b) { return [System.Linq.Enumerable]::SequenceEqual($a, $b) }
function Write-IfChanged([string]$ziel, [byte[]]$b) {
  if ((Test-Path -LiteralPath $ziel) -and (Same-Bytes ([IO.File]::ReadAllBytes($ziel)) $b)) { return $false }
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ziel) | Out-Null
  [IO.File]::WriteAllBytes($ziel, $b); return $true
}
function Rewrite-Model([byte[]]$b) {
  $enc = [Text.Encoding]::GetEncoding(28591)
  return ,$enc.GetBytes($enc.GetString($b).Replace('vehicles/tv.protanki.skinner/', 'skins/standard/'))
}
function Install-ProTanki($zipFile) {
  $std = Std-Dir
  New-Item -ItemType Directory -Force -Path $std | Out-Null
  $stamp = Join-Path $std 'protanki_version.txt'
  $sig = $zipFile.Name + ' ' + $zipFile.Length + ' ' + $zipFile.LastWriteTime.ToString('s')
  if ((Test-Path -LiteralPath (Join-Path $MODS 'skinner.wotmod')) -and (Test-Path -LiteralPath $stamp) -and ((Get-Content -LiteralPath $stamp -Raw).Trim() -eq $sig)) {
    Ok 'ProTanki-Hitzone-Pack ist schon installiert'; return
  }
  Say ('  installiere ProTanki-Hitzone-Pack aus ' + $zipFile.FullName + ' (ca. 19.000 Dateien, dauert ein paar Minuten) ...')
  $z = [IO.Compression.ZipFile]::OpenRead($zipFile.FullName)
  $zv = $null; $n = 0; $weg = @{}; $i = 0; $tot = [math]::Max(1, $z.Entries.Count)
  try {
    foreach ($e in $z.Entries) {
      $i++; if (($i % 400) -eq 0) { Prog ([int](100 * $i / $tot)) ('ProTanki-Pack entpacken: ' + $i + ' von ' + $tot + ' Dateien') }
      $m = [regex]::Match($e.FullName, '^mods/([^/]+)/skinner\.wotmod$')
      if ($m.Success) { $zv = $m.Groups[1].Value; [IO.Compression.ZipFileExtensions]::ExtractToFile($e, (Join-Path $MODS 'skinner.wotmod'), $true); continue }
      $m = [regex]::Match($e.FullName, '^res_mods/[^/]+/skins/standard/([^/]+)/([^/]+)/(.+)$')
      if (-not $m.Success -or $e.FullName.EndsWith('/')) { continue }
      $ordner = Join-Path $std ($m.Groups[1].Value + '\' + $m.Groups[2].Value)
      if (-not $weg.ContainsKey($ordner)) { $weg[$ordner] = 1; if (Test-Path -LiteralPath (Join-Path $ordner $MARK)) { Remove-Item -LiteralPath $ordner -Recurse -Force } }
      $ziel = Join-Path $ordner ($m.Groups[3].Value.Replace('/', '\'))
      if ((Test-Path -LiteralPath $ziel) -and ((Get-Item -LiteralPath $ziel).Length -eq $e.Length)) { continue }
      New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ziel) | Out-Null
      [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $ziel, $true); $n++
    }
  } finally { $z.Dispose() }
  if (-not (Test-Path -LiteralPath (Join-Path $MODS 'skinner.wotmod'))) { throw 'In der ProTanki-Zip war kein skinner.wotmod - falsche Datei?' }
  Set-Content -LiteralPath $stamp -Value $sig
  if ($zv -and $zv -ne (Split-Path -Leaf $MODS)) { Warn ('Die ProTanki-Zip ist fuer WoT ' + $zv + ', dein Spiel ist ' + (Split-Path -Leaf $MODS) + '. Laeuft meist, sonst neue Zip laden: ' + $PTURL) }
  Ok ('ProTanki-Hitzone-Pack installiert (' + $n + ' Dateien neu)')
}
# Unsere Skins aus zz_hitzone_friends.wotmod nach res_mods\<ver>\skins\standard (nur geaenderte Dateien)
function Install-StdSkins {
  $std = Std-Dir
  $built = @{}; $neu = 0; $skip = @()
  $z = Open-Zip $SRC_FRIENDS
  if (-not $z) { throw 'zz_hitzone_friends.wotmod ist kaputt' }
  $i = 0; $tot = [math]::Max(1, $z.Entries.Count)
  try {
    foreach ($e in $z.Entries) {
      $i++; if (($i % 300) -eq 0) { Prog ([int](100 * $i / $tot)) ('Hitzone-Erweiterung kopieren: ' + $i + ' von ' + $tot + ' Dateien') }
      $n = $e.FullName
      if (-not $n.StartsWith($SKINPFX) -or $n.EndsWith('/')) { continue }
      $p = $n.Substring($SKINPFX.Length).Split('/')
      if ($p.Length -lt 3) { continue }
      $key = $p[0] + '\' + $p[1]; $ordner = Join-Path $std $key
      if (-not $built.ContainsKey($key)) {
        if ((Test-Path -LiteralPath $ordner) -and -not (Test-Path -LiteralPath (Join-Path $ordner $MARK))) { $built[$key] = $false; $skip += $p[1] }
        else { $built[$key] = $true; New-Item -ItemType Directory -Force -Path $ordner | Out-Null; Set-Content -LiteralPath (Join-Path $ordner $MARK) -Value 'Anno Mods Hitzone-Erweiterung (vom Installer verwaltet)' }
      }
      if (-not $built[$key]) { continue }
      $ziel = Join-Path $ordner (($p[2..($p.Length - 1)]) -join '\')
      if ($n.EndsWith('.model') -or $n.EndsWith('.visual_processed')) {
        if (Write-IfChanged $ziel (Rewrite-Model (Entry-Bytes $e))) { $neu++ }
      } else {
        if ((Test-Path -LiteralPath $ziel)) {
          $fi = Get-Item -LiteralPath $ziel
          if ($fi.Length -eq $e.Length -and [math]::Abs(($fi.LastWriteTime - $e.LastWriteTime.DateTime).TotalSeconds) -lt 3) { continue }
        }
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ziel) | Out-Null
        [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $ziel, $true); $neu++
      }
    }
  } finally { $z.Dispose() }
  # T-832 = T32-Reskin: Texturen aus dem ProTanki-T32, Modelle aus dateien\t832
  $t832 = Join-Path $std 'american\A158_T832'
  $t32 = Join-Path $std 'american\A12_T32'
  if ((Test-Path -LiteralPath $t832) -and -not (Test-Path -LiteralPath (Join-Path $t832 $MARK))) { Ok 'T-832: das ProTanki-Pack hat schon einen eigenen T-832-Skin' }
  elseif (-not (Test-Path -LiteralPath (Join-Path $t32 'T32_hull_01_AM.dds'))) { Warn 'T-832 uebersprungen: T32-Skin im ProTanki-Pack nicht gefunden' }
  else {
    $built['american\A158_T832'] = $true
    New-Item -ItemType Directory -Force -Path $t832 | Out-Null
    Set-Content -LiteralPath (Join-Path $t832 $MARK) -Value 'Anno Mods Hitzone-Erweiterung (vom Installer verwaltet)'
    foreach ($k in $T832_STD.Keys) { if (Write-IfChanged (Join-Path $t832 $k) ([IO.File]::ReadAllBytes((Join-Path $t32 $T832_STD[$k])))) { $neu++ } }
    $base = Join-Path $SRC_T832 'res\vehicles\tv.protanki.skinner\american\A158_T832'
    if (Test-Path -LiteralPath $base) {
      $base = (Get-Item -LiteralPath $base).FullName
      foreach ($f in Get-ChildItem -LiteralPath $base -Recurse -File) {
        if (Write-IfChanged (Join-Path $t832 $f.FullName.Substring($base.Length + 1)) (Rewrite-Model ([IO.File]::ReadAllBytes($f.FullName)))) { $neu++ }
      }
    }
    Ok 'T-832-Skin aus dem ProTanki-T32 gebaut'
  }
  # unsere alten Ordner, die es nicht mehr gibt (z.B. weil ProTanki jetzt selbst einen Skin hat)
  $alt = 0
  foreach ($nat in @(Get-ChildItem -LiteralPath $std -Directory -ErrorAction SilentlyContinue)) {
    foreach ($fo in @(Get-ChildItem -LiteralPath $nat.FullName -Directory)) {
      if ((Test-Path -LiteralPath (Join-Path $fo.FullName $MARK)) -and -not $built[$nat.Name + '\' + $fo.Name]) { Remove-Item -LiteralPath $fo.FullName -Recurse -Force; $alt++ }
    }
  }
  $anz = @($built.Keys | Where-Object { $built[$_] }).Count
  if ($skip.Count -gt 0) { Say ('  info    schon im ProTanki-Pack, nicht angefasst: ' + (($skip | Select-Object -First 15) -join ', ')) }
  Ok ('Hitzone-Erweiterung: ' + $anz + ' Panzer in ' + (Rel $std) + ' (' + $neu + ' Dateien neu/geaendert, ' + $alt + ' alte Ordner entfernt)')
}
# Der ProTanki-Lader zeigt nur Skin-Pakete, die in mods\configs\skinner\skinner.json eingetragen sind
# (frisch angelegt ist die Liste leer -> keine Hitzones). skins/standard eintragen und auswaehlen.
function Set-SkinnerCfg {
  $f = Join-Path $script:WOTDIR 'mods\configs\skinner\skinner.json'
  $cfg = $null
  if (Test-Path -LiteralPath $f) { try { $cfg = Get-Content -LiteralPath $f -Raw | ConvertFrom-Json } catch { $cfg = $null } }
  if (-not $cfg) { $cfg = [pscustomobject]@{ actionKeySet = @(-1); disableEnhancedContour = $true; disableOnArty = $false; displayMethod = 0; displayTarget = 1 } }
  $packs = New-Object System.Collections.ArrayList
  foreach ($p in @($cfg.installedTexturePacks)) { if ($p -and $p.path) { [void]$packs.Add($p) } }
  $idx = -1
  for ($i = 0; $i -lt $packs.Count; $i++) { if (('' + $packs[$i].path).Trim('/').ToLower() -eq 'skins/standard') { $idx = $i; break } }
  if ($idx -lt 0) { [void]$packs.Add([pscustomobject]@{ name = 'Hitzone (ProTanki + Anno)'; path = 'skins/standard' }); $idx = $packs.Count - 1 }
  $cfg | Add-Member -NotePropertyName installedTexturePacks -NotePropertyValue ([object[]]$packs.ToArray()) -Force
  $cfg | Add-Member -NotePropertyName currentTexturePack -NotePropertyValue $idx -Force
  $cfg | Add-Member -NotePropertyName enabled -NotePropertyValue $true -Force
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $f) | Out-Null
  [IO.File]::WriteAllText($f, ($cfg | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
  Ok ('Skinner-Einstellung: Skin-Paket skins/standard eingetragen (' + (Rel $f) + ')')
}
function Remove-StdSkins {
  $n = 0; $std = Std-Dir
  foreach ($nat in @(Get-ChildItem -LiteralPath $std -Directory -ErrorAction SilentlyContinue)) {
    foreach ($fo in @(Get-ChildItem -LiteralPath $nat.FullName -Directory)) {
      if (Test-Path -LiteralPath (Join-Path $fo.FullName $MARK)) { Remove-Item -LiteralPath $fo.FullName -Recurse -Force; $n++ }
    }
  }
  return $n
}
function Count-StdSkins {
  $n = 0
  foreach ($nat in @(Get-ChildItem -LiteralPath (Std-Dir) -Directory -ErrorAction SilentlyContinue)) {
    foreach ($fo in @(Get-ChildItem -LiteralPath $nat.FullName -Directory)) { if (Test-Path -LiteralPath (Join-Path $fo.FullName $MARK)) { $n++ } }
  }
  return $n
}

function Count-StdSkinFiles {
  # Dateien unter res_mods\<ver>\skins (hoechstens bis 100 zaehlen)
  $d = Join-Path $script:WOTDIR ('res_mods\' + (Split-Path -Leaf $MODS) + '\skins')
  if (-not (Test-Path -LiteralPath $d)) { return 0 }
  $n = 0; foreach ($f in [IO.Directory]::EnumerateFiles($d, '*', 'AllDirectories')) { $n++; if ($n -ge 100) { break } }
  return $n
}

# ---------- Update ueber GitHub ----------
function Local-Version {
  if (Test-Path -LiteralPath $VERF) { return ('' + (Get-Content -LiteralPath $VERF -TotalCount 1)).Trim() }
  return ''
}
function Get-LatestRelease {
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    return Invoke-RestMethod -Uri ('https://api.github.com/repos/' + $GH_REPO + '/releases/latest') -Headers @{ 'User-Agent' = 'hitzone-installer' } -TimeoutSec 10
  } catch { return $null }
}
function Is-Newer($rel) {
  if (-not $rel) { return $false }
  $cur = Local-Version
  $new = ('' + $rel.tag_name).TrimStart('v')
  return (-not $cur) -or ([string]::CompareOrdinal($new, $cur) -gt 0)
}
# -Auto: beim Installieren (Fehler -> vorhandene Version installieren); -Nur: nur Ordner aktualisieren (Fenster startet sich dann neu)
function Do-Update([switch]$Auto, [switch]$Nur) {
  # lokal.txt = Kopie wird vom lokalen Anno Updater gefuellt (Notbetrieb), dann nichts von GitHub
  if (Test-Path -LiteralPath (Join-Path $ROOT 'lokal.txt')) {
    Ok 'Diese Kopie fuellt der Anno Updater direkt mit deinem neuesten Bau (nichts von GitHub noetig).'
    if ($Auto) { return }
    Done 0
  }
  # Vorlage in hitzone_update\freunde_installer (neben update.py) nie mit einem Release ueberschreiben
  if (Test-Path -LiteralPath (Join-Path (Split-Path -Parent $ROOT) 'update.py')) {
    Warn 'Das ist die Vorlage fuer update.py, hier wird nichts von GitHub geladen.'
    if ($Auto) { return }
    Done 0
  }
  $rel = Get-LatestRelease
  if (-not $rel) {
    if ($Nur) { Warn 'GitHub nicht erreichbar (Internet?), es geht mit der vorhandenen Version weiter.'; Done 0 }
    Bad 'GitHub nicht erreichbar (Internet?). Spaeter nochmal versuchen.'; Done 1
  }
  $cur = Local-Version
  $new = ('' + $rel.tag_name).TrimStart('v')
  Say ('Deine Version:   ' + $(if ($cur) { $cur } else { '(alt, ohne Versionsnummer)' }))
  Say ('Neueste Version: ' + $new)
  Emit ('##S neueste=' + $new)
  if (-not (Is-Newer $rel)) { Ok 'Du hast schon die neueste Version.'; Done 0 }
  $asset = @($rel.assets | Where-Object { $_.name -eq $GH_ASSET }) | Select-Object -First 1
  if (-not $asset) {
    if ($Auto) { Warn 'Im neuesten Release fehlt die Zip, installiere die vorhandene.'; return }
    if ($Nur) { Warn 'Im neuesten Release fehlt die Zip, es geht mit der vorhandenen Version weiter.'; Done 0 }
    Bad 'Im neuesten Release fehlt die Zip. Spaeter nochmal versuchen.'; Done 1
  }
  if (-not $Nur) { Wait-WotClosed }
  $tmpz = Join-Path $env:TEMP 'hitzone_update.zip'
  $tmpd = Join-Path $env:TEMP 'hitzone_update_neu'
  try {
    Say ('Lade Version ' + $new + ' herunter (' + [math]::Round($asset.size / 1MB) + ' MB, je nach Leitung ein paar Minuten, Fenster offen lassen) ...')
    Get-Download $asset.browser_download_url $tmpz 'hitzone-installer' 'Neue Version laden'
    if ((Get-Item -LiteralPath $tmpz).Length -ne $asset.size) { throw 'Download unvollstaendig' }
    if (Test-Path -LiteralPath $tmpd) { Remove-Item -LiteralPath $tmpd -Recurse -Force }
    Prog 100 'Neue Version entpacken ...'
    [IO.Compression.ZipFile]::ExtractToDirectory($tmpz, $tmpd)
    if (-not (Test-Path -LiteralPath (Join-Path $tmpd 'dateien\installer.ps1'))) { throw 'Zip hat nicht den erwarteten Inhalt' }
    # Eine laufende exe (das Fenster selbst) kann nicht ueberschrieben, aber umbenannt werden.
    foreach ($ex in @(Get-ChildItem -LiteralPath $tmpd -Filter '*.exe' -File)) {
      $t = Join-Path $ROOT $ex.Name
      if (-not (Test-Path -LiteralPath $t)) { continue }
      if ((Get-FileHash -LiteralPath $t).Hash -eq (Get-FileHash -LiteralPath $ex.FullName).Hash) { Remove-Item -LiteralPath $ex.FullName -Force; continue }
      Remove-Item -LiteralPath ($t + '.alt') -Force -ErrorAction SilentlyContinue
      try { Rename-Item -LiteralPath $t -NewName ($ex.Name + '.alt') -Force } catch {}
    }
    Copy-Item -Path (Join-Path $tmpd '*') -Destination $ROOT -Recurse -Force
  } catch {
    if ($Auto) { Warn ('Neue Version konnte nicht geladen werden (' + $_.Exception.Message + '). Installiere die vorhandene.'); return }
    if ($Nur) { Warn ('Neue Version konnte nicht geladen werden (' + $_.Exception.Message + '). Es geht mit der vorhandenen weiter.'); Done 0 }
    Bad ('Update fehlgeschlagen: ' + $_.Exception.Message)
    Done 1
  } finally {
    Remove-Item -LiteralPath $tmpz -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $tmpd -Recurse -Force -ErrorAction SilentlyContinue
  }
  Ok ('Installer-Ordner auf Version ' + $new + ' gebracht.')
  if ($Nur) { Emit ('##UPDATED ' + $new); Done 10 }
  Say 'Jetzt wird installiert ...'
  Write-Host ''
  $args2 = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $DATA 'installer.ps1'), '-Aktion', 'installieren', '-Wot', $script:WOTDIR, '-OhneUpdate')
  foreach ($kv in @(@('-Hitzone', $Hitzone), @('-Anpassen', $Anpassen), @('-Replays', $Replays), @('-Minimap', $Minimap), @('-MinimapFaktor', $MinimapFaktor), @('-ReplayFaktor', $ReplayFaktor), @('-Elo', $Elo), @('-Gunmarks', $Gunmarks), @('-Eigene', $Eigene))) { if ($kv[1]) { $args2 += @($kv[0], $kv[1]) } }
  if ($KeinPause) { $args2 += '-KeinPause' }
  if ($Gui) { $args2 += '-Gui' }
  & powershell @args2
  exit $LASTEXITCODE
}

# --- ELO-Rechner: CalculationElo (wgmods 7415) + unser Zusatz anno.elo_zusatz ---
function Find-EloOrig([string]$mods) {
  return @(Get-ChildItem -LiteralPath $mods -File -Filter 'me.under_pressure.calculationelo*.wotmod' -ErrorAction SilentlyContinue)
}
function Find-EloZusatz([string]$mods) {
  return @(Get-ChildItem -LiteralPath $mods -File -Filter 'anno.elo_zusatz_*.wotmod' -ErrorAction SilentlyContinue)
}
# Neueste Version von wgmods.net holen (Cache in <Installer>\downloads\calculationelo). Gibt die .wotmod zurueck oder $null.
function Get-EloOriginal {
  $dir = Join-Path (Join-Path $ROOT 'downloads') 'calculationelo'
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $api = Invoke-RestMethod -Uri ('https://wgmods.net/api/mods/' + $ELO_WGMODS + '/') -Headers @{ 'X-Requested-With' = 'XMLHttpRequest' } -TimeoutSec 30 -UseBasicParsing
    $v = $api.versions | Where-Object { $_.is_visible } | Sort-Object created_at -Descending | Select-Object -First 1
    if ($v -and $v.download_url) {
      $fn = '' + $v.version_file_original_name
      if (-not $fn) { $fn = 'calculationelo_' + $v.version + '.zip' }
      $ziel = Join-Path $dir $fn
      if (-not (Test-Path -LiteralPath $ziel)) {
        Say ('  lade CalculationElo ' + $v.version + ' von wgmods.net ...')
        Get-Download $v.download_url ($ziel + '.part') 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)' 'CalculationElo laden'
        Move-Item -LiteralPath ($ziel + '.part') -Destination $ziel -Force
      }
    }
  } catch { Warn ('wgmods.net nicht erreichbar (' + $_.Exception.Message + '), nehme die zuletzt geladene Version.') }
  $q = Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in @('.zip', '.wotmod') } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $q) { return $null }
  if ($q.Extension -eq '.wotmod') { return $q }
  # Zip: alle .wotmod herausholen (wgmods-Zips sind teils LZMA-gepackt, das kann .NET nicht -> eigener Entpacker AnnoZip)
  $out = Join-Path $dir 'entpackt'
  if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Recurse -Force }
  New-Item -ItemType Directory -Force -Path $out | Out-Null
  try {
    Load-AnnoZip
    foreach ($e in [AnnoZip]::List($q.FullName)) {
      $n = Split-Path -Leaf ($e.Replace('/', '\'))
      if ($n -like '*.wotmod') { [AnnoZip]::Extract($q.FullName, $e, (Join-Path $out $n)) }
    }
  } catch {
    Warn ('CalculationElo-Zip laesst sich nicht entpacken: ' + $_.Exception.Message)
    Remove-Item -LiteralPath $q.FullName -Force -ErrorAction SilentlyContinue   # beim naechsten Mal neu laden
    return $null
  }
  return (Get-ChildItem -LiteralPath $out -File -Filter 'me.under_pressure.calculationelo*.wotmod' | Sort-Object Name -Descending | Select-Object -First 1)
}
# Was CalculationElo braucht und im Zip mitkommt (gameface, Mod-Menue): nur einspielen, wenn es noch nirgends in mods\<ver> liegt
function Install-EloAbh([string]$mods, [string]$dir) {
  foreach ($a in @(@('net.openwg.gameface_*.wotmod', 'net.openwg'), @('aslain.modmenu_*.wotmod', ''))) {
    if (@(Get-ChildItem -LiteralPath $mods -Recurse -File -Filter $a[0] -ErrorAction SilentlyContinue).Count -gt 0) { continue }
    $q = Get-ChildItem -LiteralPath $dir -File -Filter $a[0] -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $q) { continue }
    $zd = $mods; if ($a[1]) { $zd = Join-Path $mods $a[1]; New-Item -ItemType Directory -Force -Path $zd | Out-Null }
    Copy-Item -LiteralPath $q.FullName -Destination (Join-Path $zd $q.Name) -Force
    Ok ('installiert: ' + (Rel (Join-Path $zd $q.Name)) + ' (braucht CalculationElo)')
  }
}
function Load-AnnoZip {
  if ('AnnoZip' -as [type]) { return }
  Add-Type -TypeDefinition $ANNOZIP_CS -Language CSharp
}
$ANNOZIP_CS = @'
// AnnoZip: liest Zip-Dateien mit Store (0), Deflate (8) und LZMA (14).
// .NET (ZipArchive) kann kein LZMA - wgmods-Zips sind aber manchmal so gepackt.
// LZMA-Decoder nach Igor Pavlovs LzmaSpec (Public Domain).
using System;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;

public static class AnnoZip {
  class Ent { public string Name; public int Method; public long Comp, Size, Local; }

  static List<Ent> Read(Stream fs) {
    BinaryReader br = new BinaryReader(fs);
    long len = fs.Length; long eocd = -1;
    for (long p = len - 22; p >= Math.Max(0, len - 65557); p--) {
      fs.Position = p; if (br.ReadUInt32() == 0x06054b50) { eocd = p; break; }
    }
    if (eocd < 0) throw new Exception("keine Zip-Datei");
    fs.Position = eocd + 10; int count = br.ReadUInt16(); br.ReadUInt32(); long cd = br.ReadUInt32();
    List<Ent> l = new List<Ent>(); fs.Position = cd;
    for (int i = 0; i < count; i++) {
      if (br.ReadUInt32() != 0x02014b50) throw new Exception("Zip-Verzeichnis kaputt");
      fs.Position += 6; Ent e = new Ent(); e.Method = br.ReadUInt16(); fs.Position += 8;
      e.Comp = br.ReadUInt32(); e.Size = br.ReadUInt32();
      int n = br.ReadUInt16(), x = br.ReadUInt16(), c = br.ReadUInt16(); fs.Position += 8; e.Local = br.ReadUInt32();
      e.Name = System.Text.Encoding.UTF8.GetString(br.ReadBytes(n)).Replace('\\', '/'); fs.Position += x + c;
      l.Add(e);
    }
    return l;
  }

  public static string[] List(string zip) {
    using (FileStream fs = File.OpenRead(zip)) {
      List<string> r = new List<string>(); foreach (Ent e in Read(fs)) r.Add(e.Name); return r.ToArray();
    }
  }

  public static void Extract(string zip, string entry, string dest) {
    using (FileStream fs = File.OpenRead(zip)) {
      Ent e = null; foreach (Ent x in Read(fs)) if (x.Name == entry) e = x;
      if (e == null) throw new Exception("nicht in der Zip: " + entry);
      BinaryReader br = new BinaryReader(fs);
      fs.Position = e.Local + 26; int n = br.ReadUInt16(), xl = br.ReadUInt16(); fs.Position = e.Local + 30 + n + xl;
      byte[] comp = br.ReadBytes((int)e.Comp); byte[] outb;
      if (e.Method == 0) outb = comp;
      else if (e.Method == 8) {
        outb = new byte[e.Size];
        using (DeflateStream ds = new DeflateStream(new MemoryStream(comp), CompressionMode.Decompress)) {
          int o = 0, r; while (o < outb.Length && (r = ds.Read(outb, o, outb.Length - o)) > 0) o += r;
          if (o != outb.Length) throw new Exception("Deflate unvollstaendig");
        }
      } else if (e.Method == 14) {
        int ps = comp[2] | (comp[3] << 8);
        outb = new Lzma(comp, 4, ps, (int)e.Size).Run();
      } else throw new Exception("Packmethode " + e.Method + " wird nicht unterstuetzt");
      string tmp = dest + ".part"; File.WriteAllBytes(tmp, outb);
      if (File.Exists(dest)) File.Delete(dest); File.Move(tmp, dest);
    }
  }

  // --- Skin-Pakete fuer die Aslain-Sicherung (statt zehntausender Einzeldateien) ---
  // Fingerabdruck ueber Pfad, Groesse und Aenderungszeit: gleich -> Pakete muessen nicht neu gebaut werden.
  public static string Fingerprint(string baseDir, string[] rels) {
    System.Text.StringBuilder sb = new System.Text.StringBuilder();
    foreach (string r in rels) {
      FileInfo fi = new FileInfo(Path.Combine(baseDir, r.Replace('/', Path.DirectorySeparatorChar)));
      sb.Append(r).Append('|').Append(fi.Length).Append('|').Append(fi.LastWriteTimeUtc.Ticks).Append('\n');
    }
    using (System.Security.Cryptography.MD5 md5 = System.Security.Cryptography.MD5.Create()) {
      byte[] h = md5.ComputeHash(System.Text.Encoding.UTF8.GetBytes(sb.ToString()));
      return BitConverter.ToString(h).Replace("-", "").ToLower() + " " + rels.Length;
    }
  }
  public static long TotalSize(string baseDir, string[] rels) {
    long t = 0; foreach (string r in rels) t += new FileInfo(Path.Combine(baseDir, r.Replace('/', Path.DirectorySeparatorChar))).Length; return t;
  }
  // Packt die Dateien (Pfade relativ zu baseDir, mit /) ungepackt (STORED, wie WoT es will) als res/<pfad> in
  // so wenige .wotmod wie moeglich: je Paket hoechstens maxEntries Eintraege und maxBytes Groesse (kein Zip64).
  // Erst als .part schreiben, am Ende umbenennen. Gibt die Dateinamen der Pakete zurueck.
  public static string[] PackSkins(string outDir, string baseName, string baseDir, string[] rels, long maxBytes, int maxEntries) {
    List<string> names = new List<string>();
    int i = 0, teil = 0;
    while (i < rels.Length) {
      teil++;
      string name = baseName + (teil == 1 ? "" : "_teil" + teil) + ".wotmod";
      string id = "anno.hitzone_skins" + (teil == 1 ? "" : ".teil" + teil);
      string meta = "<root>\r\n  <id>" + id + "</id>\r\n  <version>1.0.0</version>\r\n  <name>Anno Hitzone Skins</name>\r\n" +
                    "  <description>Sicherung der Hitzone-Skins (ProTanki + Anno) fuer Aslain_custom_mods</description>\r\n</root>\r\n";
      string zip = Path.Combine(outDir, name), tmp = zip + ".part";
      List<string[]> cd = new List<string[]>(); List<long[]> cdn = new List<long[]>();
      HashSet<string> dirs = new HashSet<string>();
      using (FileStream fs = File.Create(tmp)) {
        BinaryWriter bw = new BinaryWriter(fs);
        Put(bw, "meta.xml", System.Text.Encoding.UTF8.GetBytes(meta), cd, cdn);
        Put(bw, "res/", new byte[0], cd, cdn); dirs.Add("res/");
        int start = i;
        while (i < rels.Length) {
          string full = Path.Combine(baseDir, rels[i].Replace('/', Path.DirectorySeparatorChar));
          long len = new FileInfo(full).Length;
          string n = "res/" + rels[i];
          List<string> neu = new List<string>();
          int k = n.IndexOf('/');
          while (k >= 0) { string d = n.Substring(0, k + 1); if (!dirs.Contains(d)) neu.Add(d); k = n.IndexOf('/', k + 1); }
          bool voll = cd.Count + neu.Count + 1 > maxEntries || fs.Position + len + 200L * (neu.Count + 1) + 200L * cd.Count > maxBytes;
          if (voll && i > start) break;
          if (voll) throw new Exception("Datei zu gross fuer ein Paket: " + rels[i]);
          foreach (string d in neu) { Put(bw, d, new byte[0], cd, cdn); dirs.Add(d); }
          Put(bw, n, File.ReadAllBytes(full), cd, cdn);
          i++;
        }
        long cdStart = fs.Position;
        for (int j = 0; j < cd.Count; j++) {
          byte[] nm = System.Text.Encoding.UTF8.GetBytes(cd[j][0]);
          bw.Write(0x02014b50u); bw.Write((ushort)20); bw.Write((ushort)10); bw.Write((ushort)0x0800); bw.Write((ushort)0);
          bw.Write((ushort)0); bw.Write((ushort)0x21); bw.Write((uint)cdn[j][0]); bw.Write((uint)cdn[j][1]); bw.Write((uint)cdn[j][1]);
          bw.Write((ushort)nm.Length); bw.Write((ushort)0); bw.Write((ushort)0); bw.Write((ushort)0); bw.Write((ushort)0);
          bw.Write(cd[j][0].EndsWith("/") ? 0x10u : 0u); bw.Write((uint)cdn[j][2]); bw.Write(nm);
        }
        long cdLen = fs.Position - cdStart;
        if (cd.Count > 65535 || fs.Position > 0xFFFFFFFFL) throw new Exception("Paket zu gross (Zip64 kann WoT nicht)");
        bw.Write(0x06054b50u); bw.Write((ushort)0); bw.Write((ushort)0); bw.Write((ushort)cd.Count); bw.Write((ushort)cd.Count);
        bw.Write((uint)cdLen); bw.Write((uint)cdStart); bw.Write((ushort)0);
        bw.Flush();
      }
      if (File.Exists(zip)) File.Delete(zip);
      File.Move(tmp, zip);
      names.Add(name);
    }
    return names.ToArray();
  }
  static void Put(BinaryWriter bw, string name, byte[] data, List<string[]> cd, List<long[]> cdn) {
    long off = bw.BaseStream.Position; uint crc = Crc(data);
    byte[] nm = System.Text.Encoding.UTF8.GetBytes(name);
    bw.Write(0x04034b50u); bw.Write((ushort)10); bw.Write((ushort)0x0800); bw.Write((ushort)0); bw.Write((ushort)0); bw.Write((ushort)0x21);
    bw.Write(crc); bw.Write((uint)data.Length); bw.Write((uint)data.Length); bw.Write((ushort)nm.Length); bw.Write((ushort)0);
    bw.Write(nm); bw.Write(data);
    cd.Add(new string[] { name }); cdn.Add(new long[] { crc, data.Length, off });
  }
  static uint[] crcT;
  static uint Crc(byte[] b) {
    if (crcT == null) { crcT = new uint[256]; for (uint q = 0; q < 256; q++) { uint c = q; for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320u ^ (c >> 1) : c >> 1; crcT[q] = c; } }
    uint r = 0xFFFFFFFFu; foreach (byte x in b) r = crcT[(r ^ x) & 0xFF] ^ (r >> 8); return r ^ 0xFFFFFFFFu;
  }

  class Lzma {
    byte[] inb; int ip; uint range, code; byte[] o; int op;
    int lc, lp, pb;
    ushort[] lit, isMatch = P(192), isRep = P(12), isRepG0 = P(12), isRepG1 = P(12), isRepG2 = P(12), isRep0Long = P(192),
             posSlot = P(4 << 6), posDec = P(1 + 128 - 14), align = P(16);
    Len lenDec = new Len(), repLenDec = new Len();

    static ushort[] P(int n) { ushort[] a = new ushort[n]; for (int i = 0; i < n; i++) a[i] = 1024; return a; }

    public Lzma(byte[] b, int start, int propsSize, int size) {
      inb = b; int d = b[start]; if (d >= 225) throw new Exception("LZMA-Eigenschaften falsch");
      lc = d % 9; d /= 9; lp = d % 5; pb = d / 5;
      ip = start + propsSize; o = new byte[size];
      lit = P(0x300 << (lc + lp));
      range = 0xFFFFFFFF; code = 0; for (int i = 0; i < 5; i++) code = (code << 8) | B();
    }
    uint B() { return ip < inb.Length ? inb[ip++] : 0u; }
    void Norm() { if (range < (1u << 24)) { range <<= 8; code = (code << 8) | B(); } }
    int Bit(ushort[] p, int i) {
      uint v = p[i]; uint bound = (range >> 11) * v; int s;
      if (code < bound) { v += (2048 - v) >> 5; range = bound; s = 0; }
      else { v -= v >> 5; code -= bound; range -= bound; s = 1; }
      p[i] = (ushort)v; Norm(); return s;
    }
    uint Direct(int n) {
      uint r = 0;
      for (; n > 0; n--) { range >>= 1; code -= range; uint t = 0 - (code >> 31); code += range & t; Norm(); r = (r << 1) + (t + 1); }
      return r;
    }
    int Tree(ushort[] p, int off, int bits) { int m = 1; for (int i = 0; i < bits; i++) m = (m << 1) + Bit(p, off + m); return m - (1 << bits); }
    int Rev(ushort[] p, int off, int bits) { int m = 1, s = 0; for (int i = 0; i < bits; i++) { int b = Bit(p, off + m); m = (m << 1) + b; s |= b << i; } return s; }

    class Len { public ushort[] ch = P(2), low = P(16 << 3), mid = P(16 << 3), high = P(256); }
    int DecLen(Len L, int ps) {
      if (Bit(L.ch, 0) == 0) return Tree(L.low, ps << 3, 3);
      if (Bit(L.ch, 1) == 0) return 8 + Tree(L.mid, ps << 3, 3);
      return 16 + Tree(L.high, 0, 8);
    }
    uint Dist(int len) {
      int ls = len > 3 ? 3 : len;
      int slot = Tree(posSlot, ls << 6, 6);
      if (slot < 4) return (uint)slot;
      int nd = (slot >> 1) - 1; uint dist = (uint)((2 | (slot & 1)) << nd);
      if (slot < 14) dist += (uint)Rev(posDec, (int)dist - slot, nd);
      else { dist += Direct(nd - 4) << 4; dist += (uint)Rev(align, 0, 4); }
      return dist;
    }
    byte Get(uint dist) { return op > dist ? o[op - (int)dist - 1] : (byte)0; }

    public byte[] Run() {
      int state = 0; uint r0 = 0, r1 = 0, r2 = 0, r3 = 0;
      while (op < o.Length) {
        int ps = op & ((1 << pb) - 1);
        if (Bit(isMatch, (state << 4) + ps) == 0) {
          int prev = op > 0 ? o[op - 1] : 0;
          int bas = 0x300 * (((op & ((1 << lp) - 1)) << lc) + (prev >> (8 - lc)));
          int sym = 1;
          if (state >= 7) {
            int mb = Get(r0);
            do { int mbit = (mb >> 7) & 1; mb <<= 1; int bit = Bit(lit, bas + ((1 + mbit) << 8) + sym); sym = (sym << 1) | bit; if (mbit != bit) break; } while (sym < 0x100);
          }
          while (sym < 0x100) sym = (sym << 1) | Bit(lit, bas + sym);
          o[op++] = (byte)sym;
          state = state < 4 ? 0 : (state < 10 ? state - 3 : state - 6);
          continue;
        }
        int len;
        if (Bit(isRep, state) != 0) {
          if (op == 0) throw new Exception("LZMA-Daten kaputt");
          if (Bit(isRepG0, state) == 0) {
            if (Bit(isRep0Long, (state << 4) + ps) == 0) { state = state < 7 ? 9 : 11; o[op] = Get(r0); op++; continue; }
          } else {
            uint d;
            if (Bit(isRepG1, state) == 0) d = r1;
            else { if (Bit(isRepG2, state) == 0) d = r2; else { d = r3; r3 = r2; } r2 = r1; }
            r1 = r0; r0 = d;
          }
          len = DecLen(repLenDec, ps); state = state < 7 ? 8 : 11;
        } else {
          r3 = r2; r2 = r1; r1 = r0;
          len = DecLen(lenDec, ps); state = state < 7 ? 7 : 10;
          r0 = Dist(len);
          if (r0 == 0xFFFFFFFF) break;
          if (r0 >= op) throw new Exception("LZMA-Daten kaputt");
        }
        len += 2;
        for (; len > 0 && op < o.Length; len--) { o[op] = o[op - (int)r0 - 1]; op++; }
      }
      if (op != o.Length) throw new Exception("LZMA unvollstaendig");
      return o;
    }
  }
}
'@

# --- Aslain-Schutz: genau das, was wir installiert haben, nach <WoT>\Aslain_custom_mods spiegeln ---
# Aslain leert bei jeder Installation mods\<ver> und res_mods\<ver>, kopiert aber am Ende alles aus
# Aslain_custom_mods\mods\version\ und \res_mods\version\ wieder hinein ("version" = aktuelle Spielversion).
# Mod-Dateien werden als Hardlink angelegt (kein doppelter Platz), sonst kopiert.
# Seit 06.12.: NUR dieses Programm schreibt dort (nicht mehr Updater/Aufraeum-Skript), nach jedem Installieren
# und Entfernen. Was nicht mehr installiert ist (abgewaehlt, alte Version), fliegt dort sofort mit raus.
# Skins (res_mods\<ver>\skins, ~40.000 Dateien) kommen NICHT mehr als Einzeldateien dorthin, sondern als
# wenige Pakete Aslain_custom_mods\mods\version\anno_hitzone_skins*.wotmod (gleiche Pfade res/skins/...).
# Im Spiel selbst bleibt alles wie gehabt (Skins als Ordner in res_mods). Die Pakete sind nur die Sicherung:
# nach einem Aslain-Update liegen sie in mods\<ver>; beim naechsten Installieren mit Anno Mods kommen die
# Skins wieder als Ordner nach res_mods und die Paket-Kopie in mods\<ver> wird geloescht.
$SKINPAK = 'anno_hitzone_skins'
function Skin-Pakete([string]$ac, [string]$resBase, [string]$modsDir, [string[]]$resOrdner) {
  # Rueckgabe: Liste der Pakete (relativ zu Aslain_custom_mods) oder $null = keine Skins da, alte Sicherung behalten
  $rels = New-Object System.Collections.Generic.List[string]
  foreach ($rel in $resOrdner) {
    $src = Join-Path $resBase $rel
    if (-not (Test-Path -LiteralPath $src)) { continue }
    foreach ($f in [IO.Directory]::EnumerateFiles($src, '*', 'AllDirectories')) { $rels.Add($f.Substring($resBase.Length + 1).Replace('\', '/')) }
  }
  if ($rels.Count -lt 100) { return $null }
  Load-AnnoZip
  # Dateien, die schon ein anderes Paket hat, duerfen nicht rein (sonst laedt WoT unser Paket gar nicht)
  $fremd = New-Object 'System.Collections.Generic.HashSet[string]'
  $acM = Join-Path $ac 'mods\version'
  foreach ($d in @($modsDir, $acM)) {
    if (-not (Test-Path -LiteralPath $d)) { continue }
    foreach ($w in Get-ChildItem -LiteralPath $d -Recurse -File -Filter '*.wotmod' -ErrorAction SilentlyContinue) {
      if ($w.Name -like ($SKINPAK + '*')) { continue }
      try { foreach ($e in [AnnoZip]::List($w.FullName)) { if (-not $e.EndsWith('/')) { [void]$fremd.Add($e.ToLower()) } } } catch {}
    }
  }
  $nimm = @($rels | Where-Object { -not $fremd.Contains(('res/' + $_).ToLower()) } | Sort-Object)
  $raus = $rels.Count - $nimm.Count
  $fp = [AnnoZip]::Fingerprint($resBase, [string[]]$nimm)
  $stand = Join-Path $ac 'anno_skins_stand.txt'
  if (Test-Path -LiteralPath $stand) {
    $s = @(Get-Content -LiteralPath $stand)
    if ($s.Count -ge 2 -and $s[0] -eq $fp) {
      $alle = $true; foreach ($n in $s[1..($s.Count - 1)]) { if (-not (Test-Path -LiteralPath (Join-Path $acM $n))) { $alle = $false } }
      if ($alle) { return ,@($s[1..($s.Count - 1)] | ForEach-Object { 'mods\version\' + $_ }) }
    }
  }
  # Platz pruefen (Pakete sind echte Kopien, keine Hardlinks)
  $groesse = [AnnoZip]::TotalSize($resBase, [string[]]$nimm)
  $frei = -1; try { $frei = (New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($ac))).AvailableFreeSpace } catch {}
  if ($frei -ge 0 -and $frei -lt $groesse + 1GB) { throw ('zu wenig Platz fuer die Skin-Pakete (' + [math]::Round($groesse / 1GB, 1) + ' GB noetig), alte Sicherung bleibt') }
  Say ('  packe ' + $nimm.Count + ' Skin-Dateien (' + [math]::Round($groesse / 1GB, 1) + ' GB) in wenige Pakete fuer Aslain_custom_mods ...')
  Prog 95 'Aslain-Sicherung: Skin-Pakete packen'
  New-Item -ItemType Directory -Force -Path $acM | Out-Null
  $namen = [AnnoZip]::PackSkins($acM, $SKINPAK, $resBase, [string[]]$nimm, 3500MB, 60000)
  Set-Content -LiteralPath $stand -Value (@($fp) + @($namen)) -Encoding UTF8
  if ($raus -gt 0) { Say ('  (' + $raus + ' Skin-Dateien nicht ins Paket, weil ein anderes Paket sie schon hat)') }
  return ,@($namen | ForEach-Object { 'mods\version\' + $_ })
}
function AslainSpiegel([string]$wot, [string]$modsDir, [string]$ver, [string[]]$modDateien, [string[]]$resOrdner) {
  $ac = Join-Path $wot 'Aslain_custom_mods'
  if (-not (Test-Path -LiteralPath $ac)) { return 'kein Aslain_custom_mods' }
  $mark = Join-Path $ac 'anno_mods_liste.txt'   # was wir dort angelegt haben (nur das raeumen wir auch wieder weg)
  $alt = @{}; if (Test-Path -LiteralPath $mark) { foreach ($l in Get-Content -LiteralPath $mark) { if ($l) { $alt[$l] = 1 } } }
  $liste = New-Object System.Collections.Generic.List[string]
  $n = 0
  function Link1([string]$src, [string]$dst) {
    if (Test-Path -LiteralPath $dst) {
      $a = Get-Item -LiteralPath $src; $b = Get-Item -LiteralPath $dst
      if ($a.Length -eq $b.Length -and $a.LastWriteTimeUtc -eq $b.LastWriteTimeUtc) { return 0 }
      Remove-Item -LiteralPath $dst -Force
    } else { New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null }
    try { New-Item -ItemType HardLink -Path $dst -Target $src -ErrorAction Stop | Out-Null }
    catch { Copy-Item -LiteralPath $src -Destination $dst -Force }
    return 1
  }
  foreach ($rel in $modDateien) {
    $src = Join-Path $modsDir $rel
    if (-not (Test-Path -LiteralPath $src)) { continue }
    if ((Get-Item -LiteralPath $src) -is [IO.DirectoryInfo]) {
      foreach ($f in Get-ChildItem -LiteralPath $src -Recurse -File) {
        $r2 = 'mods\version\' + $f.FullName.Substring($modsDir.Length + 1)
        $n += Link1 $f.FullName (Join-Path $ac $r2); $liste.Add($r2)
      }
    } else { $r2 = 'mods\version\' + $rel; $n += Link1 $src (Join-Path $ac $r2); $liste.Add($r2) }
  }
  # Skins als Pakete (keine Skins in res_mods -> bisherige Sicherung bleibt, wie sie ist)
  $resBase = Join-Path $wot ('res_mods\' + $ver)
  $pak = Skin-Pakete $ac $resBase $modsDir $resOrdner
  if ($null -eq $pak) { foreach ($k in $alt.Keys) { if ($k -like ('mods\version\' + $SKINPAK + '*') -or $k -like 'res_mods\version\*') { $liste.Add($k) } } }
  else { foreach ($k in $pak) { $liste.Add($k) } }
  # Einstellungen, die Aslain sonst evtl. zuruecksetzt
  $cfg = Join-Path $wot 'mods\configs\skinner\skinner.json'
  if (Test-Path -LiteralPath $cfg) { $r2 = 'mods\configs\skinner\skinner.json'; $d = Join-Path $ac $r2; New-Item -ItemType Directory -Force -Path (Split-Path -Parent $d) | Out-Null; Copy-Item -LiteralPath $cfg -Destination $d -Force; $liste.Add($r2) }
  # weg, was wir frueher dort hatten und jetzt nicht mehr (z.B. die alten ~40.000 Einzeldateien unter res_mods\version\skins)
  $set = @{}; foreach ($x in $liste) { $set[$x] = 1 }
  $weg = 0
  foreach ($k in $alt.Keys) { if (-not $set.ContainsKey($k)) { $p = Join-Path $ac $k; if ([IO.File]::Exists($p)) { [IO.File]::Delete($p); $weg++ } } }
  # leere Ordner, die dadurch uebrig sind, auch weg (nur unter res_mods\version\skins)
  foreach ($d in @((Join-Path $ac 'res_mods\version\skins'))) {
    if (-not (Test-Path -LiteralPath $d)) { continue }
    $ord = @([IO.Directory]::EnumerateDirectories($d, '*', 'AllDirectories')) | Sort-Object Length -Descending
    foreach ($o in $ord + @($d)) { if (-not [IO.Directory]::EnumerateFileSystemEntries($o).GetEnumerator().MoveNext()) { [IO.Directory]::Delete($o) } }
  }
  Set-Content -LiteralPath $mark -Value $liste -Encoding UTF8
  $sk = @($liste | Where-Object { $_ -like ('mods\version\' + $SKINPAK + '*') }).Count
  return ('' + $liste.Count + ' Dateien geschuetzt, davon ' + $sk + ' Skin-Paket(e) (' + $n + ' neu, ' + $weg + ' alte entfernt)')
}

function Aslain-Schutz {
  # Skin-Pakete, die Aslain aus der Sicherung nach mods\<ver> zurueckgespielt hat: raus, sobald die Skins wieder
  # als Ordner in res_mods liegen (sonst doppelt Platz). Fehlen die Skins in res_mods, bleiben sie liegen.
  if ((Count-StdSkinFiles) -ge 100) {
    foreach ($f in @(Get-ChildItem -LiteralPath $MODS -Recurse -File -Filter ($SKINPAK + '*.wotmod') -ErrorAction SilentlyContinue)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ('Aslain-Rueckspielung aufgeraeumt (Skins liegen wieder in res_mods): ' + (Rel $f.FullName)) }
  }
  $l = @()
  if (Test-Path -LiteralPath (Join-Path $MODS 'skinner.wotmod')) { $l += 'skinner.wotmod' }
  if (Test-Path -LiteralPath $T_NOSTYLE) { $l += $N_NOSTYLE }
  foreach ($f in @(Get-ChildItem -LiteralPath $MODS -File -Filter 'anno.*.wotmod' -ErrorAction SilentlyContinue)) { $l += $f.Name }
  if ((Find-EloZusatz $MODS).Count -gt 0) { foreach ($f in (Find-EloOrig $MODS)) { $l += $f.Name } }
  if ($IS_PRIV) {
    foreach ($f in (Find-Gunmarks $MODS)) { $l += ('app.gunmarks\' + $f.Name) }
    foreach ($e in $SRC_EIG) { foreach ($f in (Find-Eigene $MODS $e)) { $l += $f.Name } }
  }
  try {
    $r = AslainSpiegel $script:WOTDIR $MODS (Split-Path -Leaf $MODS) $l @('skins')
    if ($r -ne 'kein Aslain_custom_mods') { Ok ('Aslain-Schutz: ' + $r + ' (Aslain_custom_mods, kommen nach jedem Aslain-Update automatisch wieder)') }
  } catch { Warn ('Aslain-Schutz ging nicht: ' + $_.Exception.Message) }
}

# --- Private Mods (nur Tobis Kopie): Gunmarks, eigene\*.wotmod ---
function WotmodVer($n) { $mm = [regex]::Match($n, '_(\d+(?:\.\d+)*)\.wotmod$'); if (-not $mm.Success) { return [version]'0.0' }; $p = @($mm.Groups[1].Value.Split('.')); while ($p.Count -lt 2) { $p += '0' }; return [version](($p[0..([Math]::Min(3, $p.Count - 1))]) -join '.') }
function Mod-Prefix([string]$n) { $mm = [regex]::Match($n, '^(.+?)_\d'); if ($mm.Success) { return $mm.Groups[1].Value } return [IO.Path]::GetFileNameWithoutExtension($n) }
function Find-Gunmarks([string]$mods) {
  return @(Get-ChildItem -LiteralPath (Join-Path $mods 'app.gunmarks') -File -Filter 'app.gunmarks.*.wotmod' -ErrorAction SilentlyContinue)
}
function Find-Eigene([string]$mods, $e) {
  $pre = Mod-Prefix $e.Name
  return @(Get-ChildItem -LiteralPath $mods -File -Filter ($pre + '_*.wotmod') -ErrorAction SilentlyContinue) + @(Get-ChildItem -LiteralPath $mods -File -Filter ($pre + '.wotmod') -ErrorAction SilentlyContinue)
}
function Eigene-Status([string]$mods) {
  # 'ja' = alle da und gleich, 'teils', 'nein'
  $da = 0; $gleich = 0
  foreach ($e in $SRC_EIG) {
    $f = @(Find-Eigene $mods $e)
    if ($f.Count -gt 0) { $da++ }
    if ($f.Count -eq 1 -and (Same-File $e.FullName $f[0].FullName)) { $gleich++ }
  }
  return @($da, $gleich)
}

# ---------- Start ----------
if (-not $Gui) {
  Write-Host ''
  Write-Host '  Anno Mods - Installer' -ForegroundColor Cyan
  Write-Host '  Hitzone-Skins Erweiterung (Stufe IV-XI) + Anpassen-Suche + Replay-Aufraeumer + Minimap groesser' -ForegroundColor Cyan
  Write-Host '  Hitzone-Daten: WOTInspector / Armor Inspector (reven86)' -ForegroundColor DarkGray
  Write-Host ''
}

$set = Read-Settings

# Nur neue Version holen (macht das Fenster bei jedem Start)
if ($NurUpdate) { Do-Update -Nur }

if (-not (Test-Path -LiteralPath $SRC_FRIENDS)) {
  Bad "zz_hitzone_friends.wotmod fehlt im Ordner 'dateien'. Bitte die Zip zuerst komplett entpacken (Rechtsklick > Alle extrahieren) und dann 'Anno Mods.exe' im entpackten Ordner starten."
  Done 1
}

# WoT-Ordner bestimmen
$script:WOTDIR = $null
if ($Wot) { if (Is-WotDir $Wot) { $script:WOTDIR = [IO.Path]::GetFullPath($Wot.TrimEnd('\')) } else { Bad "Kein WoT-Ordner: $Wot"; Done 3 } }
elseif ($set['wot'] -and (Is-WotDir $set['wot'])) { $script:WOTDIR = $set['wot'] }
else {
  $found = Find-WotDirs
  if ($found.Count -eq 1) { $script:WOTDIR = $found[0] }
  elseif ($Gui) {
    # Das Fenster fragt selbst (Auswahl bzw. Ordner suchen)
    Emit ('##WOTS ' + ($found -join '|'))
    Warn 'WoT-Ordner nicht eindeutig gefunden, bitte auswaehlen.'
    Done 3
  }
  elseif ($found.Count -gt 1) {
    Say 'Mehrere WoT-Ordner gefunden:'
    for ($i = 0; $i -lt $found.Count; $i++) { Say ("  {0} = {1}" -f ($i + 1), $found[$i]) }
    $a = Read-Host 'Nummer waehlen'
    if ($a -match '^\d+$' -and [int]$a -ge 1 -and [int]$a -le $found.Count) { $script:WOTDIR = $found[[int]$a - 1] }
  }
  while (-not $script:WOTDIR) {
    $a = (Read-Host 'WoT-Ordner eingeben (der Ordner mit WorldOfTanks.exe, z.B. C:\Games\World_of_Tanks_EU)').Trim().Trim('"')
    if (Is-WotDir $a) { $script:WOTDIR = [IO.Path]::GetFullPath($a.TrimEnd('\')) } else { Warn 'Dort gibt es keine paths.xml / keinen mods-Ordner. Nochmal.' }
  }
}
$set['wot'] = $script:WOTDIR; Save-Settings $set

$MODS = Get-ModsDir $script:WOTDIR
if (-not $MODS) { Bad 'Kein Mod-Ordner gefunden (mods\<Version>). Ist WoT richtig installiert?'; Done 1 }
$SK = Join-Path $MODS 'skinner'
$T_FRIENDS = Join-Path $SK $N_FRIENDS
$T_T832    = Join-Path $SK $N_T832
$T_NOSTYLE = Join-Path $MODS $N_NOSTYLE
if ($Aktion -ne 'status') {
  Say ("WoT-Ordner:  " + $script:WOTDIR)
  Say ("Mod-Ordner:  " + (Rel $MODS) + "   (laut paths.xml, den laedt das Spiel)")
  if (-not $Gui) { Write-Host '' }
}

# ---------- Anpassen-Suche / Replay-Aufraeumer ----------
function Find-Anno([string]$mods) {
  return @(Get-ChildItem -LiteralPath $mods -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'anno.c11n_search_*.wotmod' -or $_.Name -like 'tobi.c11n_search_*.wotmod' })
}
function Find-Replays([string]$mods) {
  return @(Get-ChildItem -LiteralPath $mods -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'anno.replays_*.wotmod' })
}
function Find-Minimap([string]$mods) {
  return @(Get-ChildItem -LiteralPath $mods -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'anno.minimap_*.wotmod' })
}
# Faktor steht in <WoT>\mods\configs\anno_minimap.json (liest die Mod beim Spielstart)
function MM-CfgPath { return (Join-Path (Join-Path (Join-Path $script:WOTDIR 'mods') 'configs') 'anno_minimap.json') }
function Norm-Faktor([string]$f) {
  $f = ('' + $f).Trim().Replace(',', '.')
  $d = 0.0
  if (-not [double]::TryParse($f, [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture, [ref]$d)) { return '' }
  if ($d -lt 0.5) { $d = 0.5 }; if ($d -gt 3.0) { $d = 3.0 }
  return $d.ToString('0.0#', [Globalization.CultureInfo]::InvariantCulture)
}
function Get-MMFaktor {
  $p = MM-CfgPath
  if (Test-Path -LiteralPath $p) {
    try { $j = Get-Content -LiteralPath $p -Raw | ConvertFrom-Json; $f = Norm-Faktor ('' + $j.faktor); if ($f) { return $f } } catch {}
  }
  return ''
}
function Set-MMFaktor([string]$f) {
  $p = MM-CfgPath
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $p) | Out-Null
  [IO.File]::WriteAllText($p, ('{' + "`n" + '  "faktor": ' + $f + "`n" + '}' + "`n"), (New-Object Text.UTF8Encoding($false)))
}
# Replay-Aufraeumer: Faktor steht in <WoT>\replay_aufraeumer\einstellungen.txt (FAKTOR_SCHADEN / FAKTOR_SPOTTING)
function RA-CfgPath { return (Join-Path (Join-Path $script:WOTDIR 'replay_aufraeumer') 'einstellungen.txt') }
function Norm-RAFaktor([string]$f) {
  $f = ('' + $f).Trim().TrimEnd('x').Replace(',', '.')
  $d = 0.0
  if (-not [double]::TryParse($f, [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture, [ref]$d)) { return '' }
  if ($d -lt 0.25) { $d = 0.25 }; if ($d -gt 5.0) { $d = 5.0 }
  return $d.ToString('0.0#', [Globalization.CultureInfo]::InvariantCulture)
}
function Get-RAFaktor {
  $p = RA-CfgPath
  if (Test-Path -LiteralPath $p) {
    foreach ($l in [IO.File]::ReadAllLines($p)) {
      $m = [regex]::Match($l, '^\s*FAKTOR_SCHADEN\s*=\s*(.+)$')
      if ($m.Success) { return (Norm-RAFaktor $m.Groups[1].Value) }
    }
  }
  return ''
}
function Set-RAFaktor([string]$f) {
  # setzt FAKTOR_SCHADEN und FAKTOR_SPOTTING, alle anderen Einstellungen bleiben wie sie sind
  $p = RA-CfgPath
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $p) | Out-Null
  $lines = New-Object Collections.Generic.List[string]
  if (Test-Path -LiteralPath $p) { foreach ($l in [IO.File]::ReadAllLines($p)) { $lines.Add($l) } }
  else { $lines.Add('# Einstellungen Replay-Aufraeumer. Zahlen mit Punkt oder Komma, ja/nein.'); $lines.Add('') }
  foreach ($k in @('FAKTOR_SCHADEN', 'FAKTOR_SPOTTING')) {
    $done = $false
    for ($i = 0; $i -lt $lines.Count; $i++) {
      if ($lines[$i] -match ('^\s*' + $k + '\s*=')) { $lines[$i] = $k + ' = ' + $f; $done = $true }
    }
    if (-not $done) {
      if ($k -eq 'FAKTOR_SCHADEN') { $lines.Add('# Random behalten, wenn eigener Schaden >= Faktor x eigene HP') }
      else { $lines.Add('# Random behalten, wenn Aufklaerungs- + Kettenschaden >= Faktor x eigene HP') }
      $lines.Add($k + ' = ' + $f); $lines.Add('')
    }
  }
  [IO.File]::WriteAllLines($p, $lines.ToArray(), (New-Object Text.UTF8Encoding($false)))
}
function Has-Gameface([string]$mods) {
  return [bool](Get-ChildItem -LiteralPath $mods -Recurse -File -Filter 'net.openwg.gameface_*.wotmod' -ErrorAction SilentlyContinue | Select-Object -First 1)
}
function JN([bool]$b) { if ($b) { return 'ja' } return 'nein' }

# ================= STATUS (fuer das Fenster) =================
if ($Aktion -eq 'status') {
  Emit ('##S wot=' + $script:WOTDIR)
  Emit ('##S mods=' + (Rel $MODS))
  Emit ('##S version=' + (Local-Version))
  $c = Count-StdSkins
  Emit ('##S hitzone=' + (JN ($c -gt 0)))
  Emit ('##S hitzone_anzahl=' + $c)
  Emit ('##S nostyle=' + (JN (Test-Path -LiteralPath $T_NOSTYLE)))
  Emit ('##S protanki=' + (JN (Has-ProTanki)))
  $an = @(Find-Anno $MODS)
  Emit ('##S anpassen=' + (JN ($an.Count -gt 0)))
  Emit ('##S anpassen_aktuell=' + (JN ($an.Count -eq 1 -and $SRC_ANNO -and $an[0].Name -eq $SRC_ANNO.Name)))
  Emit ('##S anpassen_da=' + (JN ([bool]$SRC_ANNO)))
  Emit ('##S gameface=' + (JN (Has-Gameface $MODS)))
  $rp = @(Find-Replays $MODS)
  Emit ('##S replays=' + (JN ($rp.Count -gt 0)))
  Emit ('##S replays_aktuell=' + (JN ($rp.Count -eq 1 -and $SRC_REPL -and (Same-File $SRC_REPL.FullName $rp[0].FullName))))
  Emit ('##S replays_da=' + (JN ([bool]$SRC_REPL)))
  $rf = Get-RAFaktor; if (-not $rf) { $rf = $set['replays_faktor'] }
  if ($rf) { Emit ('##S replays_faktor=' + $rf) }
  $mm = @(Find-Minimap $MODS)
  Emit ('##S minimap=' + (JN ($mm.Count -gt 0)))
  Emit ('##S minimap_aktuell=' + (JN ($mm.Count -eq 1 -and $SRC_MM -and (Same-File $SRC_MM.FullName $mm[0].FullName))))
  Emit ('##S minimap_da=' + (JN ([bool]$SRC_MM)))
  $mf = Get-MMFaktor; if (-not $mf) { $mf = $set['minimap_faktor'] }
  if ($mf) { Emit ('##S minimap_faktor=' + $mf) }
  $ez = @(Find-EloZusatz $MODS); $eo = @(Find-EloOrig $MODS)
  Emit ('##S elo=' + (JN ($ez.Count -gt 0 -and $eo.Count -gt 0)))
  Emit ('##S elo_aktuell=' + (JN ($ez.Count -eq 1 -and $eo.Count -eq 1 -and $SRC_ELO -and (Same-File $SRC_ELO.FullName $ez[0].FullName))))
  Emit ('##S elo_da=' + (JN ([bool]$SRC_ELO)))
  Emit ('##S privat=' + (JN $IS_PRIV))
  if ($IS_PRIV) {
    $gm = @(Find-Gunmarks $MODS)
    Emit ('##S gunmarks=' + (JN ($gm.Count -gt 0)))
    Emit ('##S gunmarks_aktuell=' + (JN ($gm.Count -eq 1 -and $SRC_GM -and $gm[0].Name -eq $SRC_GM.Name)))
    Emit ('##S gunmarks_da=' + (JN ([bool]$SRC_GM)))
    $es = Eigene-Status $MODS
    Emit ('##S eigene=' + (JN ($es[0] -gt 0)))
    Emit ('##S eigene_aktuell=' + (JN ($SRC_EIG.Count -gt 0 -and $es[1] -eq $SRC_EIG.Count)))
    Emit ('##S eigene_da=' + (JN ($SRC_EIG.Count -gt 0)))
    Emit ('##S eigene_namen=' + (($SRC_EIG | ForEach-Object { Mod-Prefix $_.Name }) -join ', '))
  }
  foreach ($k in @('hitzone', 'anpassen', 'replays', 'minimap', 'elo', 'gunmarks', 'eigene', 'verknuepfung')) { if ($set[$k]) { Emit ('##S wahl_' + $k + '=' + $set[$k]) } }
  Done 0
}

if (-not $Aktion) {
  if ($Gui) { Bad 'Keine Aktion angegeben.'; Done 1 }
  $relInfo = Get-LatestRelease
  if (Is-Newer $relInfo) {
    Say ('  NEU: Version ' + ('' + $relInfo.tag_name).TrimStart('v') + ' ist auf GitHub verfuegbar  ->  4 waehlen') 'Cyan'
    Write-Host ''
  }
  Write-Host '  1 = Installieren / Reparieren   (holt vorher automatisch die neueste Version; nach Aslain oder WoT-Patch einfach wieder 1)'
  Write-Host '  2 = Nur pruefen (aendert nichts)'
  Write-Host '  3 = Entfernen'
  Write-Host '  4 = Auf neue Version pruefen und aktualisieren (GitHub)'
  Write-Host '  0 = Beenden'
  $a = Read-Host 'Auswahl [1]'
  switch ($a.Trim()) { '' { $Aktion = 'installieren' } '1' { $Aktion = 'installieren' } '2' { $Aktion = 'pruefen' } '3' { $Aktion = 'entfernen' } '4' { $Aktion = 'update' } default { exit 0 } }
}
$Aktion = $Aktion.ToLower()
Say ("Aktion: " + $Aktion)
$lv = Local-Version
if ($lv) { Say ("Version:     " + $lv) }
if ($Aktion -eq 'update') { Do-Update }
if ($Aktion -eq 'installieren' -and -not $OhneUpdate) {
  $relAuto = Get-LatestRelease
  if (Is-Newer $relAuto) { Say ('Neue Version ' + ('' + $relAuto.tag_name).TrimStart('v') + ' auf GitHub gefunden, wird zuerst geladen ...') 'Cyan'; Do-Update -Auto }
  elseif (-not $relAuto) { Warn 'GitHub nicht erreichbar, installiere die vorhandene Version.' }
  else { Ok 'Neueste Version ist schon da.' }
}

# ProTanki-Hitzone-Pack vorhanden bzw. Zip da? (Download erst beim Installieren, wenn Hitzone gewaehlt ist)
$ptZip = Find-ProTankiZip
$ptMode = (Has-ProTanki) -or [bool]$ptZip
$emets = @(Get-ChildItem -LiteralPath $SK -Filter '*_scrpts.wotmod' -File -ErrorAction SilentlyContinue)

# ================= ENTFERNEN =================
if ($Aktion -eq 'entfernen') {
  Wait-WotClosed
  $n = 0
  foreach ($f in (Find-Anno $MODS)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ("entfernt: " + (Rel $f.FullName)); $n++ }
  foreach ($f in (Find-Replays $MODS)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ("entfernt: " + (Rel $f.FullName)); $n++ }
  foreach ($f in (Find-Minimap $MODS)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ("entfernt: " + (Rel $f.FullName)); $n++ }
  foreach ($p in @($T_FRIENDS, $T_T832, $T_NOSTYLE)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force; Ok ("entfernt: " + (Rel $p)); $n++ } }
  foreach ($x in (Find-Extra $MODS @())) { if ($x.Own) { Remove-Item -LiteralPath $x.Path -Force; Ok ("entfernt: " + (Rel $x.Path)); $n++ } }
  $ns = Remove-StdSkins
  if ($ns -gt 0) { Ok ("entfernt: " + $ns + " Panzer-Ordner der Erweiterung aus " + (Rel (Std-Dir))); $n += $ns }
  foreach ($f in (Find-EloZusatz $MODS)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ("entfernt: " + (Rel $f.FullName)); $n++ }
  if ($set['elo'] -eq 'ja') { foreach ($f in (Find-EloOrig $MODS)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ("entfernt: " + (Rel $f.FullName)); $n++ } }
  if ($n -eq 0) { Say 'Nichts zu entfernen.' }
  if ($IS_PRIV) {
    foreach ($f in (Find-Gunmarks $MODS)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ("entfernt: " + (Rel $f.FullName)); $n++ }
    foreach ($e in $SRC_EIG) { foreach ($f in (Find-Eigene $MODS $e)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ("entfernt: " + (Rel $f.FullName)); $n++ } }
  }
  Aslain-Schutz
  Say 'Das ProTanki-Hitzone-Pack selbst bleibt unveraendert. Die Anpassen-Suche, der Replay-Aufraeumer und Minimap groesser sind ebenfalls entfernt.'
  Say 'Deine Replays bleiben so einsortiert, wie sie sind (nichts geloescht). Zurueck: replay_aufraeumer\Replays_aufraeumen.bat --rueckgaengig'
  Done 0
}

# ================= PRUEFEN =================
if ($Aktion -eq 'pruefen') {
  $prob = 0
  if (Get-Process -Name 'WorldOfTanks' -ErrorAction SilentlyContinue) { Warn 'WoT laeuft gerade (zum Installieren/Reparieren vorher schliessen).' }
  if ($set['hitzone'] -eq 'nein') {
    Say '  info    Hitzone-Skins abgewaehlt (nicht installiert)'
  } elseif ($ptMode) {
    if (Has-ProTanki) { Ok ("ProTanki-Hitzone-Pack: " + (Rel (Join-Path $MODS 'skinner.wotmod')) + " + " + (Rel (Std-Dir))) }
    else { Warn ("ProTanki-Hitzone-Pack noch nicht installiert (Zip gefunden: " + $ptZip.Name + ") - 1 = Installieren waehlen"); $prob++ }
    $c = Count-StdSkins
    if ($c -gt 0) { Ok ("Hitzone-Erweiterung: " + $c + " Panzer in " + (Rel (Std-Dir))) } else { Bad 'Hitzone-Erweiterung nicht installiert'; $prob++ }
    foreach ($p in @($T_FRIENDS, $T_T832)) { if (Test-Path -LiteralPath $p) { Warn ((Rel $p) + " ist im ProTanki-Modus ueberfluessig (Reparieren entfernt es)"); $prob++ } }
  } else {
    Bad ("ProTanki-Hitzone-Pack fehlt (kein skinner.wotmod in " + (Rel $MODS) + ", keine Zip gefunden) - 1 = Installieren laedt es herunter"); $prob++
  }
  if ($emets.Count -gt 0) { Warn ("alte Emets-Skins liegen noch in " + (Rel $SK) + " (1 = Installieren raeumt sie weg)"); $prob++ }
  $hzDa = (Count-StdSkins) -gt 0
  if (Test-Path -LiteralPath $T_NOSTYLE) { Ok ("Tarnungs-Entferner: " + (Rel $T_NOSTYLE)) }
  elseif ($hzDa) { Warn ("Tarnungs-Entferner fehlt (" + $N_NOSTYLE + "), gehoert zur Hitzone-Erweiterung"); $prob++ }
  $extra = Find-Extra $MODS @($T_NOSTYLE)
  foreach ($x in $extra) { if ($x.Own) { continue }; Warn ("doppeltes Hitzone-Paket: " + (Rel $x.Path)); $prob++ }
  $an = @(Find-Anno $MODS)
  if ($an.Count -eq 0) { Say ("  info    Anpassen-Suche nicht installiert (optional)") }
  elseif ($an.Count -gt 1) { Warn ("Anpassen-Suche mehrfach installiert: " + (($an | ForEach-Object { $_.Name }) -join ', ')); $prob++ }
  elseif ($SRC_ANNO -and $an[0].Name -ne $SRC_ANNO.Name) { Warn ("Anpassen-Suche: " + $an[0].Name + " ist eine andere Version als " + $SRC_ANNO.Name); $prob++ }
  else {
    Ok ("installiert: " + (Rel $an[0].FullName))
    if (-not (Has-Gameface $MODS)) { Warn 'Anpassen-Suche braucht net.openwg.gameface (Aslain-Modpack), das fehlt'; $prob++ }
  }
  $rp = @(Find-Replays $MODS)
  if ($rp.Count -eq 0) { Say ("  info    Replay-Aufraeumer nicht installiert (optional)") }
  elseif ($rp.Count -gt 1) { Warn ("Replay-Aufraeumer mehrfach installiert: " + (($rp | ForEach-Object { $_.Name }) -join ', ')); $prob++ }
  elseif ($SRC_REPL -and -not (Same-File $SRC_REPL.FullName $rp[0].FullName)) { Warn ("Replay-Aufraeumer: " + $rp[0].Name + " ist eine andere Version als im Installer"); $prob++ }
  else { Ok ("installiert: " + (Rel $rp[0].FullName)) }
  $mm = @(Find-Minimap $MODS)
  if ($mm.Count -eq 0) { Say ("  info    Minimap groesser nicht installiert (optional)") }
  elseif ($mm.Count -gt 1) { Warn ("Minimap groesser mehrfach installiert: " + (($mm | ForEach-Object { $_.Name }) -join ', ')); $prob++ }
  elseif ($SRC_MM -and -not (Same-File $SRC_MM.FullName $mm[0].FullName)) { Warn ("Minimap groesser: " + $mm[0].Name + " ist eine andere Version als im Installer"); $prob++ }
  else { $mf = Get-MMFaktor; Ok ("installiert: " + (Rel $mm[0].FullName) + $(if ($mf) { " (Faktor " + $mf + ")" } else { '' })) }
  $ez = @(Find-EloZusatz $MODS); $eo = @(Find-EloOrig $MODS)
  if ($ez.Count -eq 0) { Say ("  info    ELO-Rechner nicht installiert (optional)") }
  elseif ($eo.Count -eq 0) { Warn 'ELO-Rechner: der Zusatz ist da, aber CalculationElo selbst fehlt (Installieren laedt es von wgmods)'; $prob++ }
  elseif ($eo.Count -gt 1) { Warn ("CalculationElo mehrfach installiert: " + (($eo | ForEach-Object { $_.Name }) -join ', ')); $prob++ }
  elseif ($SRC_ELO -and -not (Same-File $SRC_ELO.FullName $ez[0].FullName)) { Warn ("ELO-Zusatz: " + $ez[0].Name + " ist eine andere Version als im Installer"); $prob++ }
  else { Ok ("installiert: " + (Rel $eo[0].FullName) + " + " + $ez[0].Name) }
  if ($IS_PRIV) {
    $gm = @(Find-Gunmarks $MODS)
    if ($gm.Count -eq 0) { Say ("  info    Gunmarks nicht installiert") }
    elseif ($gm.Count -gt 1) { Warn ("Gunmarks mehrfach installiert: " + (($gm | ForEach-Object { $_.Name }) -join ', ')); $prob++ }
    elseif ($SRC_GM -and $gm[0].Name -ne $SRC_GM.Name) { Warn ("Gunmarks: " + $gm[0].Name + " ist eine andere Version als " + $SRC_GM.Name); $prob++ }
    else { Ok ("installiert: " + (Rel $gm[0].FullName)) }
    foreach ($e in $SRC_EIG) {
      $f = @(Find-Eigene $MODS $e)
      if ($f.Count -eq 0) { Say ("  info    " + $e.Name + " nicht installiert") }
      elseif ($f.Count -gt 1) { Warn ((Mod-Prefix $e.Name) + " mehrfach installiert: " + (($f | ForEach-Object { $_.Name }) -join ', ')); $prob++ }
      elseif (-not (Same-File $e.FullName $f[0].FullName)) { Warn ($f[0].Name + " ist eine andere Version als " + $e.Name); $prob++ }
      else { Ok ("installiert: " + (Rel $f[0].FullName)) }
    }
  }
  Write-Host ''
  if ($prob -eq 0) { Say 'Alles in Ordnung.' 'Green' } else { Say ("" + $prob + " Problem(e) gefunden. Einfach 'Installieren' klicken (Konsole: 1 = Installieren / Reparieren).") 'Yellow' }
  Done 0
}

# ================= INSTALLIEREN / REPARIEREN =================
if ($Aktion -ne 'installieren') { Bad "Unbekannte Aktion: $Aktion"; Done 1 }
Wait-WotClosed

# Ja/Nein-Wahl: Parameter > (im Fenster: gemerkte Wahl) > Frage in der Konsole. Wird gemerkt.
function Get-Wahl([string]$param, [string]$key, [string]$def, [string[]]$info, [string]$frage) {
  $w = $param.ToLower()
  if ($w -in @('ja', 'nein', 'j', 'n')) { return $w.StartsWith('j') }
  if ($set[$key] -in @('ja', 'nein')) { $def = $set[$key].Substring(0, 1) }
  if ($Gui) { return ($def -eq 'j') }
  Write-Host ''
  foreach ($l in $info) { Write-Host $l }
  $a = (Read-Host ($frage + " j/n [" + $def + "]")).Trim().ToLower()
  if (-not $a) { $a = $def }
  return $a.StartsWith('j')
}
# Hitzone-Skins (mit Tarnungs-Entferner), Standard ja
$useHz = Get-Wahl $Hitzone 'hitzone' 'j' @('Hitzone-Skins Erweiterung: Trefferzonen beim Anvisieren fuer alle Panzer, die im ProTanki-Pack fehlen.',
  '(Dazu gehoert automatisch: Tarnung eines GEGNERS beim Anvisieren ausblenden, damit die Zonen sichtbar sind.)') 'Hitzone-Skins installieren?'
$set['hitzone'] = JN $useHz; Save-Settings $set
# Anpassen-Suche, Standard ja
$useAnno = $false
if ($SRC_ANNO) {
  $useAnno = Get-Wahl $Anpassen 'anpassen' 'j' @('Anpassen-Suche: Suchfeld in der Garage unter "Anpassen" (2D-Stile, Tarnungen, Embleme usw. nach Namen filtern).') 'Anpassen-Suche installieren?'
  $set['anpassen'] = JN $useAnno; Save-Settings $set
}
# Replay-Aufraeumer, Standard beim ersten Mal: nein
$useRepl = $false
if ($SRC_REPL) {
  $useRepl = Get-Wahl $Replays 'replays' 'n' @(
    'Replay-Aufraeumer: sortiert deinen replays-Ordner automatisch (beim Spielstart und nach jedem Gefecht).',
    '  - Ordner nach Modus: Random\<Panzer>, Bollwerk, Vorstoss, Onslaught, Turnier usw., lesbare Dateinamen',
    '  - Random: schwache Gefechte (unter Faktor x eigene HP Schaden bzw. Aufklaerung, Standard 1,25), Stufe I-IV, Event-Modi',
    '    und Replays alter Spielversionen kommen nach replays\aussortiert bzw. replays\alte_version',
    '  - Ace, Orden, Erfolgsmarkierungen und die letzten 7 Tage bleiben immer',
    '  - Es wird NIE etwas geloescht. Aussortiertes loeschst du selbst, wenn du willst.',
    '  - Einstellungen: <WoT>\replay_aufraeumer\einstellungen.txt') 'Replay-Aufraeumer installieren?'
  $set['replays'] = JN $useRepl; Save-Settings $set
  if ($useRepl) {
    # Faktor nur setzen, wenn er ausdruecklich mitgegeben wird; sonst bleibt, was in einstellungen.txt steht
    $raFaktor = Norm-RAFaktor $ReplayFaktor
    if (-not $raFaktor -and -not $Gui -and -not $Replays) {
      $cur = Get-RAFaktor; if (-not $cur) { $cur = '1.25' }
      $a = Read-Host ('Replay behalten ab wieviel x eigene HP Schaden/Aufklaerung? (z.B. 0,75 / 1 / 1,25 / 1,5 / 2) [' + $cur.Replace('.', ',') + ']')
      $raFaktor = Norm-RAFaktor $a
    }
    if ($raFaktor) { $set['replays_faktor'] = $raFaktor; Save-Settings $set }
  }
}
# Minimap groesser, Standard beim ersten Mal: nein
$useMM = $false; $mmFaktor = ''
if ($SRC_MM) {
  $useMM = Get-Wahl $Minimap 'minimap' 'n' @(
    'Minimap groesser: macht die Minimap im Gefecht um einen festen Faktor groesser, auch ueber die groesste Spielstufe hinaus.',
    '  - Die Tasten fuer groesser/kleiner (+/-) aus den WoT-Einstellungen gelten weiter, der Faktor kommt oben drauf.',
    '  - Im Gefecht: Strg+Alt halten und links oben in der Minimap mit der Maus ziehen. Die Groesse wird gespeichert.',
    '  - Bleibt unten rechts, passt sich der Bildschirmgroesse an (wird nie groesser als der freie Platz).',
    '  - Nur Groesse, keine Zusatzinfos.') 'Minimap groesser installieren?'
  $set['minimap'] = JN $useMM; Save-Settings $set
  if ($useMM) {
    $mmFaktor = Norm-Faktor $MinimapFaktor
    if (-not $mmFaktor) { $mmFaktor = Get-MMFaktor }
    if (-not $mmFaktor) { $mmFaktor = Norm-Faktor $set['minimap_faktor'] }
    if (-not $mmFaktor -and -not $Gui) {
      $a = Read-Host 'Faktor fuer die Minimap (1,25 / 1,5 / 1,75 / 2) [1,5]'
      $mmFaktor = Norm-Faktor $a
    }
    if (-not $mmFaktor) { $mmFaktor = '1.5' }
    $set['minimap_faktor'] = $mmFaktor; Save-Settings $set
  }
}
# ELO-Rechner, Standard beim ersten Mal: nein
$useElo = $false
if ($SRC_ELO) {
  $useElo = Get-Wahl $Elo 'elo' 'n' @(
    'ELO-Rechner: CalculationElo von _Under_Pressure_ (wgmods.net/7415) zeigt im Festungsgefecht, wie sich die Clan-ELO aendert.',
    '  - Das Original wird beim Installieren direkt von wgmods.net geladen.',
    '  - Dazu unser Zusatz: Stufe XI zaehlt als 10er-ELO, und die letzten ELO-Werte werden gemerkt, wenn die Wargaming-API haengt.') 'ELO-Rechner installieren?'
  $set['elo'] = JN $useElo; Save-Settings $set
}
# Private Mods (nur Tobis Kopie), Standard ja
$useGM = $false; $useEig = $false
if ($IS_PRIV -and $SRC_GM) {
  $useGM = Get-Wahl $Gunmarks 'gunmarks' 'j' @('Gunmarks: Marks of Excellence (wgmods.net 7979).') 'Gunmarks installieren?'
  $set['gunmarks'] = JN $useGM; Save-Settings $set
}
if ($IS_PRIV -and $SRC_EIG.Count -gt 0) {
  $useEig = Get-Wahl $Eigene 'eigene' 'j' @('Eigene Mods: ' + (($SRC_EIG | ForEach-Object { $_.Name }) -join ', ')) 'Eigene Mods installieren?'
  $set['eigene'] = JN $useEig; Save-Settings $set
}
if (-not $Gui) { Write-Host '' }

# ProTanki-Pack nur noetig, wenn Hitzone gewaehlt ist
$skipHz = -not $useHz
if ($useHz) {
  if (-not $ptZip -and -not (Has-ProTanki)) { $ptZip = Download-ProTanki; $ptMode = (Has-ProTanki) -or [bool]$ptZip }
  if ($ptMode) { Ok 'Grund-Skins: ProTanki-Hitzone-Pack' }
  else {
    Warn ("Das ProTanki-Hitzone-Pack ist nicht da, und der automatische Download hat nicht geklappt.")
    Say ('          Bitte auf ' + $PTURL)
    Say  '          "Hit_Zones_By_ProTanki.zip" selbst herunterladen (in den Downloads-Ordner) und den Installer nochmal starten.'
    Say  '          Die Hitzone-Erweiterung wird diesmal uebersprungen.'
    $skipHz = $true
  }
}
if ($skipHz -and -not $useAnno -and -not $useRepl -and -not $useMM -and -not $useElo -and -not $useGM -and -not $useEig -and $useHz) { Bad 'Nichts zu installieren.'; Done 1 }
# Tarnungs-Entferner gehoert fest zur Hitzone-Erweiterung
$useNostyle = -not $skipHz

$fehler = 0
try {
  # 0) Anpassen-Suche
  foreach ($f in (Find-Anno $MODS)) {
    if ($useAnno -and $f.Name -eq $SRC_ANNO.Name) { continue }
    Remove-Item -LiteralPath $f.FullName -Force; Ok ("alte/abgewaehlte Anpassen-Suche entfernt: " + $f.Name)
  }
  if ($useAnno) {
    $tA = Join-Path $MODS $SRC_ANNO.Name
    if (Same-File $SRC_ANNO.FullName $tA) { Ok ("schon aktuell: " + (Rel $tA)) }
    else { Copy-Item -LiteralPath $SRC_ANNO.FullName -Destination $tA -Force; Ok ("installiert: " + (Rel $tA)) }
    if (-not (Has-Gameface $MODS)) { Warn 'Die Anpassen-Suche braucht net.openwg.gameface (im Aslain-Modpack dabei), das fehlt im Mod-Ordner.' }
  }
  # 0b) Replay-Aufraeumer
  foreach ($f in (Find-Replays $MODS)) {
    if ($useRepl -and $f.Name -eq $SRC_REPL.Name) { continue }
    Remove-Item -LiteralPath $f.FullName -Force; Ok ("alter/abgewaehlter Replay-Aufraeumer entfernt: " + $f.Name)
  }
  if ($useRepl) {
    $tR = Join-Path $MODS $SRC_REPL.Name
    if (Same-File $SRC_REPL.FullName $tR) { Ok ("schon aktuell: " + (Rel $tR)) }
    else { Copy-Item -LiteralPath $SRC_REPL.FullName -Destination $tR -Force; Ok ("installiert: " + (Rel $tR)) }
    # PC-Programm (Einstellungen, Rueckgaengig) nach <WoT>\replay_aufraeumer\ - einstellungen.txt und cache bleiben
    $raT = Join-Path $script:WOTDIR 'replay_aufraeumer'
    New-Item -ItemType Directory -Force -Path $raT | Out-Null
    if (Test-Path -LiteralPath $SRC_RA_DIR) {
      foreach ($f in (Get-ChildItem -LiteralPath $SRC_RA_DIR -File)) { Copy-Item -LiteralPath $f.FullName -Destination (Join-Path $raT $f.Name) -Force }
    }
    if ($raFaktor) { Set-RAFaktor $raFaktor; Ok ("Replay-Aufraeumer: behalten ab " + $raFaktor + "x eigene HP (" + (Rel (RA-CfgPath)) + ")") }
    Ok ("Replay-Aufraeumer: Einstellungen und Rueckgaengig in " + (Rel $raT) + " (sortiert beim naechsten Spielstart)")
  }
  # 0c) Minimap groesser
  foreach ($f in (Find-Minimap $MODS)) {
    if ($useMM -and $f.Name -eq $SRC_MM.Name) { continue }
    Remove-Item -LiteralPath $f.FullName -Force; Ok ("alte/abgewaehlte Minimap-Mod entfernt: " + $f.Name)
  }
  if ($useMM) {
    $tM = Join-Path $MODS $SRC_MM.Name
    if (Same-File $SRC_MM.FullName $tM) { Ok ("schon aktuell: " + (Rel $tM)) }
    else { Copy-Item -LiteralPath $SRC_MM.FullName -Destination $tM -Force; Ok ("installiert: " + (Rel $tM)) }
    Set-MMFaktor $mmFaktor
    Ok ("Minimap-Faktor " + $mmFaktor + " (" + (Rel (MM-CfgPath)) + ")")
  }
  # 0e) ELO-Rechner: Original von wgmods + unser Zusatz
  if ($SRC_ELO) {
    foreach ($f in (Find-EloZusatz $MODS)) {
      if ($useElo -and $f.Name -eq $SRC_ELO.Name) { continue }
      Remove-Item -LiteralPath $f.FullName -Force; Ok ("alter/abgewaehlter ELO-Zusatz entfernt: " + $f.Name)
    }
    if ($useElo) {
      $eloQ = Get-EloOriginal
      if (-not $eloQ) {
        Warn 'CalculationElo konnte nicht von wgmods.net geladen werden (Internet?). Der ELO-Rechner wird diesmal uebersprungen.'
      } else {
        foreach ($f in (Find-EloOrig $MODS)) {
          if ($f.Name -eq $eloQ.Name -and (Same-File $eloQ.FullName $f.FullName)) { continue }
          Remove-Item -LiteralPath $f.FullName -Force; Ok ("andere CalculationElo-Version entfernt: " + $f.Name)
        }
        $tO = Join-Path $MODS $eloQ.Name
        if (Same-File $eloQ.FullName $tO) { Ok ("schon aktuell: " + (Rel $tO)) }
        else { Copy-Item -LiteralPath $eloQ.FullName -Destination $tO -Force; Ok ("installiert: " + (Rel $tO) + " (Original von wgmods.net)") }
        Install-EloAbh $MODS (Split-Path -Parent $eloQ.FullName)
        $tZ = Join-Path $MODS $SRC_ELO.Name
        if (Same-File $SRC_ELO.FullName $tZ) { Ok ("schon aktuell: " + (Rel $tZ)) }
        else { Copy-Item -LiteralPath $SRC_ELO.FullName -Destination $tZ -Force; Ok ("installiert: " + (Rel $tZ) + " (XI = 10er-ELO, ELO-Werte merken)") }
      }
    } elseif ($set['elo'] -eq 'nein' -and $Elo) {
      # ausdruecklich abgewaehlt: auch das Original entfernen
      foreach ($f in (Find-EloOrig $MODS)) { Remove-Item -LiteralPath $f.FullName -Force; Ok ("abgewaehlt, entfernt: " + $f.Name) }
    }
  }
  # 0d) Private Mods (nur Tobis Kopie)
  if ($IS_PRIV -and $SRC_GM) {
    $gmZiel = Join-Path $MODS 'app.gunmarks'
    foreach ($f in (Find-Gunmarks $MODS)) {
      if ($useGM -and $f.Name -eq $SRC_GM.Name) { continue }
      Remove-Item -LiteralPath $f.FullName -Force; Ok ("alte/abgewaehlte Gunmarks entfernt: " + $f.Name)
    }
    if ($useGM) {
      New-Item -ItemType Directory -Force -Path $gmZiel | Out-Null
      $tG = Join-Path $gmZiel $SRC_GM.Name
      if (Same-File $SRC_GM.FullName $tG) { Ok ("schon aktuell: " + (Rel $tG)) }
      else { Copy-Item -LiteralPath $SRC_GM.FullName -Destination $tG -Force; Ok ("installiert: " + (Rel $tG)) }
      Get-ChildItem -LiteralPath $SRC_GM.DirectoryName -Filter 'README*' -File -ErrorAction SilentlyContinue | Copy-Item -Destination $gmZiel -Force
      # gameface (braucht Gunmarks): nur nehmen, wenn keine gleich neue oder neuere da ist
      if ($SRC_GF) {
        $gfDa = @(Get-ChildItem -LiteralPath $MODS -Recurse -File -Filter 'net.openwg.gameface_*.wotmod' -ErrorAction SilentlyContinue)
        $besteDa = $gfDa | Sort-Object { WotmodVer $_.Name } -Descending | Select-Object -First 1
        if (-not $besteDa -or (WotmodVer $SRC_GF.Name) -gt (WotmodVer $besteDa.Name)) {
          $gfZiel = Join-Path $MODS 'net.openwg'
          New-Item -ItemType Directory -Force -Path $gfZiel | Out-Null
          Copy-Item -LiteralPath $SRC_GF.FullName -Destination (Join-Path $gfZiel $SRC_GF.Name) -Force
          $bakG = Join-Path (Join-Path $script:WOTDIR 'hitzone_backup') ('gameface_' + (Get-Date -Format 'yyyy-MM-dd_HHmmss'))
          foreach ($f in $gfDa) { New-Item -ItemType Directory -Force -Path $bakG | Out-Null; Move-Item -LiteralPath $f.FullName -Destination (Join-Path $bakG $f.Name) -Force }
          Ok ("gameface " + $SRC_GF.Name + " installiert (braucht Gunmarks und die Anpassen-Suche)")
        }
      }
    }
  }
  if ($IS_PRIV -and $SRC_EIG.Count -gt 0) {
    foreach ($e in $SRC_EIG) {
      foreach ($f in (Find-Eigene $MODS $e)) {
        if ($useEig -and $f.Name -eq $e.Name) { continue }
        Remove-Item -LiteralPath $f.FullName -Force; Ok ("alte/abgewaehlte Version entfernt: " + $f.Name)
      }
      if ($useEig) {
        $tE = Join-Path $MODS $e.Name
        if (Same-File $e.FullName $tE) { Ok ("schon aktuell: " + (Rel $tE)) }
        else { Copy-Item -LiteralPath $e.FullName -Destination $tE -Force; Ok ("installiert: " + (Rel $tE)) }
      }
    }
    # gesicherte Einstellungen zurueck, falls sie fehlen (z.B. nach Aslain-Neuinstallation)
    $pc = Join-Path $PRIV 'configs'
    if ($useEig -and (Test-Path -LiteralPath $pc)) {
      foreach ($f in @(Get-ChildItem -LiteralPath $pc -Recurse -File)) {
        $rel = $f.FullName.Substring($pc.Length).TrimStart('\')
        $ziel = Join-Path (Join-Path $script:WOTDIR 'mods\configs') $rel
        if (-not (Test-Path -LiteralPath $ziel)) {
          New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ziel) | Out-Null
          Copy-Item -LiteralPath $f.FullName -Destination $ziel -Force
          Ok ('Einstellung wiederhergestellt: mods\configs\' + $rel)
        }
      }
    }
  }
  if (-not $skipHz) {
  # ProTanki: Pack installieren (falls noetig), unsere Skins als Ordner nach res_mods\<ver>\skins\standard
  if ($ptZip) { Install-ProTanki $ptZip }
  $bak = Join-Path (Join-Path $script:WOTDIR 'hitzone_backup') (Get-Date -Format 'yyyy-MM-dd_HHmmss')
  Move-Emets $bak
  foreach ($x in (Find-Extra $MODS $(if ($useNostyle) { @($T_NOSTYLE) } else { @() }))) {
    if ($x.Own) { Remove-Item -LiteralPath $x.Path -Force; Ok ("nicht mehr noetig, entfernt: " + (Rel $x.Path)) }
    else {
      $dst = Join-Path $bak (Rel $x.Path)
      New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
      Move-Item -LiteralPath $x.Path -Destination $dst -Force
      Ok ("anderes Hitzone-Paket verschoben: " + (Rel $x.Path) + " -> " + (Rel $dst))
    }
  }
  if (-not $useNostyle -and (Test-Path -LiteralPath $T_NOSTYLE)) { Remove-Item -LiteralPath $T_NOSTYLE -Force; Ok ("entfernt (abgewaehlt): " + $N_NOSTYLE) }
  Say '  kopiere die Hitzone-Erweiterung nach res_mods (beim ersten Mal ein paar Minuten) ...'
  Install-StdSkins
  Set-SkinnerCfg
  if ($useNostyle) {
    if (Same-File $SRC_NOSTYLE $T_NOSTYLE) { Ok ("schon aktuell: " + (Rel $T_NOSTYLE)) }
    else { Copy-Item -LiteralPath $SRC_NOSTYLE -Destination $T_NOSTYLE -Force; Ok ("installiert: " + (Rel $T_NOSTYLE) + " (Tarnung beim Anvisieren ausblenden)") }
  }
  }
  # Hitzone abgewaehlt: unsere Erweiterung + Tarnungs-Entferner raus (ProTanki-Pack bleibt)
  if (-not $useHz) {
    foreach ($p in @($T_FRIENDS, $T_T832, $T_NOSTYLE)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force; Ok ("entfernt (abgewaehlt): " + (Rel $p)) } }
    foreach ($x in (Find-Extra $MODS @())) { if ($x.Own) { Remove-Item -LiteralPath $x.Path -Force; Ok ("entfernt (abgewaehlt): " + (Rel $x.Path)) } }
    $nr = Remove-StdSkins
    if ($nr -gt 0) { Ok ("Hitzone-Erweiterung abgewaehlt: " + $nr + " Panzer-Ordner aus " + (Rel (Std-Dir)) + " entfernt (ProTanki-Pack bleibt)") }
  }
} catch {
  $fehler = 1
  Bad $_.Exception.Message
  if ($_.Exception -is [System.IO.IOException] -or $_.Exception -is [System.UnauthorizedAccessException]) {
    Say '          Datei gesperrt? WoT / Game Center schliessen und nochmal versuchen.'
  }
}
if ($fehler -eq 0) {
  Say '  Aslain-Schutz: spiegele die Mods nach Aslain_custom_mods (beim ersten Mal ein paar Minuten) ...'
  Aslain-Schutz
}

# Verknuepfung auf dem Desktop (einmal fragen)
if ($fehler -eq 0 -and -not $KeinPause -and -not $set['verknuepfung']) {
  $a = (Read-Host 'Verknuepfung "Anno Mods installieren" auf dem Desktop anlegen (fuer nach Aslain/Patch)? j/n [j]').Trim().ToLower()
  if (-not $a -or $a.StartsWith('j')) {
    try {
      $ws = New-Object -ComObject WScript.Shell
      $lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Anno Mods installieren.lnk'))
      $exe = Join-Path $ROOT 'Anno Mods.exe'
      if (Test-Path -LiteralPath $exe) { $lnk.TargetPath = $exe; $lnk.IconLocation = $exe + ',0' } else { $lnk.TargetPath = Join-Path $ROOT 'Anno_Mods_installieren.bat' }
      $lnk.WorkingDirectory = $ROOT
      $lnk.Save()
      Ok 'Verknuepfung angelegt'
      $set['verknuepfung'] = 'ja'
    } catch { Warn ('Verknuepfung ging nicht: ' + $_.Exception.Message) }
  } else { $set['verknuepfung'] = 'nein' }
  Save-Settings $set
}

Write-Host ''
if ($fehler -eq 0) {
  Say 'Fertig! WoT starten. Wenn Aslain oder ein WoT-Patch den Mod-Ordner leert: einfach nochmal starten.' 'Green'
  Say 'Diesen Ordner bitte behalten (der Installer holt die Dateien von hier).'
} else {
  Say ('Nicht fertig geworden. Details stehen in ' + $LOGF) 'Yellow'
}
Done $fehler
