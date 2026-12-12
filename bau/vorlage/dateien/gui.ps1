# Anno Mods - Fenster mit Häkchen (startet "Anno Mods.exe" bzw. Anno_Mods_installieren.bat)
# Die eigentliche Arbeit macht installer.ps1 (wird mit -Gui aufgerufen, schreibt Fortschritt ins Log, das hier mitgelesen wird).
# Beim Start: neue Version von GitHub holen (falls vorhanden) und neu starten, dann Status lesen.

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

$DATA = Split-Path -Parent $MyInvocation.MyCommand.Path
$ROOT = Split-Path -Parent $DATA
$INST = Join-Path $DATA 'installer.ps1'
$LOGF = Join-Path $ROOT 'hitzone_installer_log.txt'
$STATF = Join-Path $ROOT 'hitzone_status_log.txt'   # Status-Abfrage schreibt hierhin, damit das richtige Log erhalten bleibt
$script:curLog = $LOGF
$SETF = Join-Path $ROOT 'hitzone_einstellungen.txt'
$EXE  = Join-Path $ROOT 'Anno Mods.exe'
# lokal.txt = Kopie wird vom lokalen Anno Updater gefuellt (nur Notbetrieb, normal baut GitHub) -> anderer Titel
$TOBI = Test-Path -LiteralPath (Join-Path $ROOT 'lokal.txt')
$PSEXE = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$GH_URL = 'https://github.com/Anno2003-TM/Mods-WOT-Anno/releases'

# nur ein Fenster gleichzeitig
$created = $false
$script:mutex = New-Object Threading.Mutex($true, 'Local\AnnoModsInstaller', [ref]$created)
if (-not $created) {
  [Windows.Forms.MessageBox]::Show('Anno Mods ist schon geöffnet.', 'Anno Mods') | Out-Null
  exit 0
}

# Reste vom letzten Update (laufende exe wurde umbenannt) + Internet-Sperrvermerk entfernen
Get-ChildItem -LiteralPath $ROOT -Filter '*.exe.alt' -File -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath $ROOT -Recurse -File -Include '*.ps1', '*.exe', '*.bat' -ErrorAction SilentlyContinue | Unblock-File -ErrorAction SilentlyContinue

# scharf auf hochauflösenden Bildschirmen
try {
  Add-Type -Namespace AnnoMods -Name Dpi -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();'
  [AnnoMods.Dpi]::SetProcessDPIAware() | Out-Null
} catch {}
[Windows.Forms.Application]::EnableVisualStyles()
$g = [Drawing.Graphics]::FromHwnd([IntPtr]::Zero); $S = $g.DpiX / 96.0; $g.Dispose()
function px([double]$v) { return [int][math]::Round($v * $S) }

# ---------- Farben / Schriften ----------
$C_BG     = [Drawing.Color]::FromArgb(27, 29, 33)
$C_HEAD   = [Drawing.Color]::FromArgb(18, 19, 22)
$C_CARD   = [Drawing.Color]::FromArgb(38, 41, 47)
$C_CARDHI = [Drawing.Color]::FromArgb(46, 50, 57)
$C_TEXT   = [Drawing.Color]::FromArgb(232, 232, 232)
$C_DIM    = [Drawing.Color]::FromArgb(178, 184, 192)
$C_ACC    = [Drawing.Color]::FromArgb(232, 137, 44)
$C_OK     = [Drawing.Color]::FromArgb(112, 196, 84)
$C_WARN   = [Drawing.Color]::FromArgb(236, 196, 76)
$C_BAD    = [Drawing.Color]::FromArgb(236, 92, 92)
$C_LOG    = [Drawing.Color]::FromArgb(20, 21, 24)
$F_UI     = New-Object Drawing.Font('Segoe UI', 10)
$F_SMALL  = New-Object Drawing.Font('Segoe UI', 9)
$F_BOLD   = New-Object Drawing.Font('Segoe UI Semibold', 10.5)
$F_HAKEN  = New-Object Drawing.Font('Segoe UI Symbol', 10, [Drawing.FontStyle]::Bold)
$F_TITLE  = New-Object Drawing.Font('Segoe UI', 19, [Drawing.FontStyle]::Bold)
$F_BTN    = New-Object Drawing.Font('Segoe UI Semibold', 10)
$F_LOG    = New-Object Drawing.Font('Consolas', 9.5)

function New-Ctl([string]$type, [double]$x, [double]$y, [double]$w, [double]$h, $parent) {
  $c = New-Object ("Windows.Forms." + $type)
  $c.Location = New-Object Drawing.Point((px $x), (px $y))
  $c.Size = New-Object Drawing.Size((px $w), (px $h))
  if ($parent) { $parent.Controls.Add($c) }
  return $c
}
function New-Label([string]$t, [double]$x, [double]$y, [double]$w, [double]$h, $parent, $font = $F_UI, $color = $C_TEXT) {
  $l = New-Ctl 'Label' $x $y $w $h $parent
  $l.Text = $t; $l.Font = $font; $l.ForeColor = $color; $l.BackColor = [Drawing.Color]::Transparent
  return $l
}
function New-Btn([string]$t, [double]$x, [double]$y, [double]$w, [double]$h, $parent, [bool]$primary = $false) {
  $b = New-Ctl 'Button' $x $y $w $h $parent
  $b.Text = $t; $b.Font = $F_BTN; $b.FlatStyle = 'Flat'; $b.Cursor = [Windows.Forms.Cursors]::Hand
  $b.FlatAppearance.BorderSize = 1
  if ($primary) {
    $b.BackColor = $C_ACC; $b.ForeColor = [Drawing.Color]::FromArgb(20, 20, 20); $b.FlatAppearance.BorderColor = $C_ACC
    $b.FlatAppearance.MouseOverBackColor = [Drawing.Color]::FromArgb(245, 160, 70)
  } else {
    $b.BackColor = $C_CARD; $b.ForeColor = $C_TEXT; $b.FlatAppearance.BorderColor = [Drawing.Color]::FromArgb(70, 75, 84)
    $b.FlatAppearance.MouseOverBackColor = $C_CARDHI
  }
  return $b
}

