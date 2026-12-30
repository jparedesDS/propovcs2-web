// ladder.propovcs2.com: the scores of LADDER MODE (the map PROPOVCS2 LAB), for propovcs2.com/ladder/.
//   GET  /top     { rules, rows: [{ place, name, level, points, date, verified }] }, the first 100
//   POST /submit  { code, name } -> { place, level, points, best, rows }, { review: true, level, points } or { error }
//   GET  /admin   the owner's page to approve, hide and verify rows (it asks for the key)
import { RULES, judge, normalise, readCode, wellFormed } from './code.js';
import { cleanName, nameKey, reserved } from './names.js';
import ADMIN from './admin.html';

const SHOWN = 100, PER_MINUTE = 5, PER_DAY = 30, MINUTE = 60_000, DAY = 86_400_000;
const STATUS = { bad_code: 400, bad_name: 400, impossible: 422, used: 409, slow: 429, down: 503, denied: 401, not_found: 404 };
const ORDER = 'level DESC, points DESC, id'; // the same score: who sent it first

const json = (body, status = 200, headers = {}) =>
  new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'x-content-type-options': 'nosniff', ...headers } });
const cors = env => ({ 'access-control-allow-origin': env.ORIGIN, vary: 'Origin' });
const fail = (id, headers) => json({ error: id }, STATUS[id], { 'cache-control': 'no-store', ...headers });

async function digest(text) {
  const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)));
  return [...bytes].map(b => b.toString(16).padStart(2, '0')).join('');
}

/** 203.0.113.0 or 2001:db8:1::, enough against abuse and not to know who it is. */
export function shortIp(ip) {
  if (ip.includes('.') && !ip.includes(':')) return ip.split('.').slice(0, 3).join('.') + '.0';
  return ip.includes(':') ? ip.split('::')[0].split(':').slice(0, 3).join(':') + '::' : '';
}

async function table(db) {
  const { results } = await db.prepare(`SELECT name, level, points, created_at, verified FROM scores
    WHERE rules = ? AND status = 'public' AND best = 1 ORDER BY ${ORDER} LIMIT ${SHOWN}`).bind(RULES).all();
  return results.map((r, i) => ({ place: i + 1, name: r.name, level: r.level, points: r.points, date: new Date(r.created_at).toISOString(), verified: !!r.verified }));
}

/** Of each name, only its best public run is in the table. A verified name is not the same as its namesakes. */
const markBest = (db, key) => db.prepare(`UPDATE scores SET best = (id IN (SELECT id FROM (
    SELECT id, ROW_NUMBER() OVER (PARTITION BY verified ORDER BY ${ORDER}) AS n FROM scores WHERE rules = ?1 AND name_key = ?2 AND status = 'public') WHERE n = 1))
  WHERE rules = ?1 AND name_key = ?2`).bind(RULES, key);

let known = { at: 0, names: [] };
/** The pros on the website, or null if they cannot be read now. */
async function pros(env) {
  if (Date.now() - known.at > 60 * MINUTE) {
    try {
      const answer = await fetch(env.PLAYERS_URL, { signal: AbortSignal.timeout(4000) });
      known = { at: Date.now(), names: Object.keys((await answer.json()).players) };
    } catch { return known.names.length ? known.names : null; }
  }
  return known.names;
}

/** One more try from this address, unless it has had too many. In a single statement: two at once cannot both be the last one. */
async function allowed(db, who, now) {
  const { meta } = await db.prepare(`INSERT INTO tries (who, at) SELECT ?1, ?2
    WHERE (SELECT COUNT(*) FROM tries WHERE who = ?1 AND at > ?2 - ${DAY}) < ${PER_DAY}
      AND (SELECT COUNT(*) FROM tries WHERE who = ?1 AND at > ?2 - ${MINUTE}) < ${PER_MINUTE}`).bind(who, now).run();
  return meta.changes > 0;
}

