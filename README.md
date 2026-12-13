# Anno Mods für World of Tanks

Eigene Mods für World of Tanks (EU), gebündelt im **Anno Mod Manager** (`Anno Mods.exe`): anhaken, installieren, fertig. Das Programm hält die Mods aktuell und nimmt Abgewähltes wieder raus.

**Download:** [neuestes Release → `Anno_Mods_WoT.zip`](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) · getestet mit WoT 2.4.2.1 und dem Aslain-Modpack

| Mod | Was sie macht |
|---|---|
| [Hit Zones Extended](#hit-zones-extended) | Hitzone-Skins für über 500 Panzer (Stufe IV–XI), die im ProTanki-Pack fehlen, plus Tarnung aus beim Anvisieren |
| [Camo Organizer](#camo-organizer) | Panel im Anpassen-Menü: Suche, Favoriten, Ausblenden, Teile von anderen Panzern holen |
| [Minimap XL](#minimap-xl) | Minimap größer als das Spiel erlaubt, per Ziehen |
| [Clan ELO](#clan-elo) | ELO beider Clans und ELO-Gewinn/-Verlust im Festungsgefecht |
| [Replay Sorter](#replay-sorter) | sortiert und benennt Replays automatisch |
| [Anno Settings](#anno-settings) | alle Anno-Mods im Spiel einstellen (Mod Menu) |

---

## Hit Zones Extended

![Hit Zones Extended am T803 (Stufe XI): Munition, Tank, Fahrer](bilder/hit_zones_t803.jpg)

Ergänzt das [Hitzone-Pack von ProTanki](https://hjundaj.com/hit-zones-zoom-effect-protanki/) um alle Panzer der Stufen IV–XI, die dort fehlen, im selben weißen Stil. Den Skin sieht man nur, wenn man einen Gegner anvisiert.

Markiert werden Munitionslager (Granaten), Kraftstofftank (Plakette mit Flamme), Motor (Zahnrad mit Flamme), Besatzung und Funkgerät. Die Zonen kommen aus den Treffer-Statistiken von [WOTInspector](https://wotinspector.com) und liegen auf dem echten 3D-Modell.

**Tarnung aus:** Beim Anvisieren wird die Tarnung bzw. der 3D-Stil des Gegners ausgeblendet, damit die Zonen sichtbar sind.

Braucht das ProTanki-Pack. Fehlt es, lädt die Mod es beim ersten Spielstart selbst vom Original (hjundaj.com), egal ob mit oder ohne Mod Manager installiert.

## Camo Organizer

![Camo Organizer: eigene Designs (links) und Holen von anderen Panzern (rechts)](bilder/camo_organizer.jpg)

In der Garage unter **Anpassen** zeigt ein Panel alle Designs, die du besitzt, als Bildkarten.

- **Suche** und Kategorien (3D-Stile, 2D-Stile, Tarnungen, Lacke, Decals …)
- **Favoriten** per Stern
- **Ausblenden**, was du nie brauchst
- **Von anderen Panzern holen:** nimmt ein Teil dort ab und bringt es hier an, ohne den Panzer zu wechseln
- Filter „Besitz“ und „Nicht auf diesem Panzer“

Braucht `net.openwg.gameface` (im Aslain-Modpack dabei).

## Minimap XL

Macht die Minimap größer, als das Spiel erlaubt. Gedacht für große Monitore. Im Gefecht **Strg+Alt** halten und die Minimap an der linken oberen Ecke größer ziehen, die Größe wird gemerkt. Nur die Größe ändert sich, keine Zusatzinfos.

## Clan ELO

![Clan ELO im Festungsgefecht](bilder/clan_elo.png)

Zeigt im Festungsgefecht (Vorstoß und Festungsschlacht) ein kleines Feld mit der ELO beider Clans, wie viel ELO dein Clan bei Sieg bekommt und bei Niederlage verliert, dazu Siegquote und Gefechte der letzten 28 Tage. Mit Strg verschiebbar. Gerechnet nach den [Elo-Regeln von Wargaming](https://worldoftanks.eu/de/content/strongholds_guide/elo_rating/).

## Replay Sorter

Räumt den Ordner `replays` automatisch auf, bei jedem Spielstart und nach jedem Gefecht:

```
replays\
  Random\Leopard 1\2026-11-30_2215_Random_Leopard 1_Prokhorovka_3120dmg_1800spot_Sieg.wotreplay
  Vorstoß\Stufe X\…
  3 Erfolgsmarkierungen\…
  aussortiert\        ← schwache Gefechte, Stufe I–IV, Event-Modi
  alte_version\       ← Replays alter Spielversionen
```

Gute Gefechte (viel Schaden oder Aufklärung, Ace, Orden, Erfolgsmarkierung, die letzten 7 Tage) bleiben. **Gelöscht wird nie etwas.**

## Anno Settings

![Anno Settings im Mod Menu](bilder/anno_settings.jpg)

Alle Anno-Mods lassen sich im Spiel einstellen: in der Garage **Mod Menu** öffnen (Strg+P) und links **„Anno Settings“** wählen. Jede installierte Anno-Mod hat dort einen eigenen Reiter. Braucht das Mod Menu (bei Aslain dabei).

---

## Installation

1. [`Anno_Mods_WoT.zip`](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) laden und komplett entpacken.
2. WoT schließen, `Anno Mods.exe` starten (Windows-Warnung: „Weitere Informationen“ → „Trotzdem ausführen“).
3. Mods anhaken → **Installieren / Aktualisieren**.

Nach einem WoT-Patch oder Aslain-Update: erst Aslain, dann nochmal Anno Mods → Installieren.

**Ohne Programm:** Die Mods liegen auch einzeln im [Release](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest): die `.wotmod`-Dateien nach `mods/<WoT-Version>`, Hit Zones als `Hit_Zones_Extended.zip` einfach in den WoT-Ordner entpacken. Updates gibt es dann aber nur von Hand.

## Fair Play

Reine Optik- und Komfort-Mods. Sie zeigen nichts, was das Spiel nicht selbst weiß, und stehen nicht auf der Liste verbotener Mods von Wargaming. Nutzung auf eigene Verantwortung.

## Datenschutz

Hit Zones Extended schickt nach dem Gefecht anonym, wo **dein eigener** Panzer getroffen wurde und was dabei kaputtging, damit die Zonen genauer werden. Keine Namen, keine Account-ID, nichts über Gegner. Abschaltbar unter Anno Settings → Hit Zones → „Trefferdaten teilen“. Sonst sendet nichts etwas, außer der Update-Prüfung auf GitHub, dem einmaligen Download des ProTanki-Packs von hjundaj.com (nur wenn es fehlt) und (nur Clan ELO) der Abfrage der öffentlichen Festungsdaten bei Wargaming.

## Credits

- **Moduldaten:** [WOTInspector / Armor Inspector](https://wotinspector.com). Vielen Dank an **reven86** für die Erlaubnis, die Heatmap-Daten zu nutzen.
- **Hitzone-Pack und Skinner:** ProTanki ([hjundaj.com](https://hjundaj.com/hit-zones-zoom-effect-protanki/)), nicht enthalten, wird vom Original geladen. Unsere Symbole sind selbst gezeichnet.
- **GameFace-Bibliothek:** [OpenWG](https://github.com/OpenWG-Team).
- World of Tanks ist eine Marke von Wargaming. Dieses Projekt ist nicht mit Wargaming verbunden.

## Lizenz

© 2026 Anno. Alle Rechte vorbehalten, siehe [`LICENSE.txt`](LICENSE.txt). Herunterladen und benutzen darf jeder. Weiterverbreiten oder Verändern nur mit Erlaubnis; Aufnahme in Modpacks (z. B. Aslain) gern nach kurzer Absprache. Fragen und Fehler: [Issues](https://github.com/Anno2003-TM/Mods-WOT-Anno/issues).