# ---------- Fenster ----------
# Größe frei ziehbar: Kopf oben und Bedienteil unten bleiben fest, die Mod-Liste dazwischen wächst mit und scrollt.
$form = New-Object Windows.Forms.Form
$form.Text = $(if ($TOBI) { 'Anno Mods (Tobi) für World of Tanks' } else { 'Anno Mods für World of Tanks' })
$form.AutoScaleMode = 'None'
$form.FormBorderStyle = 'Sizable'; $form.MaximizeBox = $true
$form.MinimumSize = New-Object Drawing.Size((px 700), (px 600))
$wa = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea
$form.Size = New-Object Drawing.Size([Math]::Min((px 760), $wa.Width - 40), [Math]::Min((px 780), $wa.Height - 40))
$form.StartPosition = 'CenterScreen'; $form.BackColor = $C_BG; $form.ForeColor = $C_TEXT; $form.Font = $F_UI
if (Test-Path -LiteralPath $EXE) { try { $form.Icon = [Drawing.Icon]::ExtractAssociatedIcon($EXE) } catch {} }
function Anc($c, [string]$a) { $c.Anchor = [Windows.Forms.AnchorStyles]$a; return $c }

# Kopf (oben fest)
$head = New-Object Windows.Forms.Panel; $head.Dock = 'Top'; $head.Height = (px 80); $head.BackColor = $C_HEAD
$null = New-Label 'ANNO MODS' 22 8 300 44 $head $F_TITLE $C_ACC
$null = New-Label $(if ($TOBI) { 'für World of Tanks · deine Version' } else { 'für World of Tanks' }) 25 50 320 24 $head $F_SMALL $C_DIM
$lblVer  = Anc (New-Label '' 340 14 380 24 $head $F_SMALL $C_DIM) 'Top, Right'; $lblVer.TextAlign = 'TopRight'
$lblGame = Anc (New-Label '' 340 42 380 24 $head $F_SMALL $C_DIM) 'Top, Right'; $lblGame.TextAlign = 'TopRight'
$accent = New-Object Windows.Forms.Panel; $accent.Dock = 'Top'; $accent.Height = (px 3); $accent.BackColor = $C_ACC
$titel = New-Object Windows.Forms.Panel; $titel.Dock = 'Top'; $titel.Height = (px 36)
$null = New-Label 'Was soll installiert sein?' 20 9 500 24 $titel $F_BOLD $C_TEXT

# Bedienteil (unten fest)
$bottom = New-Object Windows.Forms.Panel; $bottom.Dock = 'Bottom'; $bottom.Height = (px 318)
$sep = Anc (New-Ctl 'Panel' 20 0 700 1 $bottom) 'Top, Left, Right'; $sep.BackColor = [Drawing.Color]::FromArgb(60, 64, 72)
$null = New-Label 'WoT-Ordner:' 20 16 100 24 $bottom $F_SMALL $C_DIM
$lblWot = Anc (New-Label '(wird gesucht …)' 120 16 480 24 $bottom $F_SMALL $C_TEXT) 'Top, Left, Right'; $lblWot.AutoEllipsis = $true
$btnWot = Anc (New-Btn 'Ändern …' 610 10 110 32 $bottom) 'Top, Right'; $btnWot.Font = $F_SMALL
$btnInst = New-Btn 'Installieren / Aktualisieren' 20 54 270 44 $bottom $true
$btnChk  = Anc (New-Btn 'Prüfen' 380 54 110 44 $bottom) 'Top, Right'
$btnDel  = Anc (New-Btn 'Alles entfernen' 498 54 150 44 $bottom) 'Top, Right'
$btnLog  = Anc (New-Btn 'Log' 656 54 64 44 $bottom) 'Top, Right'; $btnLog.Font = $F_SMALL
$bar = Anc (New-Ctl 'ProgressBar' 20 110 700 10 $bottom) 'Top, Left, Right'
$bar.Style = 'Marquee'; $bar.MarqueeAnimationSpeed = 30
$lblStatus = Anc (New-Label 'Starte …' 20 126 700 24 $bottom $F_SMALL $C_TEXT) 'Top, Left, Right'; $lblStatus.AutoEllipsis = $true
$rtb = Anc (New-Ctl 'RichTextBox' 20 154 700 128 $bottom) 'Top, Left, Right'
$rtb.ReadOnly = $true; $rtb.BackColor = $C_LOG; $rtb.ForeColor = $C_DIM; $rtb.BorderStyle = 'None'; $rtb.Font = $F_LOG
$rtb.DetectUrls = $false; $rtb.WordWrap = $false
$foot = Anc (New-Label 'Hitzone-Daten: WOTInspector / Armor Inspector (reven86) · Grund-Skins: ProTanki (hjundaj.com)' 20 290 600 24 $bottom $F_SMALL $C_DIM) 'Top, Left, Right'
$foot.AutoEllipsis = $true
$lnk = Anc (New-Ctl 'LinkLabel' 620 290 100 24 $bottom) 'Top, Right'
$lnk.Text = 'GitHub'; $lnk.TextAlign = 'TopRight'; $lnk.Font = $F_SMALL; $lnk.LinkColor = $C_ACC; $lnk.ActiveLinkColor = $C_WARN; $lnk.BackColor = [Drawing.Color]::Transparent
$lnk.Add_LinkClicked({ try { Start-Process $GH_URL } catch {} })

