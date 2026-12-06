# Mods-WOT-Anno

Eigene Mods für World of Tanks in einem Programm, **Anno Mods**:

1. **Hitzone-Skins Erweiterung** – ergänzt das Hitzone-Pack von ProTanki um Skins für Panzer der Stufen IV–XI, die dort fehlen (Munitionslager, Kraftstofftank, Motor, Besatzung). Man sieht sie nur beim Anvisieren eines Gegners. Der Tarnungs-Entferner kommt immer mit.
2. **Anpassen-Suche** – Suchfeld in der Garage unter „Anpassen“ (Favoriten, Filter, „Abnehmen von“).
3. **Replay-Aufräumer** – sortiert und benennt Replays (Aussortiertes wird verschoben, nicht gelöscht).
4. **Minimap größer** – Minimap über die Spielgrenze hinaus vergrößern.
5. **ELO-Rechner** – lädt CalculationElo von wgmods und ergänzt einen Zwischenspeicher für die Clan-Werte.

## Download und Installation

1. Unter [Releases](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) `Anno_Mods_WoT.zip` laden und komplett entpacken.
2. WoT schließen, `Anno Mods.exe` starten, Mods anhaken, **Installieren** klicken.

Das Programm holt sich beim Start selbst die neueste Version. Nach einem Aslain-Update oder WoT-Patch einfach nochmal starten und installieren.

## Wie die Releases entstehen

Gebaut wird automatisch hier auf GitHub (Workflow „Anno Mods bauen“, `.github/workflows/hitzone-bauen.yml`):

- jede Nacht (neue Moduldaten von WOTInspector),
- wenn neue Spieldaten da sind (nach einem WoT-Patch oder neuem ProTanki-Pack lädt ein PC die nötigen Spieldateien in ein privates Lager),
- wenn sich hier eine Mod oder der Bau-Code ändert (`mods/`, `bau/`, `replay_aufraeumer/`).

Ein neues Release gibt es nur, wenn sich der Inhalt wirklich geändert hat.

**Neue Mod-Version:** die neue `.wotmod` in `mods/` (Anpassen-Suche), `mods/eigene/` (Replay-Aufräumer) oder `mods/zusatz/` (Minimap, ELO-Zusatz) legen, alte Version löschen, committen.

| Ordner | Inhalt |
|---|---|
| `bau/` | Bau-Skript `update.py`, Skin-Bibliothek `lib/`, Symbole `icons/`, Programm-Vorlage `vorlage/` |
| `bau/ci/` | holt auf GitHub die Spieldaten aus dem privaten Lager |
| `pc/` | `daten_hochladen.py` + Einrichtung der Windows-Aufgabe „Anno Automatik“ (läuft auf dem PC mit WoT) |
| `mods/` | fertige Mods, die in die Zip kommen |

## Credits

- **Moduldaten:** [WOTInspector / Armor Inspector](https://wotinspector.com) – vielen Dank an **reven86** für die Erlaubnis, die Heatmap-Daten zu nutzen.
- **Hitzone-Pack:** ProTanki ([hjundaj.com](https://hjundaj.com/hit-zones-zoom-effect-protanki/)) – nicht enthalten, das Programm nutzt deine Kopie.
- **ELO-Rechner:** CalculationElo von _Under_Pressure_ ([wgmods.net/7415](https://wgmods.net/7415)) – wird vom Original geladen.

## Hinweis

Das sind rein optische bzw. Komfort-Mods. Nach der aktuellen Liste verbotener Mods von Wargaming sind sie nicht verboten. Die Nutzung bleibt trotzdem auf eigene Verantwortung, denn Wargaming kann die Regeln jederzeit ändern.