async function submit(request, env) {
  const db = env.DB, headers = { ...cors(env), 'cache-control': 'no-store' };
  if (request.headers.get('origin') && request.headers.get('origin') !== env.ORIGIN) return fail('denied', headers);
  let sent;
  try {
    const text = await request.text();
    sent = text.length < 2000 ? JSON.parse(text) : null;
  } catch { sent = null; }
  const code = normalise(typeof sent?.code === 'string' ? sent.code.slice(0, 100) : ''), name = cleanName(sent?.name);
  if (!wellFormed(code)) return fail('bad_code', headers);
  if (!name) return fail('bad_name', headers);

  const now = Date.now(), ip = request.headers.get('cf-connecting-ip') ?? '';
  if (!await allowed(db, (await digest(`${env.IP_SALT}|${ip}`)).slice(0, 32), now)) return fail('slow', headers);
  const run = readCode(code);
  if (!run) return fail('bad_code', headers);
  let status = judge(run);
  if (status === 'impossible') return fail('impossible', headers);
  const names = await pros(env);
  if (!names || reserved(name, names)) status = 'review';

  const key = nameKey(name);
  const [added] = await db.batch([
    db.prepare(`INSERT INTO scores (code, rules, level, points, name, name_key, created_at, ip_short, status)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (code) DO NOTHING`).bind(code, RULES, run.level, run.points, name, key, now, shortIp(ip), status),
    markBest(db, key),
  ]);
  if (!added.meta.changes) return fail('used', headers);
  if (status === 'review') return json({ review: true, ...run }, 200, headers);

  const top = await db.prepare(`SELECT id, code, level, points FROM scores WHERE rules = ? AND name_key = ? AND verified = 0 AND best = 1`).bind(RULES, key).first();
  const { ahead } = await db.prepare(`SELECT COUNT(*) AS ahead FROM scores WHERE rules = ?1 AND status = 'public' AND best = 1
    AND (level > ?2 OR (level = ?2 AND (points > ?3 OR (points = ?3 AND id < ?4))))`).bind(RULES, top.level, top.points, top.id).first();
  return json({ place: ahead + 1, ...run, name, best: { level: top.level, points: top.points, now: top.code === code }, rows: await table(db) }, 200, headers);
}

async function admin(request, env, path) {
  if (path === '/admin' && request.method === 'GET')
    return new Response(ADMIN, { headers: { 'content-type': 'text/html; charset=utf-8', 'x-robots-tag': 'noindex', 'x-frame-options': 'DENY', 'referrer-policy': 'no-referrer', 'cache-control': 'no-store' } });
  if (request.method !== 'POST') return fail('not_found');
  const key = (request.headers.get('authorization') ?? '').replace(/^Bearer /, '');
  if (!env.ADMIN_KEY || await digest(key) !== await digest(env.ADMIN_KEY)) return fail('denied');
  const db = env.DB;
  if (path === '/admin/list') {
    const { results } = await db.prepare(`SELECT id, code, level, points, name, created_at, ip_short, status, verified, best FROM scores
      WHERE rules = ? ORDER BY status = 'review' DESC, id DESC LIMIT 300`).bind(RULES).all();
    return json({ rows: results }, 200, { 'cache-control': 'no-store' });
  }
  const sent = await request.json().catch(() => null);
  const change = { approve: "status = 'public', verified = 0", verify: "status = 'public', verified = 1", hide: "status = 'hidden'" }[sent?.action];
  const row = change && await db.prepare('SELECT name_key FROM scores WHERE id = ?').bind(Number(sent.id)).first();
  if (path !== '/admin/change' || !row) return fail('not_found');
  await db.batch([db.prepare(`UPDATE scores SET ${change} WHERE id = ?`).bind(Number(sent.id)), markBest(db, row.name_key)]);
  return json({ ok: true }, 200, { 'cache-control': 'no-store' });
}

export default {
  async fetch(request, env, context) {
    const path = new URL(request.url).pathname;
    try {
      if (path.startsWith('/admin')) return await admin(request, env, path);
      if (request.method === 'OPTIONS')
        return new Response(null, { status: 204, headers: { ...cors(env), 'access-control-allow-methods': 'GET, POST', 'access-control-allow-headers': 'content-type', 'access-control-max-age': '86400' } });
      if (path === '/submit' && request.method === 'POST') return await submit(request, env);
      if (path === '/top' && request.method === 'GET') {
        const kept = globalThis.caches?.default, url = new URL('/top', request.url).href;
        const found = await kept?.match(url);
        if (found) return found;
        const answer = json({ rules: RULES, rows: await table(env.DB) }, 200, { ...cors(env), 'cache-control': 'public, max-age=30' });
        if (kept) context.waitUntil(kept.put(url, answer.clone()));
        return answer;
      }
      return fail('not_found', cors(env));
    } catch (error) {
      console.error(error); // e.g. the free plan's daily limit
      return fail('down', cors(env));
    }
  },
  /** Every night: the short addresses of over 30 days ago, and the counted tries of over a day ago. */
  async scheduled(event, env) {
    const now = Date.now();
    await env.DB.batch([
      env.DB.prepare('UPDATE scores SET ip_short = NULL WHERE ip_short IS NOT NULL AND created_at < ?').bind(now - 29 * DAY),
      env.DB.prepare('DELETE FROM tries WHERE at < ?').bind(now - DAY),
    ]);
  },
};