# Mod-Liste (Mitte, wächst mit, scrollt)
$list = New-Object Windows.Forms.Panel; $list.Dock = 'Fill'; $list.AutoScroll = $true; $list.BackColor = $C_BG
$form.Controls.AddRange(@($list, $bottom, $titel, $accent, $head))   # Reihenfolge: Fill zuerst, damit Kopf/Fuß zuerst andocken

# Bedienteil an die Breite anpassen (Anker brauchen eine Startbreite, die zur Fensterbreite passt)
function Fit-Bottom {
  $w = $bottom.ClientSize.Width
  foreach ($c in @($sep, $lblWot, $bar, $lblStatus, $rtb, $foot)) { $c.Width = [Math]::Max((px 100), $w - $c.Left - (px 20)) }
  $lblWot.Width = [Math]::Max((px 100), $w - $lblWot.Left - (px 140))
  $foot.Width = [Math]::Max((px 100), $w - $foot.Left - (px 130))
  $btnWot.Left = $w - (px 20) - $btnWot.Width; $lnk.Left = $w - (px 20) - $lnk.Width
  $btnLog.Left = $w - (px 20) - $btnLog.Width; $btnDel.Left = $btnLog.Left - (px 8) - $btnDel.Width; $btnChk.Left = $btnDel.Left - (px 8) - $btnChk.Width
  $lblVer.Left = $head.ClientSize.Width - (px 20) - $lblVer.Width; $lblGame.Left = $lblVer.Left
}

# ---------- Mod-Karten ----------
$script:cards = @{}; $script:cardOrder = @()
# Karte: grosser Haken-Kasten links, ganze Karte klickbar. Angehakt = orange Kante + hellere Karte.
# Die (unsichtbare) CheckBox haelt nur den Zustand, damit der Rest des Codes .Check.Checked/.Enabled nutzen kann.
function Paint-Card($c) {
  if ($c.Check.Checked) {
    $c.Box.BackColor = $C_ACC; $c.Box.ForeColor = [Drawing.Color]::FromArgb(20, 20, 20); $c.Box.Text = '✔'
    $c.Panel.BackColor = $C_CARDHI; $c.Edge.BackColor = $C_ACC; $c.Name.ForeColor = $C_TEXT
  } else {
    $c.Box.BackColor = $C_BG; $c.Box.ForeColor = $C_DIM; $c.Box.Text = ''
    $c.Panel.BackColor = $C_CARD; $c.Edge.BackColor = $C_CARD; $c.Name.ForeColor = $C_DIM
  }
  if ($c.Panel.Tag -eq 'fehlt') { $c.Box.BackColor = $C_CARD; $c.Box.Text = ''; $c.Name.ForeColor = $C_DIM }
}
function New-Card([string]$key, [string]$name, [string]$desc) {
  $p = New-Object Windows.Forms.Panel; $p.BackColor = $C_CARD; $p.Cursor = [Windows.Forms.Cursors]::Hand; $list.Controls.Add($p)
  $edge = New-Ctl 'Panel' 0 0 4 54 $p
  $cb = New-Object Windows.Forms.CheckBox; $cb.Visible = $false; $p.Controls.Add($cb)
  $box = New-Label '' 14 15 24 24 $p $F_HAKEN $C_DIM
  $box.BorderStyle = 'FixedSingle'; $box.TextAlign = 'MiddleCenter'
  $nm = New-Label $name 50 6 300 22 $p $F_BOLD $C_TEXT; $nm.AutoEllipsis = $true
  $st = New-Label '' 380 8 200 20 $p $F_SMALL $C_DIM; $st.TextAlign = 'TopRight'
  $d = New-Label $desc 50 28 500 20 $p $F_SMALL $C_DIM
  $c = @{ Panel = $p; Check = $cb; Status = $st; Desc = $d; Box = $box; Edge = $edge; Name = $nm; Rechts = 0 }
  $script:cards[$key] = $c; $script:cardOrder += $key
  $toggle = { if ($cb.Enabled) { $cb.Checked = -not $cb.Checked } }.GetNewClosure()
  foreach ($ctl in @($p, $box, $nm, $st, $d)) { $ctl.Add_Click($toggle); $ctl.Cursor = [Windows.Forms.Cursors]::Hand }
  $paint = ${function:Paint-Card}   # Closures sehen Skript-Funktionen nicht, deshalb als Variable mitgeben
  $cb.Add_CheckedChanged({ & $paint $c }.GetNewClosure())
  $cb.Add_EnabledChanged({ & $paint $c }.GetNewClosure())
  Paint-Card $c
}
# Karten untereinander anordnen; Höhe je nach Textlänge (nichts überlappt, auch bei großer Schrift/Skalierung)
function Layout-Cards {
  $list.SuspendLayout()
  $w = $list.ClientSize.Width - (px 40)
  if ($w -lt (px 300)) { $w = (px 300) }
  $y = (px 4) + $list.AutoScrollPosition.Y
  foreach ($k in $script:cardOrder) {
    $c = $script:cards[$k]
    $stW = [Math]::Max((px 120), [Windows.Forms.TextRenderer]::MeasureText($c.Status.Text + 'MM', $F_SMALL).Width)
    $c.Status.SetBounds($w - $stW - (px 12), (px 8), $stW, (px 20))
    $c.Name.SetBounds((px 50), (px 6), [Math]::Max((px 80), $c.Status.Left - (px 56)), (px 22))
    $dw = [Math]::Max((px 120), $w - (px 50) - (px 12) - $c.Rechts)
    $dh = [Windows.Forms.TextRenderer]::MeasureText($c.Desc.Text, $F_SMALL, (New-Object Drawing.Size($dw, 0)), [Windows.Forms.TextFormatFlags]::WordBreak).Height
    $c.Desc.SetBounds((px 50), (px 28), $dw, $dh + (px 2))
    $h = [Math]::Max((px 54), (px 28) + $dh + (px 8))
    $c.Panel.SetBounds((px 20), $y, $w, $h)
    $c.Edge.Height = $h
    $c.Box.Top = [int](($h - $c.Box.Height) / 2)
    if ($k -eq 'replays') { $lblRAF.SetBounds($w - (px 160), (px 30), (px 70), (px 20)); $cmbRA.SetBounds($w - (px 88), (px 27), (px 76), (px 24)) }
    if ($k -eq 'minimap') { $lblMMF.SetBounds($w - (px 136), (px 30), (px 46), (px 20)); $cmbMM.SetBounds($w - (px 88), (px 27), (px 76), (px 24)) }
    $y += $h + (px 6)
  }
  $list.AutoScrollMinSize = New-Object Drawing.Size(0, ($y - $list.AutoScrollPosition.Y + (px 6)))
  $list.ResumeLayout()
}

