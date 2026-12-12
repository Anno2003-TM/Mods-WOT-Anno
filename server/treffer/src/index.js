// Anno Hitzone: nimmt nach dem Gefecht die Trefferdaten der Mod an (POST /v1/treffer)
// und gibt sie dem GitHub-Bau heraus (GET /v1/export, nur mit Schluessel).
// Gespeichert wird nur, was die Mod schickt, geprueft und gekuerzt. Keine IP-Adressen.

const MAX_BYTES = 48 * 1024;
const MAX_TREFFER = 150;
const MAX_MODULE = 100;
const MAX_PRO_TAG = 60;           // Gefechte pro Installation und Tag
const NAMEN = new Set([
  'ammoBay', 'engine', 'fuelTank', 'radio', 'gun', 'turretRotator', 'surveyingDevice',
  'leftTrack0', 'rightTrack0', 'leftTrack1', 'rightTrack1',
  'wheel0', 'wheel1', 'wheel2', 'wheel3', 'wheel4', 'wheel5', 'wheel6', 'wheel7',
  'commander', 'driver', 'radioman1', 'radioman2', 'gunner1', 'gunner2', 'loader1', 'loader2',
]);
const CODES = new Set(['DEVICE_CRITICAL_AT_SHOT', 'DEVICE_DESTROYED_AT_SHOT', 'TANKMAN_HIT_AT_SHOT']);

const antwort = (status, text) => new Response(text ?? '', { status, headers: { 'content-type': 'text/plain; charset=utf-8' } });

const zahl = (x, lo, hi) => typeof x === 'number' && Number.isFinite(x) && x >= lo && x <= hi;
const ganz = (x, lo, hi) => Number.isInteger(x) && x >= lo && x <= hi;
const modellPfad = (s) => typeof s === 'string' && s.length <= 200 && /^vehicles\/[A-Za-z0-9_\-./]+\.model$/.test(s);

export function pruefen(d) {
  if (!d || typeof d !== 'object' || d.v !== 1) return 'version';
  if (typeof d.id !== 'string' || !/^[0-9a-f]{32}$/.test(d.id)) return 'id';
  if (!ganz(d.veh, 1, 0xffffff)) return 'veh';
  if (typeof d.name !== 'string' || !/^[A-Za-z0-9_\-:]{1,80}$/.test(d.name)) return 'name';
  if (!modellPfad(d.wanne) || !modellPfad(d.turm)) return 'modell';
  if (!ganz(d.bt, 0, 1000)) return 'bt';
  if (typeof d.mod !== 'string' || d.mod.length > 12) return 'mod';
  if (!Array.isArray(d.h) || d.h.length < 1 || d.h.length > MAX_TREFFER) return 'h';
  if (!Array.isArray(d.k) || d.k.length < 1 || d.k.length > MAX_MODULE) return 'k';
  for (const h of d.h) {
    if (!Array.isArray(h) || h.length !== 13) return 'h-form';
    const [t, wer, teil, x, y, z, nx, ny, nz, rx, ry, rz, code] = h;
    if (!zahl(t, 0, 3600) || !ganz(wer, 0, 2 ** 31) || !ganz(teil, 0, 3) || !ganz(code, 0, 15)) return 'h-wert';
    if (![x, y, z].every((v) => zahl(v, -15, 15))) return 'h-ort';
    if (![nx, ny, nz, rx, ry, rz].every((v) => zahl(v, -1.5, 1.5))) return 'h-richtung';
  }
  for (const k of d.k) {
    if (!Array.isArray(k) || k.length !== 4) return 'k-form';
    const [t, wer, name, code] = k;
    if (!zahl(t, 0, 3600) || !ganz(wer, 0, 2 ** 31) || !NAMEN.has(name) || !CODES.has(code)) return 'k-wert';
  }
  if (d.abw != null) {
    if (typeof d.abw !== 'object' || !['hull', 'turret'].every((k) => d.abw[k] == null || zahl(d.abw[k], 0, 1000))) return 'abw';
  }
  return null;
}

async function hash(text) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].slice(0, 12).map((b) => b.toString(16).padStart(2, '0')).join('');
}

