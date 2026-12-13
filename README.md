# Anno Mods for World of Tanks

Mods for World of Tanks (EU), bundled in the **Anno Mod Manager** (`Anno Mods.exe`): tick what you want, install, done. The program keeps the mods up to date and removes anything you untick.

**Download:** [latest release → `Anno_Mods_WoT.zip`](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) · tested with WoT 2.4.2.1 and the Aslain modpack

| Mod | What it does |
|---|---|
| [Hit Zones Extended](#hit-zones-extended) | Hit zone skins for 500+ tanks (tier IV–XI) missing from the ProTanki pack, plus camo off when aiming |
| [Camo Organizer](#camo-organizer) | Panel in the customization screen: search, favorites, hide, take items from your other tanks |
| [Minimap XL](#minimap-xl) | Minimap bigger than the game allows, resized by dragging |
| [Clan ELO](#clan-elo) | ELO of both clans and ELO gain/loss in stronghold battles |
| [Replay Sorter](#replay-sorter) | Sorts and renames your replays automatically |
| [Anno Settings](#anno-settings) | Configure all Anno mods in game (Mod Menu) |

All in-game texts are available in 16 languages and follow your game language.

---

## Hit Zones Extended

![Hit Zones Extended on the T803 (tier XI): ammo rack, fuel tank, driver](bilder/hit_zones_t803.jpg)

Extends the [ProTanki hit zone pack](https://hjundaj.com/hit-zones-zoom-effect-protanki/) with every tier IV–XI tank it is missing, in the same white style. You only see the skin on the enemy you are aiming at.

Marked: ammo rack (shells), fuel tank (badge with flame), engine (gear with flame), crew and radio. The zones are calculated from the hit statistics of [WOTInspector](https://wotinspector.com) and placed on the real 3D model.

**Camo off:** while aiming, the enemy's camouflage or 3D style is hidden so the zones are visible.

Requires the ProTanki pack. If it is missing, the mod downloads it from the original source (hjundaj.com) on the first game start, with or without the Mod Manager.

## Camo Organizer

![Camo Organizer: your designs (left) and taking items from other tanks (right)](bilder/camo_organizer.jpg)

In the garage under **Customization**, a panel shows every design you own as picture cards.

- **Search** and categories (3D styles, 2D styles, camouflages, paints, decals …)
- **Favorites** with a star
- **Hide** what you never use
- **Take from other tanks:** removes an item from another tank and applies it here, without switching tanks
- Filters "Owned" and "Not on this tank"

Requires `net.openwg.gameface` (included in the Aslain modpack).

## Minimap XL

Makes the minimap bigger than the game allows. Made for large monitors. In battle, hold **Ctrl+Alt** and drag the top-left corner of the minimap; the size is saved. Only the size changes, no extra information.

## Clan ELO

![Clan ELO in a stronghold battle](bilder/clan_elo.png)

In stronghold battles a small panel shows the ELO of both clans, how much ELO your clan gains on a win and loses on a defeat, plus win rate and battles of the last 28 days. Move it while holding Ctrl. Calculated with [Wargaming's Elo rules](https://worldoftanks.eu/en/content/strongholds_guide/elo_rating/).

## Replay Sorter

Tidies up your `replays` folder automatically, on every game start and after every battle:

- folders by game mode (and by tank for random battles),
- readable file names: date, mode, tank, map, damage, spotting, result,
- good battles stay (high damage or spotting, Ace, medals, marks of excellence, the last 7 days),
- weak battles, tier I–IV and event modes go to a separate folder, replays of old game versions too.

**Nothing is ever deleted.**

## Anno Settings

![Anno Settings in the Mod Menu](bilder/anno_settings.jpg)

All Anno mods can be configured in game: open the **Mod Menu** in the garage and pick **"Anno Settings"** on the left. Every installed Anno mod has its own tab. Requires the Mod Menu (included in Aslain).

---

## Installation

1. Download [`Anno_Mods_WoT.zip`](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) and extract it completely.
2. Close WoT and start `Anno Mods.exe` (Windows warning: "More info" → "Run anyway").
3. Tick the mods → **Installieren / Aktualisieren** (install / update). The program window is in German for now.

After a WoT patch or an Aslain update: install Aslain first, then run Anno Mods → Installieren again.

**Without the program:** every [release](https://github.com/Anno2003-TM/Mods-WOT-Anno/releases/latest) also has the mods as single files: put the `.wotmod` files into `mods/<WoT version>`, and extract `Hit_Zones_Extended.zip` into your WoT folder. Updates are manual then.

## Fair play

Visual and convenience mods only. They show nothing the game does not already know, and they are not on Wargaming's list of prohibited mods. Use at your own risk.

## Privacy

After a battle, Hit Zones Extended anonymously sends where **your own** tank was hit and what was damaged, to make the zones more accurate. No names, no account ID, nothing about enemies. You can turn it off in Anno Settings → Hit Zones. Apart from that, nothing is sent except the update check on GitHub, the one-time download of the ProTanki pack from hjundaj.com (only if missing) and, for Clan ELO only, the query of Wargaming's public stronghold data.

## Credits

- **Module data:** [WOTInspector / Armor Inspector](https://wotinspector.com). Many thanks to **reven86** for permission to use the heatmap data.
- **Hit zone pack and skinner:** ProTanki ([hjundaj.com](https://hjundaj.com/hit-zones-zoom-effect-protanki/)), not included, downloaded from the original. Our icons are drawn by us.
- **GameFace library:** [OpenWG](https://github.com/OpenWG-Team).
- World of Tanks is a trademark of Wargaming. This project is not affiliated with Wargaming.

## License

© 2026 Anno. All rights reserved, see [`LICENSE.txt`](LICENSE.txt). Anyone may download and use the mods. Redistribution or modification only with permission; inclusion in modpacks (e.g. Aslain) is welcome after a short note. Questions and bugs: [Issues](https://github.com/Anno2003-TM/Mods-WOT-Anno/issues).