New-Card 'hitzone'  'Hitzone-Skins Erweiterung (Stufe IV–XI)' 'Trefferzonen für Panzer ohne ProTanki-Skin, Tarnung beim Anvisieren aus.'
New-Card 'anpassen' 'Anpassen-Suche' 'Suche, Favoriten und Filter in Garage › Anpassen.'
New-Card 'replays'  'Replay-Aufräumer' 'Sortiert Replays nach Modus und Panzer, löscht nie etwas. Random bleibt ab Faktor x eigene HP Schaden oder Aufklärung.'
New-Card 'minimap'  'Minimap größer' 'Größer als im Spiel möglich. Strg+Alt + Ecke ziehen.'
New-Card 'elo'      'ELO-Rechner (CalculationElo)' 'ELO-Änderung im Festungsgefecht (von wgmods.net) + unser Zusatz.'
$script:cards['minimap'].Rechts = (px 144)
$script:cards['replays'].Rechts = (px 168)
$lblRAF = New-Label 'Behalten ab' 0 0 70 24 $script:cards['replays'].Panel $F_SMALL $C_DIM
$cmbRA = New-Ctl 'ComboBox' 0 0 80 26 $script:cards['replays'].Panel
$cmbRA.DropDownStyle = 'DropDownList'; $cmbRA.Font = $F_SMALL; $cmbRA.FlatStyle = 'Flat'; $cmbRA.BackColor = $C_CARD; $cmbRA.ForeColor = $C_TEXT
foreach ($t in @('0,5x', '0,75x', '1x', '1,25x', '1,5x', '1,75x', '2x', '2,5x', '3x')) { [void]$cmbRA.Items.Add($t) }
$cmbRA.SelectedIndex = 3
$script:raStart = '1.25'
function RA-Faktor { return ($cmbRA.SelectedItem.ToString().TrimEnd('x').Replace(',', '.')) }
function RA-SetFaktor([string]$f) {
  $t = ($f.Replace('.', ',') -replace ',0+$', '' -replace '(,\d*?)0+$', '$1') + 'x'
  $i = $cmbRA.Items.IndexOf($t)
  if ($i -lt 0) { [void]$cmbRA.Items.Add($t); $i = $cmbRA.Items.IndexOf($t) }
  $cmbRA.SelectedIndex = $i
}
$lblMMF = New-Label 'Faktor' 0 0 50 24 $script:cards['minimap'].Panel $F_SMALL $C_DIM
$cmbMM = New-Ctl 'ComboBox' 0 0 80 26 $script:cards['minimap'].Panel
$cmbMM.DropDownStyle = 'DropDownList'; $cmbMM.Font = $F_SMALL; $cmbMM.FlatStyle = 'Flat'; $cmbMM.BackColor = $C_CARD; $cmbMM.ForeColor = $C_TEXT
foreach ($t in @('1,25x', '1,5x', '1,75x', '2x', '2,5x')) { [void]$cmbMM.Items.Add($t) }
$cmbMM.SelectedIndex = 1
function MM-Faktor { return ($cmbMM.SelectedItem.ToString().TrimEnd('x').Replace(',', '.')) }
function MM-SetFaktor([string]$f) {
  $t = ($f.Replace('.', ',') -replace ',0+$', '' -replace '(,\d*?)0+$', '$1') + 'x'
  $i = $cmbMM.Items.IndexOf($t)
  if ($i -lt 0) { [void]$cmbMM.Items.Add($t); $i = $cmbMM.Items.IndexOf($t) }
  $cmbMM.SelectedIndex = $i
}
$list.Add_Resize({ Layout-Cards })
$form.Add_Resize({ Fit-Bottom })
$form.Add_Shown({ Fit-Bottom; Layout-Cards })