async function annehmen(request, env) {
  if (env.PRO_ADRESSE) {
    const ip = request.headers.get('cf-connecting-ip') || 'x';
    const { success } = await env.PRO_ADRESSE.limit({ key: ip });
    if (!success) return antwort(429, 'zu viele Anfragen');
  }
  const len = Number(request.headers.get('content-length') || 0);
  if (len > MAX_BYTES) return antwort(413, 'zu gross');
  const text = await request.text();
  if (text.length > MAX_BYTES) return antwort(413, 'zu gross');
  let d;
  try { d = JSON.parse(text); } catch { return antwort(400, 'kein JSON'); }
  const fehler = pruefen(d);
  if (fehler) return antwort(422, 'ungueltig: ' + fehler);

  const tag = new Date().toISOString().slice(0, 10);
  const wer = await hash((env.TREFFER_SCHLUESSEL || '') + '|' + d.id);
  const z = await env.DB.prepare(
    'INSERT INTO zaehler (schluessel, n) VALUES (?1, 1) ON CONFLICT(schluessel) DO UPDATE SET n = n + 1 RETURNING n'
  ).bind(tag + '|' + wer).first();
  if (z && z.n > MAX_PRO_TAG) return antwort(429, 'Tageslimit');

  const daten = JSON.stringify({ mod: d.mod, name: d.name, wanne: d.wanne, turm: d.turm, bt: d.bt, abw: d.abw ?? null, h: d.h, k: d.k });
  await env.DB.prepare('INSERT INTO gefechte (tag, veh, wer, daten) VALUES (?1, ?2, ?3, ?4)').bind(tag, d.veh, wer, daten).run();
  return antwort(204);
}

function berechtigt(request, env) {
  const a = request.headers.get('authorization') || '';
  return env.TREFFER_SCHLUESSEL && a === 'Bearer ' + env.TREFFER_SCHLUESSEL;
}

async function exportieren(url, env) {
  const nach = Math.max(0, parseInt(url.searchParams.get('nach') || '0', 10) || 0);
  const anzahl = Math.min(5000, Math.max(1, parseInt(url.searchParams.get('anzahl') || '2000', 10) || 2000));
  const { results } = await env.DB.prepare('SELECT id, tag, veh, wer, daten FROM gefechte WHERE id > ?1 ORDER BY id LIMIT ?2')
    .bind(nach, anzahl).all();
  const zeilen = results.map((r) => JSON.stringify({ id: r.id, tag: r.tag, veh: r.veh, wer: r.wer, d: JSON.parse(r.daten) }));
  return new Response(zeilen.join('\n'), { headers: { 'content-type': 'application/x-ndjson' } });
}

async function aufraeumen(env) {
  // alte Tageszaehler weg (heute und gestern bleiben)
  const gestern = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
  const r = await env.DB.prepare('DELETE FROM zaehler WHERE schluessel < ?1').bind(gestern).run();
  return antwort(200, 'zaehler geloescht: ' + (r.meta?.changes ?? 0));
}

async function stand(env) {
  const r = await env.DB.prepare('SELECT COUNT(*) AS n, MAX(id) AS max, COUNT(DISTINCT veh) AS panzer FROM gefechte').first();
  return Response.json(r);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (url.pathname === '/v1/treffer' && request.method === 'POST') return await annehmen(request, env);
      if (url.pathname === '/v1/export' && request.method === 'GET') return berechtigt(request, env) ? await exportieren(url, env) : antwort(401);
      if (url.pathname === '/v1/aufraeumen' && request.method === 'POST') return berechtigt(request, env) ? await aufraeumen(env) : antwort(401);
      if (url.pathname === '/v1/stand' && request.method === 'GET') return berechtigt(request, env) ? await stand(env) : antwort(401);
      if (url.pathname === '/') return antwort(200, 'Anno Hitzone Trefferdaten. Infos: https://github.com/Anno2003-TM/Mods-WOT-Anno');
      return antwort(404);
    } catch (e) {
      // z.B. D1-Tageslimit der Gratis-Stufe: die Mod behaelt die Datei und schickt sie spaeter
      return antwort(503, 'voruebergehend nicht verfuegbar');
    }
  },
};
