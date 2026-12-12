# Treffer-Server (Cloudflare Worker + D1)

Nimmt nach dem Gefecht die anonymen Trefferdaten der Hitzone-Mod an (`POST /v1/treffer`) und gibt sie dem
nächtlichen Bau heraus (`GET /v1/export`, nur mit Schlüssel). Läuft in der **Gratis-Stufe** von Cloudflare:
100.000 Anfragen und 100.000 geschriebene Datenbank-Zeilen pro Tag, 5 GB Speicher. Pro Gefecht: 1 Anfrage,
2 Zeilen. Wird das Tageslimit erreicht, antwortet der Server bis 01:00 Uhr mit einem Fehler, und die Mod
schickt die Datei später nochmal.

## Einrichten (einmalig, ca. 10 Minuten)

1. **Konto:** <https://dash.cloudflare.com/sign-up> – mit E-Mail registrieren und bestätigen. Kein Bezahl-Tarif nötig.
2. **workers.dev-Adresse:** links **Workers & Pages** (bzw. **Compute (Workers)**) öffnen. Beim ersten Mal fragt
   Cloudflare nach einer Subdomain (z. B. `meinname`). Daraus wird die Adresse
   `https://anno-hitzone-treffer.<subdomain>.workers.dev`. Die Subdomain ist nicht geheim.
3. **Account-ID:** auf derselben Seite rechts unter **Account Details** → **Account ID** kopieren.
4. **API-Token:** oben rechts Profil → **My Profile** → **API Tokens** → **Create Token** →
   Vorlage **Edit Cloudflare Workers** → **Use template**. Unter **Permissions** mit **+ Add more** noch
   `Account` · `D1` · `Edit` dazunehmen. Bei **Account Resources** dein Konto wählen →
   **Continue to summary** → **Create Token** → Token kopieren (wird nur einmal angezeigt).
5. **Schlüssel für den Bau:** ein langer Zufallstext. In PowerShell:
   `[guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')`
6. **GitHub-Secrets:** Repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**,
   drei Stück anlegen:
   - `CLOUDFLARE_API_TOKEN` = Token aus Schritt 4
   - `CLOUDFLARE_ACCOUNT_ID` = Account-ID aus Schritt 3
   - `TREFFER_SCHLUESSEL` = Text aus Schritt 5
7. **Ausrollen:** Repo → **Actions** → **Treffer-Server ausrollen** → **Run workflow**. Der Lauf legt die
   Datenbank an, bringt den Worker online und zeigt in der Zusammenfassung die Adresse und einen Selbsttest.

Token und Schlüssel nie in Chats, Issues oder Dateien im Repo schreiben, nur in die GitHub-Secrets.

## Was gespeichert wird

Siehe README → „Trefferdaten teilen und Datenschutz“. Kurz: pro Gefecht Panzertyp, Modellnamen,
Treffer auf den eigenen Panzer (Punkt am Modell, Richtung, Ergebnis, Gefechts-Nummer des Schützen) und
beschädigte Module, dazu ein Hash der zufälligen Installations-Nummer. Keine Namen, keine Account-IDs,
keine IP-Adressen.

## Schutz gegen Missbrauch

- strenge Prüfung jedes Uploads (Aufbau, Wertebereiche, höchstens 150 Treffer / 100 Module, höchstens 48 KB)
- höchstens 60 Gefechte pro Installation und Tag, höchstens 20 Anfragen pro Minute und Adresse
- im Bau zählen pro Installation höchstens 40 Gefechte je Panzer (eine Person kann die Zonen nicht allein bestimmen)
- Gefechte, bei denen Kollisions- und Sichtmodell nicht übereinanderliegen, werden nicht verwendet

## Dateien

- `src/index.js` – der Worker
- `schema.sql` – Tabellen (`gefechte`, `zaehler`)
- `wrangler.toml` – Einstellungen (die Datenbank-ID setzt der Workflow selbst)
- Auswertung im Bau: `bau/ci/treffer_holen.py`, Einbau in die Zonen: `bau/lib/hz_core.py` (`treffer_mischen`)
- Prüfbild: `bau/werkzeuge/treffer_zeigen.py`

## Später: Bezahl-Tarif

Reicht die Gratis-Stufe nicht mehr, im Cloudflare-Dashboard **Workers Paid** (5 $/Monat) buchen. Am Code
ändert sich nichts.