# ---------- Protokoll-Ausgabe ----------
function Add-LogLine([string]$t) {
  $c = $C_DIM
  if ($t -match 'FEHLER') { $c = $C_BAD }
  elseif ($t -match 'ACHTUNG') { $c = $C_WARN }
  elseif ($t -match '^\s+OK\s') { $c = $C_OK }
  elseif ($t -match '^(Fertig|Alles in Ordnung)') { $c = $C_OK }
  elseif ($t -match '^(Aktion|Version|WoT-Ordner|Mod-Ordner|Deine Version|Neueste Version)') { $c = $C_TEXT }
  $rtb.SelectionStart = $rtb.TextLength; $rtb.SelectionLength = 0
  $rtb.SelectionColor = $c
  $rtb.AppendText($t + "`n")
  $rtb.SelectionStart = $rtb.TextLength; $rtb.ScrollToCaret()
}
function Set-Status([string]$t, $color = $C_TEXT) { $lblStatus.Text = $t; $lblStatus.ForeColor = $color }

# ---------- installer.ps1 im Hintergrund starten und dessen Log mitlesen ----------
$script:proc = $null; $script:off = 0; $script:onDone = $null
$script:st = @{}; $script:wots = @(); $script:updated = $null; $script:lastBad = ''
function Q([string]$s) { if ($s -match '[\s"]' -or $s -eq '') { return '"' + $s.Replace('"', '\"') + '"' } return $s }

function Read-Log {
  if (-not (Test-Path -LiteralPath $script:curLog)) { return }
  try { $fs = [IO.File]::Open($script:curLog, 'Open', 'Read', 'ReadWrite, Delete') } catch { return }
  try {
    if ($fs.Length -lt $script:off) { $script:off = 0 }   # Log wurde neu angefangen
    $n = [int]($fs.Length - $script:off)
    if ($n -le 0) { return }
    $null = $fs.Seek($script:off, 'Begin')
    $b = New-Object byte[] $n
    $r = $fs.Read($b, 0, $n)
    if ($r -le 0) { return }
    $last = [Array]::LastIndexOf($b, [byte]10, $r - 1)
    if ($last -lt 0) { return }
    $txt = [Text.Encoding]::UTF8.GetString($b, 0, $last + 1)
    $script:off += $last + 1
  } finally { $fs.Close() }
  foreach ($line in ($txt -split "`r?`n")) {
    $line = $line.TrimStart([char]0xFEFF)
    if ($line -eq '') { continue }
    if ($line.StartsWith('##P ')) {
      $m = [regex]::Match($line, '^##P (\d+) ?(.*)$')
      if ($m.Success) {
        $bar.Style = 'Continuous'; $bar.Value = [math]::Min(100, [int]$m.Groups[1].Value)
        if ($m.Groups[2].Value) { Set-Status $m.Groups[2].Value }
      }
    } elseif ($line.StartsWith('##S ')) {
      $kv = $line.Substring(4); $i = $kv.IndexOf('=')
      if ($i -gt 0) { $script:st[$kv.Substring(0, $i)] = $kv.Substring($i + 1) }
    } elseif ($line.StartsWith('##WOTS')) {
      $script:wots = @($line.Substring(6).Trim().Split('|') | Where-Object { $_ })
    } elseif ($line.StartsWith('##UPDATED ')) {
      $script:updated = $line.Substring(10).Trim()
    } elseif ($line.StartsWith('##')) {
    } else {
      if ($line -match 'FEHLER\s+(.*)$') { $script:lastBad = $Matches[1] }
      Add-LogLine $line
    }
  }
}

$timer = New-Object Windows.Forms.Timer
$timer.Interval = 200
$timer.Add_Tick({
  Read-Log
  if ($script:proc -and $script:proc.HasExited) {
    $timer.Stop()
    Read-Log
    $code = $script:proc.ExitCode
    $script:proc.Dispose(); $script:proc = $null
    $bar.Style = 'Continuous'; $bar.Value = 0
    $cb = $script:onDone; $script:onDone = $null
    if ($cb) { & $cb $code }
  }
})

function Set-Busy([bool]$busy) {
  foreach ($b in @($btnInst, $btnChk, $btnDel, $btnWot)) { $b.Enabled = -not $busy }
  foreach ($k in $script:cards.Keys) { $script:cards[$k].Check.Enabled = (-not $busy) -and ($script:cards[$k].Panel.Tag -ne 'fehlt') }
  if ($busy) { $bar.Style = 'Marquee' }
}

