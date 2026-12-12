-- Anno Hitzone: geteilte Trefferdaten (Cloudflare D1)
-- Eine Zeile pro Gefecht, in dem am eigenen Panzer etwas beschaedigt wurde.
CREATE TABLE IF NOT EXISTS gefechte (
  id    INTEGER PRIMARY KEY AUTOINCREMENT,
  tag   TEXT    NOT NULL,          -- JJJJ-MM-TT (UTC)
  veh   INTEGER NOT NULL,          -- Panzer (compactDescr, = WOTInspector-Heatmap-Nummer)
  wer   TEXT    NOT NULL,          -- Hash der zufaelligen Installations-Nummer (nicht umkehrbar)
  daten TEXT    NOT NULL           -- Treffer und Module als JSON
);
-- Uploads pro Installation und Tag (gegen Ueberflutung), alte Tage loescht die Aufraeum-Anfrage
CREATE TABLE IF NOT EXISTS zaehler (
  schluessel TEXT PRIMARY KEY,     -- <tag>|<wer>
  n          INTEGER NOT NULL
);
