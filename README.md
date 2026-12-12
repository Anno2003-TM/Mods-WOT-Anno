# Anno Mods für World of Tanks

Eigene Mods für World of Tanks (EU-Client), gebündelt in einem Programm: **Anno Mods**. Du hakst an, was du willst, das Programm installiert es, hält es aktuell und nimmt Abgewähltes wieder raus.

> Die Hitzone-Skins beruhen fast vollständig auf den Treffer-Daten von [WOTInspector / Armor Inspector](https://wotinspector.com). Vielen Dank an **reven86** für die Erlaubnis, sie zu nutzen.

**Download:** [neuestes Release → `Anno_Mods_WoT.zip`](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest)

| Mod | Version | Was sie macht | Standard |
|---|---|---|---|
| [Hitzone-Skins Erweiterung](#1-hitzone-skins-erweiterung) | wird laufend neu gebaut | Hitzone-Skins für alle Panzer der Stufen IV–XI, die im ProTanki-Pack fehlen | an |
| [Anpassen-Suche](#2-anpassen-suche) | 1.5.0 | Suchfeld, Favoriten und Filter in der Garage unter „Anpassen“ | an |
| [Replay-Aufräumer](#3-replay-aufräumer) | 1.2.0 | sortiert und benennt Replays automatisch | aus |
| [Minimap größer](#4-minimap-größer) | 1.9.0 | Minimap größer als das Spiel erlaubt, per Ziehen | aus |
| [ELO-Rechner](#5-elo-rechner-calculationelo--zusatz) | 1.0.0 (Zusatz) | CalculationElo von wgmods + Zwischenspeicher | aus |

Getestet mit **WoT 2.4.2.1 (EU)** zusammen mit dem **Aslain-Modpack**.

---

## Installation

1. [`Anno_Mods_WoT.zip`](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) laden, **komplett entpacken** (Rechtsklick → Alle extrahieren) und den Ordner **behalten**.
2. WoT schließen.
3. `Anno Mods.exe` starten.
   - Windows meldet beim ersten Start evtl. „Der Computer wurde durch Windows geschützt“, weil die exe nicht signiert ist: „Weitere Informationen“ → „Trotzdem ausführen“.
   - Geht die exe gar nicht, öffnet `Anno_Mods_installieren.bat` dasselbe Fenster.
4. Mods anhaken → **Installieren / Aktualisieren**.
5. WoT starten.

Das Programm findet den WoT-Ordner selbst, nimmt den Mod-Ordner, den WoT wirklich lädt (aus `paths.xml`), merkt sich deine Haken und legt auf Wunsch eine Desktop-Verknüpfung an.

**Updates:** Das Programm schaut bei jedem Start auf GitHub nach einer neuen Version und holt sie selbst. Ohne Internet geht es mit der vorhandenen Version weiter.

**Nach einem Aslain-Update oder WoT-Patch:** Erst Aslain für die neue Version installieren, dann „Anno Mods“ starten und auf Installieren klicken.

**Entfernen:** „Alles entfernen“ im Programm nimmt alle Anno Mods wieder raus. Das ProTanki-Pack bleibt, deine Replays bleiben so einsortiert, wie sie sind.

**Prüfen:** zeigt, ob alles da ist und ob es doppelte Pakete oder Dateien gibt. Ändert nichts.

---

## Anno Mod Menu (Einstellungen im Spiel)

Alle Anno-Mods lassen sich im Spiel einstellen: in der Garage **Mod Menu** öffnen (Mod-Menu-Knopf → Einstellungen öffnen → Mod Menu, oder Strg+P) und links **„Anno Mod Menu“** wählen. Jede installierte Anno-Mod hat dort einen eigenen Reiter.

- Es zeigt **nur die Anno-Mods, die installiert sind**, jede mit eigenem Reiter. Eine eigene Menü-Mod braucht es nicht: jede Anno-Mod bringt den kleinen Menü-Kern selbst mit (unter eigenem Dateinamen, damit sich die Pakete nicht stören). Der neueste Kern übernimmt.
- **Hitzone:** wann die Hitzone-Skins kommen (beim Anvisieren oder per Taste), nur bei Gegnern, aus bei Arty, Umrandung; Tarnung des anvisierten Gegners ausblenden, 3D-Stile bei Gegnern entfernen.
- **Anpassen-Suche:** Suchfeld an/aus, Position, Haken „An anderen Fahrzeugen“.
- **Replay-Aufräumer:** automatisch an/aus, Behalten-ab-Faktoren, Mindeststufe, Tage, Ass/Orden/Erfolgsmarkierung, Modi aussortieren, Ordner und Umbenennen.
- **Minimap:** an/aus, Faktor, Ziehen mit Strg+Alt an/aus.
- Gespeichert wird in denselben Dateien, die die Mods und das Programm Anno Mods benutzen (`mods/configs/…`, `replay_aufraeumer/einstellungen.txt`).
- Braucht das [Mod Menu von Aslain](https://github.com/Aslain/modmenu) (bei Aslain dabei) oder die alte modsSettingsApi. Ohne beides laufen die Mods einfach mit ihren Dateien weiter.
- Quelltext: [`quellen/anno_mod_menu/`](quellen/anno_mod_menu/).

## 1. Hitzone-Skins Erweiterung

Erweiterung zum [Hitzone-Pack von ProTanki](https://hjundaj.com/hit-zones-zoom-effect-protanki/): zusätzliche Skins für alle Panzer der Stufen IV–XI, die dort fehlen (aktuell über 500), im selben weißen Stil. Wie beim ProTanki-Pack sieht man den Skin nur, wenn man einen Gegner anvisiert.

Markiert sind:
- **Munitionslager** – Granaten
- **Kraftstofftank** – Plakette mit Flamme
- **Motor** – Zahnrad mit Flamme
- **Besatzung** – Fahrer, Kommandant, Richtschütze, Ladeschütze, Funker
- **Funkgerät** – Funk-Symbol

Die Zonen werden aus den Treffer-Heatmaps von [WOTInspector / Armor Inspector](https://wotinspector.com) berechnet und auf das echte 3D-Modell des Panzers gelegt. Symbole landen nur auf sinnvollen Stellen (keine Besatzung auf Kettenabdeckungen, Fahrer und Funker nie auf dem Turm) und werden nicht an Textur-Nähten abgeschnitten. Auch auf große Entfernung (niedrige Detailstufen) bleibt die Hitzone sichtbar.

**Tarnungs-Entferner** (immer dabei): blendet beim Anvisieren die Tarnung bzw. den 3D-Stil des Gegners aus, damit die Zonen sichtbar sind. Eigene Panzer und Verbündete bleiben unverändert.

**Trefferdaten teilen** (Standard: an, abschaltbar): Damit die Zonen genauer werden und auch Panzer ohne WOTInspector-Daten Zonen bekommen, merkt sich die Mod im Gefecht, wo **dein eigener** Panzer getroffen wurde und welches Modul oder welcher Besatzer dabei beschädigt wurde. Erst **nach dem Gefecht**, zurück in der Garage, wird das an den Anno-Server geschickt. Siehe [Trefferdaten teilen und Datenschutz](#trefferdaten-teilen-und-datenschutz).

**Voraussetzung:** das ProTanki-Hitzone-Pack (`Hit_Zones_By_ProTanki.zip`). Das Programm lädt und installiert es selbst. Klappt der Download nicht, lade die Zip von [hjundaj.com](https://hjundaj.com/hit-zones-zoom-effect-protanki/) in deinen Downloads-Ordner (nicht entpacken) und starte das Programm nochmal. Das ProTanki-Pack ist **nicht** in dieser Zip enthalten.

Alte Emets-Skins (Aslain bis WoT 2.4.2.0) verschiebt das Programm nach `<WoT>\hitzone_backup\`. Gelöscht wird nichts.

## 2. Anpassen-Suche

In der Garage unter **Anpassen** gibt es oben am Filter-Fenster ein Feld „Suchen…“. Tippen, und die Leiste zeigt nur noch passende Teile (2D-Stile, Tarnungen, Embleme, Inschriften, Lacke, Projektionen …).

- **Favoriten:** Rechtsklick auf ein Teil → zu Favoriten. Schalter „Favoriten“ zeigt nur diese.
- **Schalter „Besitz“:** nur Teile, die du hast (im Depot oder auf einem Panzer).
- **Schalter „Nicht drauf“:** nur Teile, die nicht schon auf diesem Panzer sind.
- **„Angebracht auf: …“:** zeigt, auf welchen Panzern ein Teil gerade ist.
- **„Abnehmen von: <Panzer>“** (Rechtsklick): nimmt ein 2D-Stil oder ein Einzelteil von einem anderen Panzer ab, ohne dorthin wechseln zu müssen. 3D-Stile, Miet- und gebundene Teile sind ausgenommen.
- Der Haken „An anderen Fahrzeugen“ ist bei jedem Spielstart an.
- „x“ oder „Filter zurücksetzen“ leert alles.

**Voraussetzung:** `net.openwg.gameface` (ist im Aslain-Modpack dabei).
Favoriten: `<WoT>\mods\configs\c11n_search_favoriten.json`.

## 3. Replay-Aufräumer

Sortiert den Ordner `replays` automatisch: einmal bei jedem Spielstart im Hintergrund und danach jedes neue Replay nach dem Gefecht.

- **Ordner nach Modus:** `Random\<Panzer>`, `Bollwerk\Stufe X`, `Vorstoß\Stufe X`, `Onslaught\…`, `Turnier`, `Weltkarte`, `Training` …
- **Lesbare Namen:** `Datum_Modus_Panzer_Karte_Schaden_Aufklärung_Ergebnis`
- **Random-Gefechte bleiben**, wenn Schaden oder Aufklärung + Ketten-Hilfe mindestens das 1,25-fache der eigenen HP sind, außerdem immer bei Ace, Orden, neuer Erfolgsmarkierung und aus den letzten 7 Tagen. Eigener Ordner „3 Erfolgsmarkierungen“.
- **Schwache Randoms, Stufe I–IV und Event-Modi** → `replays\aussortiert`, Replays alter Spielversionen → `replays\alte_version`.
- **Es wird nie etwas gelöscht.** Aussortiertes löschst du selbst.

Einstellungen (Faktoren, Mindeststufe …): `<WoT>\replay_aufraeumer\einstellungen.txt` (entsteht beim ersten Start). Mit installiertem Python gibt es dort `Replays_aufraeumen.bat` (Probelauf, Rückgängig mit `--rueckgaengig`).

## 4. Minimap größer

Macht die Minimap im Gefecht größer (oder kleiner) als die Stufen, die das Spiel erlaubt, unabhängig von der Interface-Skalierung. Gedacht für große Monitore.

- **Größe einstellen:** im Gefecht **Strg+Alt** halten, links oben in die Minimap klicken (Doppelpfeil) und ziehen. Beim Loslassen wird die Größe gespeichert.
- Die Minimap-Tasten aus den WoT-Einstellungen gehen weiter.
- Pingen mit Strg+Klick funktioniert wie gewohnt.
- Die Karte bleibt unten rechts und wird nie größer als der freie Platz.
- Nur die Größe, keine Zusatzinfos.

Startwert wählst du im Programm (1,25× bis 2,5×). Einstellung: `<WoT>\mods\configs\anno_minimap.json`.
Hinweis: Mit „Centered Minimap“ (gravity) wirkt die Mod nicht, weil die die normale Minimap ersetzt.

## 5. ELO-Rechner (CalculationElo + Zusatz)

Zeigt im Festungsgefecht, wie viel ELO du bei Sieg oder Niederlage gewinnst bzw. verlierst. Das Programm lädt dafür das Original **CalculationElo** von _Under_Pressure_ ([wgmods.net/7415](https://wgmods.net/7415)) direkt von wgmods und installiert dazu unseren kleinen Zusatz `anno.elo_zusatz`:

- **Zwischenspeicher:** merkt sich die letzten Clan- und Festungswerte und nimmt sie, wenn die Clan-Schnittstelle von Wargaming nicht antwortet (auch nach einem Neustart).
- **Stufe XI:** Gefechte mit Stufe-XI-Panzern werden mit der 10er-ELO gerechnet (eine 11er-ELO gibt es nicht).

Das Original ist **nicht** in dieser Zip enthalten, es kommt immer von wgmods.net.

---

## Fair Play

Alle Mods sind rein optisch bzw. Komfort-Mods. Sie zeigen nichts an, was das Spiel nicht selbst weiß oder was man nicht auch ohne Mod sehen könnte (die Hitzones kommen aus öffentlichen Treffer-Statistiken). Nach der aktuellen Liste verbotener Mods von Wargaming sind sie nicht verboten. Die Nutzung bleibt trotzdem auf eigene Verantwortung, Wargaming kann die Regeln jederzeit ändern.

## Was das Programm im Internet macht

- **GitHub** (dieses Repo): nach einer neuen Version schauen und sie laden.
- **hjundaj.com**: das ProTanki-Hitzone-Pack laden, falls es fehlt.
- **wgmods.net**: CalculationElo laden, wenn der ELO-Rechner angehakt ist.

Im Spiel schickt die Hitzone-Mod nach dem Gefecht anonyme Trefferdaten (abschaltbar, siehe [Trefferdaten teilen](#trefferdaten-teilen-und-datenschutz)). Sonst wird nichts gesendet, und es gibt keine Statistiken oder Konten.

## Trefferdaten teilen und Datenschutz

Die Hitzone-Mod (Tarnungs-Entferner, ab Version 1.5) kann anonym Trefferdaten teilen. Daraus berechnet der nächtliche Bau zusätzlich zu den WOTInspector-Heatmaps, wo Munition, Motor, Tank und Besatzung sitzen.

- **Was:** pro Gefecht, in dem an deinem Panzer etwas beschädigt wurde: Panzertyp, Wannen- und Turmmodell, für jeden Treffer auf dich der Trefferpunkt am Modell, Schussrichtung, Ergebnis (Durchschlag, Abpraller …) und die Gefechts-Nummer des Schützen (nur zum Zuordnen, sie ist nach dem Gefecht wertlos), dazu welche Module/Besatzer wann beschädigt wurden, der Gefechtsmodus und die Mod-Version.
- **Was nicht:** keine Spielernamen, keine Account-ID, keine Clan-Daten, nichts über Gegner, keine Karte, keine Position auf der Karte.
- **Wann:** nur nach dem Gefecht, in der Garage. Im Gefecht wird nichts gesendet und nichts angezeigt.
- **Kennung:** eine zufällige Nummer dieser Installation (`mods/configs/anno_hitzone.json`), nur gegen Missbrauch (höchstens 60 Gefechte pro Tag). Der Server speichert davon nur einen nicht umkehrbaren Hash. IP-Adressen werden nicht gespeichert.
- **Wohin:** ein Cloudflare Worker mit D1-Datenbank (Quelltext in [`server/treffer/`](server/treffer/)). Der Bau auf GitHub holt die Daten nachts ab.
- **Abschalten:** Mod Menu → Reiter **Hitzone** → „Trefferdaten teilen“ aus. Dann wird nichts mehr gesammelt, und noch nicht gesendete Dateien werden gelöscht.
- **Replays:** Beim Anschauen eines Replays liest die Mod mit, speichert aber nur lokal unter `mods/configs/anno_hitzone/treffer/test/` (zum Prüfen) und schickt nichts.

## Probleme?

- **Mods sind nach einem Aslain-Update weg:** Programm starten → Installieren.
- **Etwas fehlt oder ist doppelt:** „Prüfen“ im Programm, dann „Installieren“.
- **Log:** Knopf „Log“ im Programm (`hitzone_installer_log.txt`). Bei Fragen oder Fehlern bitte ein [Issue](https://github.com/Anno2003-TM/Mods-WOT-Anno/issues) mit dem Log aufmachen.

## Credits und Erlaubnisse

- **Moduldaten:** [WOTInspector / Armor Inspector](https://wotinspector.com). Vielen Dank an **reven86** für die Erlaubnis, die Heatmap-Daten zu nutzen. Dazu kommen die geteilten Trefferdaten der Hitzone-Nutzer.
- **Hitzone-Pack und Skinner:** ProTanki ([hjundaj.com](https://hjundaj.com/hit-zones-zoom-effect-protanki/)). Nicht enthalten, wird vom Original geladen. Unsere Symbole sind selbst gezeichnet.
- **CalculationElo:** _Under_Pressure_ ([wgmods.net/7415](https://wgmods.net/7415)). Nicht enthalten, wird vom Original geladen.
- **GameFace-Bibliothek:** [OpenWG](https://github.com/OpenWG-Team) (`net.openwg.gameface`, kommt über Aslain).
- World of Tanks ist eine Marke von Wargaming. Dieses Projekt ist nicht mit Wargaming verbunden.

---

## Für Entwickler: wie die Releases entstehen

Gebaut wird automatisch hier auf GitHub (Workflow „Anno Mods bauen“, `.github/workflows/hitzone-bauen.yml`):

- jede Nacht (neue Heatmaps von WOTInspector, ein neues Release höchstens alle 7 Tage),
- wenn neue Spieldaten da sind (nach einem WoT-Patch oder neuem ProTanki-Pack lädt ein PC die nötigen Modelldateien in ein privates Lager),
- wenn sich hier eine Mod oder der Bau-Code ändert.

Ein neues Release gibt es nur, wenn sich der Inhalt wirklich geändert hat. Fehlen bei einem Bau auffällig viele Heatmaps oder Modelle, wird nichts veröffentlicht.

**Neue Mod-Version:** neue `.wotmod` in `mods/` (Anpassen-Suche), `mods/eigene/` (Replay-Aufräumer) oder `mods/zusatz/` (Minimap, ELO-Zusatz) legen, alte Version löschen, committen.

| Ordner | Inhalt |
|---|---|
| `bau/` | Bau-Skript `update.py`, Skin-Bibliothek `lib/`, Symbole `icons/`, Programm-Vorlage `vorlage/` |
| `bau/ci/` | holt auf GitHub die Spieldaten aus dem privaten Lager |
| `bau/werkzeuge/` | Prüfwerkzeug für die Symbol-Platzierung |
| `pc/` | `daten_hochladen.py` + Windows-Aufgabe „Anno Automatik“ (läuft auf dem PC mit WoT) |
| `mods/` | fertige Mods, die in die Zip kommen |
| `replay_aufraeumer/` | Skript des Replay-Aufräumers |