function Start-Inst([string[]]$argv, [scriptblock]$done, [bool]$neuesLog = $true) {
  Set-Busy $true
  $script:onDone = $done; $script:lastBad = ''
  if ($neuesLog) { $rtb.Clear() }
  $script:curLog = $(if ($neuesLog) { $LOGF } else { $STATF })
  if (-not $neuesLog) { $argv += @('-LogDatei', $STATF) }
  try { [IO.File]::WriteAllText($script:curLog, '') } catch {}
  $script:off = 0
  $psi = New-Object Diagnostics.ProcessStartInfo
  $psi.FileName = $PSEXE
  $psi.Arguments = '-NoProfile -ExecutionPolicy Bypass -File ' + (Q $INST) + ' ' + (($argv | ForEach-Object { Q $_ }) -join ' ') + ' -Gui'
  $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true; $psi.WorkingDirectory = $ROOT
  try { $script:proc = [Diagnostics.Process]::Start($psi) }
  catch {
    Add-LogLine ('  FEHLER  PowerShell konnte nicht gestartet werden: ' + $_.Exception.Message)
    Set-Busy $false; return
  }
  $timer.Start()
}

# ---------- Einstellungen (dieselbe Datei wie installer.ps1) ----------
function Save-Setting([string]$k, [string]$v) {
  $h = [ordered]@{}
  if (Test-Path -LiteralPath $SETF) { foreach ($l in Get-Content -LiteralPath $SETF) { if ($l -match '^\s*([^=#]+?)\s*=\s*(.*)$') { $h[$Matches[1]] = $Matches[2].Trim() } } }
  $h[$k] = $v
  try { $h.GetEnumerator() | Sort-Object Name | ForEach-Object { "$($_.Name)=$($_.Value)" } | Set-Content -LiteralPath $SETF -Encoding UTF8 } catch {}
}

# ---------- Status anzeigen ----------
function Set-CardStatus([string]$key, [string]$text, $color) { $script:cards[$key].Status.Text = $text; $script:cards[$key].Status.ForeColor = $color }
function JA([string]$k) { return ($script:st[$k] -eq 'ja') }

function Apply-Status([bool]$haekchen) {
  $v = $script:st['version']
  $lblVer.Text = $(if ($v) { 'Version ' + $v } else { 'Version unbekannt' })
  if ($script:st['mods']) { $lblGame.Text = 'Spiel-Ordner: ' + $script:st['mods'] }
  if ($script:st['wot']) { $lblWot.Text = $script:st['wot'] }

  # Hitzone
  if (JA 'hitzone') { Set-CardStatus 'hitzone' ('✔ installiert (' + $script:st['hitzone_anzahl'] + ' Panzer)') $C_OK }
  else { Set-CardStatus 'hitzone' 'nicht installiert' $C_DIM }
  # Anpassen-Suche
  if (-not (JA 'anpassen_da')) { Set-CardStatus 'anpassen' 'nicht in diesem Paket' $C_DIM; $script:cards['anpassen'].Panel.Tag = 'fehlt' }
  elseif (JA 'anpassen') {
    if (-not (JA 'gameface')) { Set-CardStatus 'anpassen' '⚠ gameface fehlt' $C_WARN }
    elseif (JA 'anpassen_aktuell') { Set-CardStatus 'anpassen' '✔ installiert' $C_OK }
    else { Set-CardStatus 'anpassen' 'neue Version bereit' $C_WARN }
  } else { Set-CardStatus 'anpassen' 'nicht installiert' $C_DIM }
  # Replay-Aufräumer
  if (-not (JA 'replays_da')) { Set-CardStatus 'replays' 'nicht in diesem Paket' $C_DIM; $script:cards['replays'].Panel.Tag = 'fehlt' }
  elseif (JA 'replays') {
    if (JA 'replays_aktuell') { Set-CardStatus 'replays' '✔ installiert' $C_OK } else { Set-CardStatus 'replays' 'neue Version bereit' $C_WARN }
  } else { Set-CardStatus 'replays' 'nicht installiert' $C_DIM }
  # Minimap größer
  if (-not (JA 'minimap_da')) { Set-CardStatus 'minimap' 'nicht in diesem Paket' $C_DIM; $script:cards['minimap'].Panel.Tag = 'fehlt' }
  elseif (JA 'minimap') {
    if (JA 'minimap_aktuell') { Set-CardStatus 'minimap' '✔ installiert' $C_OK } else { Set-CardStatus 'minimap' 'neue Version bereit' $C_WARN }
  } else { Set-CardStatus 'minimap' 'nicht installiert' $C_DIM }

  # ELO-Rechner
  if (-not (JA 'elo_da')) { Set-CardStatus 'elo' 'nicht in diesem Paket' $C_DIM; $script:cards['elo'].Panel.Tag = 'fehlt' }
  elseif (JA 'elo') {
    if (JA 'elo_aktuell') { Set-CardStatus 'elo' '✔ installiert' $C_OK } else { Set-CardStatus 'elo' 'neue Version bereit' $C_WARN }
  } else { Set-CardStatus 'elo' 'nicht installiert' $C_DIM }

  foreach ($k in @($script:cards.Keys)) { Paint-Card $script:cards[$k] }
  Layout-Cards   # Status-Texte haben andere Breiten
  if ($haekchen) {
    if ($script:st['minimap_faktor']) { MM-SetFaktor $script:st['minimap_faktor'] }
    if ($script:st['replays_faktor']) { RA-SetFaktor $script:st['replays_faktor'] }
    $script:raStart = RA-Faktor
    # Häkchen: gemerkte Wahl, sonst was installiert ist, sonst Standard (Hitzone + Anpassen ja, Replays nein)
    $std = @{ hitzone = $true; anpassen = $true; replays = $false; minimap = $false; elo = $TOBI }
    foreach ($k in @($script:cards.Keys)) {
      $w = $script:st['wahl_' + $k]
      if ($w) { $on = ($w -eq 'ja') }
      else { $on = (JA $k) -or $std[$k] }
      if ($script:cards[$k].Panel.Tag -eq 'fehlt') { $on = $false }
      $script:cards[$k].Check.Checked = $on
    }
  }
}

