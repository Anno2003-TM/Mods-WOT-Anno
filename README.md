# Anno Mods für World of Tanks

Eigene Mods für World of Tanks (EU-Client), gebündelt in einem Programm: **Anno Mod Manager** (`Anno Mods.exe`). Du hakst an, was du willst, das Programm installiert es, hält es aktuell und nimmt Abgewähltes wieder raus.

> Die Hitzone-Skins beruhen fast vollständig auf den Treffer-Daten von [WOTInspector / Armor Inspector](https://wotinspector.com). Vielen Dank an **reven86** für die Erlaubnis, sie zu nutzen.

**Download:** [neuestes Release → `Anno_Mods_WoT.zip`](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest)

| Mod | Version | Was sie macht | Standard |
|---|---|---|---|
| [Hit Zones Extended](#1-hit-zones-extended) | wird laufend neu gebaut | Hitzone-Skins für alle Panzer der Stufen IV–XI, die im ProTanki-Pack fehlen | an |
| [Camo Organizer](#2-camo-organizer) | 2.2.0 | Panel mit Bildkarten, Suche, Favoriten, Ausblenden und Holen von anderen Panzern in der Garage unter „Anpassen“ | an |
| [Replay Sorter](#3-replay-sorter) | 1.3.0 | sortiert und benennt Replays automatisch | aus |
| [Minimap XL](#4-minimap-xl) | 1.9.2 | Minimap größer als das Spiel erlaubt, per Ziehen | aus |
| [Clan ELO](#5-clan-elo) | 1.1.0 | ELO beider Clans und ELO bei Sieg/Niederlage im Festungsgefecht | aus |

Frühere Namen: Hit Zones Extended = Hitzone-Skins Erweiterung, Camo Organizer = Anpassen-Suche, Replay Sorter = Replay-Aufräumer, Minimap XL = Minimap größer, Clan ELO = ELO-Rechner, Anno Settings = Anno Mod Menu, Anno Mod Manager = Programm „Anno Mods“. Dateinamen und IDs (`anno.c11n_search`, `anno.replays` …) sind gleich geblieben.

Getestet mit **WoT 2.4.2.1 (EU)** zusammen mit dem **Aslain-Modpack**.

**Sprachen:** Alle Texte im Spiel gibt es in 16 Sprachen (EN, PL, PT, ES, IT, JP, FR, RU, DE, KO, CN, CZ, UA, NL, HU, TR). Die Mods folgen der Sprache des Mod Menu, sonst der Spielsprache, sonst Englisch. Die Übersetzungen liegen in [`quellen/sprachen/`](quellen/sprachen/) und sind maschinell erstellt: Korrekturen von Muttersprachlern sind willkommen. Kurzbeschreibungen für Aslain: [`aslain/beschreibungen.md`](aslain/beschreibungen.md).

---

## Installation

1. [`Anno_Mods_WoT.zip`](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) laden (nur das Programm, unter 100 KB), **komplett entpacken** (Rechtsklick → Alle extrahieren) und den Ordner **behalten**.
2. WoT schließen.
3. `Anno Mods.exe` starten.
   - Windows meldet beim ersten Start evtl. „Der Computer wurde durch Windows geschützt“, weil die exe nicht signiert ist: „Weitere Informationen“ → „Trotzdem ausführen“.
   - Geht die exe gar nicht, öffnet `Anno_Mods_installieren.bat` dasselbe Fenster.
4. Mods anhaken → **Installieren / Aktualisieren**.
5. WoT starten.

Das Programm findet den WoT-Ordner selbst, nimmt den Mod-Ordner, den WoT wirklich lädt (aus `paths.xml`), merkt sich deine Haken und legt auf Wunsch eine Desktop-Verknüpfung an.

**Updates:** Das Programm schaut bei jedem Start auf GitHub nach einer neuen Version und holt sie selbst. Ohne Internet geht es mit der vorhandenen Version weiter.

**Nach einem Aslain-Update oder WoT-Patch:** Erst Aslain für die neue Version installieren, dann Anno Mod Manager (`Anno Mods.exe` bzw. die Verknüpfung „Anno Mods“) starten und auf Installieren klicken.

**Entfernen:** „Alles entfernen“ im Programm nimmt alle Anno Mods wieder raus. Das ProTanki-Pack bleibt, deine Replays bleiben so einsortiert, wie sie sind.

**Prüfen:** zeigt, ob alles da ist und ob es doppelte Pakete oder Dateien gibt. Ändert nichts.

---

## Anno Settings (Einstellungen im Spiel)

Alle Anno-Mods lassen sich im Spiel einstellen: in der Garage **Mod Menu** öffnen (Mod-Menu-Knopf → Einstellungen öffnen → Mod Menu, oder Strg+P) und links **„Anno Settings“** wählen. Jede installierte Anno-Mod hat dort einen eigenen Reiter.

- Es zeigt **nur die Anno-Mods, die installiert sind**, jede mit eigenem Reiter. Eine eigene Menü-Mod braucht es nicht: jede Anno-Mod bringt den kleinen Menü-Kern selbst mit (unter eigenem Dateinamen, damit sich die Pakete nicht stören). Der neueste Kern übernimmt.
- **Hit Zones:** wann die Hitzone-Skins kommen (beim Anvisieren oder per Taste), nur bei Gegnern, aus bei Arty, Umrandung; Tarnung des anvisierten Gegners ausblenden, 3D-Stile bei Gegnern entfernen.
- **Camo Organizer:** Panel an/aus, Deckkraft, Panel-Position zurücksetzen, Haken „An anderen Fahrzeugen“.
- **Replay Sorter:** automatisch an/aus, Behalten-ab-Faktoren, Mindeststufe, Tage, Ass/Orden/Erfolgsmarkierung, Modi aussortieren, Ordner und Umbenennen.
- **Minimap XL:** an/aus, Faktor, Ziehen mit Strg+Alt an/aus.
- **Clan ELO:** an/aus, immer oder per Taste, welche Zeilen, Farben, Position zurücksetzen.
- Gespeichert wird in denselben Dateien, die die Mods und der Anno Mod Manager benutzt (`mods/configs/…`, `replay_aufraeumer/einstellungen.txt`).
- Braucht das [Mod Menu von Aslain](https://github.com/Aslain/modmenu) (bei Aslain dabei) oder die alte modsSettingsApi. Ohne beides laufen die Mods einfach mit ihren Dateien weiter.
- Quelltext: [`quellen/anno_mod_menu/`](quellen/anno_mod_menu/).

## 1. Hit Zones Extended

Erweiterung zum [Hitzone-Pack von ProTanki](https://hjundaj.com/hit-zones-zoom-effect-protanki/): zusätzliche Skins für alle Panzer der Stufen IV–XI, die dort fehlen (aktuell über 500), im selben weißen Stil. Wie beim ProTanki-Pack sieht man den Skin nur, wenn man einen Gegner anvisiert.

Markiert sind:
- **Munitionslager** – Granaten
- **Kraftstofftank** – Plakette mit Flamme
- **Motor** – Zahnrad mit Flamme
- **Besatzung** – Fahrer, Kommandant, Richtschütze, Ladeschütze, Funker
- **Funkgerät** – Funk-Symbol

Die Zonen werden aus den Treffer-Heatmaps von [WOTInspector / Armor Inspector](https://wotinspector.com) berechnet und auf das echte 3D-Modell des Panzers gelegt. Symbole landen nur auf sinnvollen Stellen (keine Besatzung auf Kettenabdeckungen, Fahrer und Funker nie auf dem Turm) und werden nicht an Textur-Nähten abgeschnitten. Auch auf große Entfernung (niedrige Detailstufen) bleibt die Hitzone sichtbar.

**Tarnung ausblenden** (fester Teil der Mod, `hitzone.nostyle`): blendet beim Anvisieren die Tarnung bzw. den 3D-Stil des Gegners aus, damit die Zonen sichtbar sind. Eigene Panzer und Verbündete bleiben unverändert.

**Trefferdaten teilen** (Standard: an, abschaltbar): Damit die Zonen genauer werden und auch Panzer ohne WOTInspector-Daten Zonen bekommen, merkt sich die Mod im Gefecht, wo **dein eigener** Panzer getroffen wurde und welches Modul oder welcher Besatzer dabei beschädigt wurde. Erst **nach dem Gefecht**, zurück in der Garage, wird das an den Anno-Server geschickt. Siehe [Trefferdaten teilen und Datenschutz](#trefferdaten-teilen-und-datenschutz).

**Voraussetzung:** das ProTanki-Hitzone-Pack (`Hit_Zones_By_ProTanki.zip`). Das Programm lädt und installiert es selbst. Klappt der Download nicht, lade die Zip von [hjundaj.com](https://hjundaj.com/hit-zones-zoom-effect-protanki/) in deinen Downloads-Ordner (nicht entpacken) und starte das Programm nochmal. Das ProTanki-Pack ist **nicht** in dieser Zip enthalten.

Alte Emets-Skins (Aslain bis WoT 2.4.2.0) verschiebt das Programm nach `<WoT>\hitzone_backup\`. Gelöscht wird nichts.

## 2. Camo Organizer

In der Garage unter **Anpassen** steht rechts ein Panel mit allen Designs, die du besitzt (im Depot oder auf einem deiner Panzer). Kaufbares aus dem Shop zeigt es nicht. Das Panel lässt sich an der Kopfzeile verschieben und mit „–“ einklappen. Position und Zustand werden gemerkt.

- **Bildkarten:** Vorschau, Name, Anzahl im Depot (× 1, × 2 …), „drauf“ für Teile auf diesem Panzer.
- **Kategorien:** 3D-Stile, 2D-Stile, Tarnungen, Lacke, Decals, Embleme, Inschriften, Anbauteile, Effekte, jeweils mit Anzahl. Ein Klick schaltet auch die Leiste unten auf diesen Reiter.
- **Klick auf eine Karte** bringt das Teil an wie ein Klick in der Leiste (Modus und Reiter wechseln von selbst). Fertig wie immer mit „Anwenden“.
- **Suche** im Panel filtert Panel und Leiste gleichzeitig.
- **Ausblenden:** Knopf auf der Karte (oder Rechtsklick in der Leiste). Das Teil verschwindet aus der Leiste, für alle Panzer. Reiter „Ausgeblendet“ zeigt alles Ausgeblendete, einzeln oder mit „Alle zurückholen“ zurück.
- **Auf anderen Panzern:** Teile, die du nur noch auf anderen Panzern hast. „Holen von <Panzer>“ nimmt es dort ab und bringt es hier an (keine 3D-Stile, keine Miet- oder gebundenen Teile).

- **Favoriten:** Stern auf der Karte oder Rechtsklick auf ein Teil. Schalter „Favoriten“ zeigt nur diese.
- **Schalter „Besitz“:** nur Teile, die du hast (im Depot oder auf einem Panzer).
- **Schalter „Nicht drauf“:** nur Teile, die nicht schon auf diesem Panzer sind.
- **„Angebracht auf: …“:** zeigt, auf welchen Panzern ein Teil gerade ist.
- **„Abnehmen von: <Panzer>“** (Rechtsklick): nimmt ein 2D-Stil oder ein Einzelteil von einem anderen Panzer ab, ohne dorthin wechseln zu müssen. 3D-Stile, Miet- und gebundene Teile sind ausgenommen.
- Der Haken „An anderen Fahrzeugen“ ist bei jedem Spielstart an.
- „x“ oder „Filter zurücksetzen“ leert alles.

**Voraussetzung:** `net.openwg.gameface` (ist im Aslain-Modpack dabei).
Favoriten und Ausgeblendetes: `<WoT>\mods\configs\c11n_search_favoriten.json`.

## 3. Replay Sorter

Sortiert den Ordner `replays` automatisch: einmal bei jedem Spielstart im Hintergrund und danach jedes neue Replay nach dem Gefecht.

- **Ordner nach Modus:** `Random\<Panzer>`, `Bollwerk\Stufe X`, `Vorstoß\Stufe X`, `Onslaught\…`, `Turnier`, `Weltkarte`, `Training` …
- **Lesbare Namen:** `Datum_Modus_Panzer_Karte_Schaden_Aufklärung_Ergebnis`
- **Random-Gefechte bleiben**, wenn Schaden oder Aufklärung + Ketten-Hilfe mindestens das 1,25-fache der eigenen HP sind, außerdem immer bei Ace, Orden, neuer Erfolgsmarkierung und aus den letzten 7 Tagen. Eigener Ordner „3 Erfolgsmarkierungen“.
- **Schwache Randoms, Stufe I–IV und Event-Modi** → `replays\aussortiert`, Replays alter Spielversionen → `replays\alte_version`.
- **Es wird nie etwas gelöscht.** Aussortiertes löschst du selbst.

Einstellungen (Faktoren, Mindeststufe …): `<WoT>\replay_aufraeumer\einstellungen.txt` (entsteht beim ersten Start). Mit installiertem Python gibt es dort `Replays_aufraeumen.bat` (Probelauf, Rückgängig mit `--rueckgaengig`).

## 4. Minimap XL

Macht die Minimap im Gefecht größer (oder kleiner) als die Stufen, die das Spiel erlaubt, unabhängig von der Interface-Skalierung. Gedacht für große Monitore.

- **Größe einstellen:** im Gefecht **Strg+Alt** halten, links oben in die Minimap klicken (Doppelpfeil) und ziehen. Beim Loslassen wird die Größe gespeichert.
- Die Minimap-Tasten aus den WoT-Einstellungen gehen weiter.
- Pingen mit Strg+Klick funktioniert wie gewohnt.
- Die Karte bleibt unten rechts und wird nie größer als der freie Platz.
- Nur die Größe, keine Zusatzinfos.

Startwert wählst du im Programm (1,25× bis 2,5×). Einstellung: `<WoT>\mods\configs\anno_minimap.json`.
Hinweis: Mit „Centered Minimap“ (gravity) wirkt die Mod nicht, weil die die normale Minimap ersetzt.

## 5. Clan ELO

Zeigt im Festungsgefecht (Vorstoß und Festungsschlacht) ein kleines Feld mit:

- den Clan-Tags beider Teams,
- der ELO beider Clans für die Gefechtsstufe (VI, VIII oder X; **Stufe XI zählt als 10er-ELO**, eine 11er-ELO gibt es nicht),
- wie viel ELO dein Clan bei einem Sieg bekommt (+) und bei einer Niederlage verliert (−),
- Siegquote und Anzahl der Gefechte der letzten 28 Tage.

Gerechnet wird nach den [Elo-Regeln von Wargaming](https://worldoftanks.eu/de/content/strongholds_guide/elo_rating/) (K = 25 / 15 / 10 / 5 je nach ELO, nie unter 0). Die Werte kommen aus den öffentlichen Festungsdaten von Wargaming, die auch das Clanportal anzeigt. Die letzten Werte werden gespeichert (`mods/configs/anno_elo_cache.json`) und genommen, wenn Wargaming nicht antwortet, auch nach einem Neustart.

- **Verschieben:** Strg halten (Mauszeiger) und das Feld ziehen. Die Position wird gespeichert.
- **Einstellungen:** Mod Menu → Reiter **Clan ELO**: an/aus, immer oder nur solange eine Taste gedrückt ist, welche Zeilen, Farben, Position zurücksetzen. Datei: `mods/configs/anno_elo.json`.
- **Voraussetzung:** `net.openwg.gameface` (ist im Aslain-Modpack dabei).
- Ersetzt den früheren Weg über CalculationElo + `anno.elo_zusatz`; das Programm räumt beides beim Installieren weg, damit nicht zwei ELO-Felder erscheinen.

---

## Fair Play

Alle Mods sind rein optisch bzw. Komfort-Mods. Sie zeigen nichts an, was das Spiel nicht selbst weiß oder was man nicht auch ohne Mod sehen könnte (die Hitzones kommen aus öffentlichen Treffer-Statistiken). Nach der aktuellen Liste verbotener Mods von Wargaming sind sie nicht verboten. Die Nutzung bleibt trotzdem auf eigene Verantwortung, Wargaming kann die Regeln jederzeit ändern.

## Was das Programm im Internet macht

- **GitHub** (dieses Repo): nach einer neuen Version schauen und sie laden.
- **hjundaj.com**: das ProTanki-Hitzone-Pack laden, falls es fehlt.
- **Wargaming** (nur Clan ELO, nur im Festungsgefecht): Clan-ID zum Clan-Tag über die Clan-Suche und die Festungsdaten der beiden Clans abrufen. Es wird nichts gesendet außer den Clan-Tags bzw. Clan-IDs in der Abfrage.

Im Spiel schickt die Hitzone-Mod nach dem Gefecht anonyme Trefferdaten (abschaltbar, siehe [Trefferdaten teilen](#trefferdaten-teilen-und-datenschutz)). Sonst wird nichts gesendet, und es gibt keine Statistiken oder Konten.

## Trefferdaten teilen und Datenschutz

Hit Zones Extended (ab Version 1.5 des Spiel-Teils `hitzone.nostyle`) kann anonym Trefferdaten teilen. Daraus berechnet der nächtliche Bau zusätzlich zu den WOTInspector-Heatmaps, wo Munition, Motor, Tank und Besatzung sitzen.

- **Was:** pro Gefecht, in dem an deinem Panzer etwas beschädigt wurde: Panzertyp, Wannen- und Turmmodell, für jeden Treffer auf dich der Trefferpunkt am Modell, Schussrichtung, Ergebnis (Durchschlag, Abpraller …) und die Gefechts-Nummer des Schützen (nur zum Zuordnen, sie ist nach dem Gefecht wertlos), dazu welche Module/Besatzer wann beschädigt wurden, der Gefechtsmodus und die Mod-Version.
- **Was nicht:** keine Spielernamen, keine Account-ID, keine Clan-Daten, nichts über Gegner, keine Karte, keine Position auf der Karte.
- **Wann:** nur nach dem Gefecht, in der Garage. Im Gefecht wird nichts gesendet und nichts angezeigt.
- **Kennung:** eine zufällige Nummer dieser Installation (`mods/configs/anno_hitzone.json`), nur gegen Missbrauch (höchstens 60 Gefechte pro Tag). Der Server speichert davon nur einen nicht umkehrbaren Hash. IP-Adressen werden nicht gespeichert.
- **Wohin:** ein Cloudflare Worker mit D1-Datenbank (Quelltext in [`server/treffer/`](server/treffer/)). Der Bau auf GitHub holt die Daten nachts ab.
- **Abschalten:** Mod Menu → Reiter **Hit Zones** → „Trefferdaten teilen“ aus. Dann wird nichts mehr gesammelt, und noch nicht gesendete Dateien werden gelöscht.
- **Replays:** Beim Anschauen eines Replays liest die Mod mit, speichert aber nur lokal unter `mods/configs/anno_hitzone/treffer/test/` (zum Prüfen) und schickt nichts.

## Probleme?

- **Mods sind nach einem Aslain-Update weg:** Programm starten → Installieren.
- **Etwas fehlt oder ist doppelt:** „Prüfen“ im Programm, dann „Installieren“.
- **Log:** Knopf „Log“ im Programm (`hitzone_installer_log.txt`). Bei Fragen oder Fehlern bitte ein [Issue](https://github.com/Anno2003-TM/Mods-WOT-Anno/issues) mit dem Log aufmachen.

## Credits und Erlaubnisse

- **Moduldaten:** [WOTInspector / Armor Inspector](https://wotinspector.com). Vielen Dank an **reven86** für die Erlaubnis, die Heatmap-Daten zu nutzen. Dazu kommen die geteilten Trefferdaten der Hitzone-Nutzer.
- **Hitzone-Pack und Skinner:** ProTanki ([hjundaj.com](https://hjundaj.com/hit-zones-zoom-effect-protanki/)). Nicht enthalten, wird vom Original geladen. Unsere Symbole sind selbst gezeichnet.
- **Clan ELO:** eigener Code. Elo-Regeln und Festungsdaten von Wargaming. Die Idee stammt von CalculationElo (_Under_Pressure_, [wgmods.net/7415](https://wgmods.net/7415)), Code daraus ist nicht enthalten.
- **GameFace-Bibliothek:** [OpenWG](https://github.com/OpenWG-Team) (`net.openwg.gameface`, kommt über Aslain).
- World of Tanks ist eine Marke von Wargaming. Dieses Projekt ist nicht mit Wargaming verbunden.

## Lizenz

© 2026 Anno. **Alle Rechte vorbehalten.** Siehe [`LICENSE.txt`](LICENSE.txt).

Kurz: Die fertigen Mods aus den [Releases](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) darf jeder herunterladen und benutzen. Weiterverbreiten, Hochladen auf andere Seiten, Verändern, Zurückübersetzen oder als eigenes Werk ausgeben ist ohne meine Erlaubnis nicht gestattet. Aufnahme in Modpacks (z. B. Aslain) gern nach kurzer Absprache. Den Quellcode gebe ich bei Bedarf privat weiter. Die Credits oben dürfen nicht entfernt werden.

## Quellcode

Der Quellcode dieser Mods ist nicht öffentlich. Veröffentlicht werden nur die fertigen Mods (siehe [Releases](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest)). Für Modpack-Betreiber gebe ich den Quellcode bei Bedarf privat weiter – einfach ein [Issue](https://github.com/Anno2003-TM/Mods-WOT-Anno/issues) aufmachen oder mich anschreiben.