function Refresh-Status([bool]$haekchen, [scriptblock]$danach) {
  $script:st = @{}; $script:wots = @()
  $script:statusDanach = $danach; $script:statusHaekchen = $haekchen
  Start-Inst @('-Aktion', 'status') {
    param($code)
    if ($code -eq 3) {
      Set-Busy $false
      $btnInst.Enabled = $false; $btnChk.Enabled = $false; $btnDel.Enabled = $false
      Set-Status 'WoT-Ordner nicht eindeutig gefunden. Bitte unten auf „Ändern …“ klicken.' $C_WARN
      $lblWot.Text = '(nicht gefunden)'
      Choose-Wot
      return
    }
    Apply-Status $script:statusHaekchen
    Set-Busy $false
    if ($script:statusDanach) { & $script:statusDanach }
    else { Set-Status 'Bereit. Häkchen setzen und „Installieren / Aktualisieren“ klicken.' $C_TEXT }
  } $false
}

function Choose-Wot {
  $dlg = New-Object Windows.Forms.FolderBrowserDialog
  $dlg.Description = 'Bitte den World-of-Tanks-Ordner wählen (der Ordner mit WorldOfTanks.exe, paths.xml und mods).'
  $dlg.ShowNewFolderButton = $false
  if ($script:st['wot']) { $dlg.SelectedPath = $script:st['wot'] } elseif ($script:wots.Count -gt 0) { $dlg.SelectedPath = $script:wots[0] }
  if ($dlg.ShowDialog($form) -ne 'OK') { return }
  $p = $dlg.SelectedPath.TrimEnd('\')
  if (-not ((Test-Path -LiteralPath (Join-Path $p 'paths.xml')) -and (Test-Path -LiteralPath (Join-Path $p 'mods')))) {
    [Windows.Forms.MessageBox]::Show($form, "In diesem Ordner gibt es keine paths.xml bzw. keinen mods-Ordner.`n`nBitte den Hauptordner von World of Tanks wählen (z. B. C:\Games\World_of_Tanks_EU).", 'Anno Mods', 'OK', 'Warning') | Out-Null
    return
  }
  Save-Setting 'wot' $p
  Refresh-Status $true $null
}

function Wot-Laeuft {
  while (Get-Process -Name 'WorldOfTanks' -ErrorAction SilentlyContinue) {
    $r = [Windows.Forms.MessageBox]::Show($form, "World of Tanks läuft noch.`n`nBitte WoT ganz schließen und dann »Wiederholen« klicken.", 'Anno Mods', 'RetryCancel', 'Warning')
    if ($r -ne 'Retry') { return $true }
  }
  return $false
}

function JN([bool]$b) { if ($b) { return 'ja' } return 'nein' }

# ---------- Knöpfe ----------
$btnInst.Add_Click({
  if (Wot-Laeuft) { return }
  $hz = $script:cards['hitzone'].Check.Checked; $an = $script:cards['anpassen'].Check.Checked; $rp = $script:cards['replays'].Check.Checked
  $mm = $script:cards['minimap'].Check.Checked; $elo = $script:cards['elo'].Check.Checked
  if (-not ($hz -or $an -or $rp -or $mm -or $elo)) {
    $r = [Windows.Forms.MessageBox]::Show($form, "Es ist nichts angehakt.`n`nDann werden alle Anno-Mods entfernt (das ProTanki-Pack bleibt). Weiter?", 'Anno Mods', 'YesNo', 'Question')
    if ($r -ne 'Yes') { return }
  }
  Set-Status 'Installiere …'
  $instArgs = @('-Aktion', 'installieren', '-Hitzone', (JN $hz), '-Anpassen', (JN $an), '-Replays', (JN $rp))
  # Replay-Faktor nur mitschicken, wenn geändert (sonst bleiben eigene Werte in einstellungen.txt unangetastet)
  if ($rp -and (RA-Faktor) -ne $script:raStart) { $instArgs += @('-ReplayFaktor', (RA-Faktor)) }
  if ($script:st['minimap_da'] -eq 'ja') { $instArgs += @('-Minimap', (JN $mm), '-MinimapFaktor', (MM-Faktor)) }
  if ($script:st['elo_da'] -eq 'ja') { $instArgs += @('-Elo', (JN $elo)) }
  Start-Inst $instArgs {
    param($code)
    $script:lastCode = $code
    Refresh-Status $false {
      if ($script:lastCode -eq 0) {
        Set-Status '✔ Fertig! World of Tanks kann gestartet werden.' $C_OK
        if (-not $script:st['wahl_verknuepfung'] -and (Test-Path -LiteralPath $EXE)) {
          $r = [Windows.Forms.MessageBox]::Show($form, "Verknüpfung »Anno Mods« auf dem Desktop anlegen?`n`nPraktisch für nach einem Aslain-Update oder WoT-Patch: einfach starten und auf Installieren klicken.", 'Anno Mods', 'YesNo', 'Question')
          if ($r -eq 'Yes') {
            try {
              $ws = New-Object -ComObject WScript.Shell
              $l = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Anno Mods.lnk'))
              $l.TargetPath = $EXE; $l.WorkingDirectory = $ROOT; $l.IconLocation = $EXE + ',0'; $l.Save()
              Save-Setting 'verknuepfung' 'ja'
              Add-LogLine '  OK      Verknüpfung „Anno Mods“ auf dem Desktop angelegt'
            } catch { Add-LogLine ('  ACHTUNG Verknüpfung ging nicht: ' + $_.Exception.Message) }
          } else { Save-Setting 'verknuepfung' 'nein' }
        }
      } else {
        $t = 'Nicht fertig geworden'
        if ($script:lastBad) { $t += ': ' + $script:lastBad }
        Set-Status $t $C_BAD
      }
    }
  }
})

$btnChk.Add_Click({
  Set-Status 'Prüfe …'
  Start-Inst @('-Aktion', 'pruefen') {
    param($code)
    $script:lastCode = $code
    Refresh-Status $false {
      if ($rtb.Text -match 'Alles in Ordnung') { Set-Status '✔ Alles in Ordnung.' $C_OK }
      else { Set-Status 'Probleme gefunden (siehe unten). „Installieren / Aktualisieren“ repariert das.' $C_WARN }
    }
  }
})

$btnDel.Add_Click({
  $r = [Windows.Forms.MessageBox]::Show($form, "Alle Anno-Mods entfernen?`n`n(Hitzone-Erweiterung mit Tarnungs-Entferner, Anpassen-Suche, Replay-Aufräumer, Minimap größer. Das ProTanki-Pack bleibt, deine Replays bleiben einsortiert.)", 'Anno Mods', 'YesNo', 'Question')
  if ($r -ne 'Yes') { return }
  if (Wot-Laeuft) { return }
  Set-Status 'Entferne …'
  Start-Inst @('-Aktion', 'entfernen') {
    param($code)
    $script:lastCode = $code
    Refresh-Status $false { if ($script:lastCode -eq 0) { Set-Status '✔ Alle Anno-Mods entfernt.' $C_OK } else { Set-Status 'Entfernen hat nicht ganz geklappt (siehe unten).' $C_BAD } }
  }
})

$btnWot.Add_Click({ Choose-Wot })
$btnLog.Add_Click({ if (Test-Path -LiteralPath $LOGF) { try { Start-Process notepad.exe -ArgumentList ('"' + $LOGF + '"') } catch {} } })

$form.Add_FormClosing({
  param($s, $e)
  if ($script:proc -and -not $script:proc.HasExited) {
    $r = [Windows.Forms.MessageBox]::Show($form, "Der Installer arbeitet noch. Wirklich abbrechen?`n`n(Halb Kopiertes repariert der nächste Klick auf Installieren.)", 'Anno Mods', 'YesNo', 'Warning')
    if ($r -ne 'Yes') { $e.Cancel = $true; return }
    try { $script:proc.Kill() } catch {}
  }
})

# ---------- Start: erst Update von GitHub, dann Status ----------
function Restart-Self {
  try { $script:mutex.ReleaseMutex(); $script:mutex.Dispose(); $script:mutex = $null } catch {}
  if (Test-Path -LiteralPath $EXE) { Start-Process -FilePath $EXE -WorkingDirectory $ROOT }
  else { Start-Process -FilePath $PSEXE -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden', '-File', ('"' + (Join-Path $DATA 'gui.ps1') + '"')) -WindowStyle Hidden }
  $form.Close()
}

$form.Add_Shown({
  foreach ($k in $script:cards.Keys) { $script:cards[$k].Check.Enabled = $false }
  foreach ($b in @($btnInst, $btnChk, $btnDel, $btnWot)) { $b.Enabled = $false }
  Set-Status 'Suche nach neuer Version auf GitHub …'
  Start-Inst @('-Aktion', 'update', '-NurUpdate') {
    param($code)
    if ($code -eq 10) {
      Set-Status ('✔ Neue Version ' + $script:updated + ' geladen, starte neu …') $C_OK
      $t = New-Object Windows.Forms.Timer; $t.Interval = 1200
      $t.Add_Tick({ $this.Stop(); Restart-Self })
      $t.Start()
      return
    }
    Refresh-Status $true $null
  }
})

[Windows.Forms.Application]::Run($form)
if ($script:mutex) { try { $script:mutex.ReleaseMutex(); $script:mutex.Dispose() } catch {} }
