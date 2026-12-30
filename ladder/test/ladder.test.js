// node --test ladder/test/*.test.js   (Node 24: the Worker on its own SQLite, with D1's interface)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { registerHooks } from 'node:module';

registerHooks({ load: (url, context, next) => url.endsWith('.html') // as wrangler does
  ? { format: 'module', shortCircuit: true, source: `export default ${JSON.stringify(readFileSync(new URL(url), 'utf8'))}` } : next(url, context) });
const { default: worker, shortIp } = await import('../src/index.js');
const { readCode, judge } = await import('../src/code.js');
const { cleanName, looks, reserved } = await import('../src/names.js');

const sql = file => readFileSync(new URL(`../migrations/${file}`, import.meta.url), 'utf8');
const ORIGIN = 'https://propovcs2.com', KEY = 'the-owner-key';
let web = { players: { donk: '/players/donk/', m0NESY: '/x/', 's1mple': '/x/' } };
globalThis.fetch = async () => { if (!web) throw Error('down'); return new Response(JSON.stringify(web)); };

function open(samples = false) {
  const db = new DatabaseSync(':memory:'); db.exec(sql('0001_scores.sql')); if (samples) db.exec(sql('0002_samples.sql'));
  const prepare = (text, values = []) => ({
    bind: (...v) => prepare(text, v), all: async () => ({ results: db.prepare(text).all(...values) }), first: async () => db.prepare(text).get(...values) ?? null,
    run: async () => ({ meta: { changes: Number(db.prepare(text).run(...values).changes) } }),
  });
  const env = { ORIGIN, ADMIN_KEY: KEY, IP_SALT: 'salt', PLAYERS_URL: 'https://propovcs2.com/players.json', DB: { prepare, batch: async list => { const out = []; for (const s of list) out.push(await s.run()); return out; } } };
  let next = 0;
  const call = async (path, method, body, headers = {}) => { const r = await worker.fetch(new Request(`https://ladder.propovcs2.com${path}`, { method, headers, body: body && (typeof body === 'string' ? body : JSON.stringify(body)) }), env, { waitUntil() {} });
    return { status: r.status, headers: r.headers, ...(r.headers.get('content-type')?.includes('json') ? await r.json() : { text: await r.text() }) }; };
  return { db, env, call,
    send: (code, name, ip = `10.0.${next >> 8}.${next++ & 255}`) => call('/submit', 'POST', { code, name }, { 'cf-connecting-ip': ip, origin: ORIGIN }),
    top: async () => (await call('/top', 'GET')).rows, owner: (path, body, key = KEY) => call(path, 'POST', body, { authorization: `Bearer ${key}` }) };
}

test("the document's table of codes", async () => {
  const { send, top } = open();
  for (const [code, level, points] of [['1003-R0A2-98', 1, 120], ['10D7-EKV3-CA', 1, 13550], ['20W7-46D6-KS', 2, 28900], ['71F2-JBTN-VK', 7, 48210]]) {
    const r = await send(code, `player ${level} ${points}`); assert.equal(r.status, 200); assert.deepEqual([r.level, r.points, r.place], [level, points, 1]);
  }
  assert.deepEqual((await top()).map(r => [r.place, r.level, r.points]), [[1, 7, 48210], [2, 2, 28900], [3, 1, 13550], [4, 1, 120]]);
  const high = await send('84MR-M3H4-H1', 'high'); assert.equal(high.review, true); assert.equal(high.level, 8); assert.equal((await top()).length, 4);
  assert.deepEqual(readCode('ECR6-GPD6-JZ'), { level: 14, points: 418000 }); assert.equal((await send('ECR6-GPD6-JZ', 'nobody')).error, 'impossible');
  assert.deepEqual(readCode('ZZZZ-ZZYW-SY'), { level: 31, points: 1048575 }); assert.equal((await send('ZZZZ-ZZYW-SY', 'nobody')).error, 'impossible');
  assert.equal((await send(' 71f2 jbtn vk ', 'other')).error, 'used');
  assert.deepEqual(readCode('IOO3-ROA2-98'), { level: 1, points: 120 }); assert.equal((await send('IOO3-ROA2-98', 'other')).error, 'used');
  assert.equal((await send('71F2-JBTN-VM', 'other')).error, 'bad_code'); assert.equal((await send('ABC', 'other')).error, 'bad_code');
});
test('in production the known codes are already used, and the ones in the video and pictures are not ours', async () => {
  const { send, top } = open(true);
  for (const code of ['1003-R0A2-98', '10D7-EKV3-CA', '20W7-46D6-KS', '71F2-JBTN-VK', '84MR-M3H4-H1', '1000-1006-RQ', 'B5PY-HG0M-04']) assert.equal((await send(code, 'sneaky')).error, 'used');
  for (const code of ['810D-SMD3-ZC', '816V-29C8-4Y']) assert.equal((await send(code, 'sneaky')).error, 'bad_code');
  assert.deepEqual(await top(), []);
});
test('a code enters once, also with ten at the same time', async () => {
  const { send, db } = open();
  const all = await Promise.all(Array.from({ length: 10 }, (_, i) => send('71F2-JBTN-VK', `racer ${i}`)));
  assert.equal(all.filter(r => r.status === 200).length, 1); assert.equal(all.filter(r => r.error === 'used').length, 9);
  assert.equal(db.prepare('SELECT COUNT(*) n FROM scores').get().n, 1);
});
test('of each name only its best run, and a worse one says so', async () => {
  const { send, top } = open();
  await send('20W7-46D6-KS', 'Ana'); const worse = await send('10D7-EKV3-CA', 'ANA');
  assert.deepEqual([worse.place, worse.level, worse.best], [1, 1, { level: 2, points: 28900, now: false }]);
  assert.equal((await top()).length, 1); await send('71F2-JBTN-VK', 'ana'); assert.deepEqual((await top()).map(r => [r.name, r.level]), [['ana', 7]]);
});
test('the same score: who sent it first is ahead', async () => {
  const { db, top } = open();
  const add = db.prepare("INSERT INTO scores (code, rules, level, points, name, name_key, created_at, status, best) VALUES (?, 'propovcs2-ladder-1', 3, 900, ?, ?, ?, 'public', 1)");
  add.run('A', 'first', 'first', 1); add.run('B', 'second', 'second', 2); db.exec("INSERT INTO scores (code, rules, level, points, name, name_key, created_at, status, best) VALUES ('C', 'other-rules', 9, 9, 'x', 'x', 3, 'public', 1)");
  assert.deepEqual((await top()).map(r => r.name), ['first', 'second']);
});
test('what is judged by hand', () => {
  for (const [level, points, what] of [[1, 16000, 'public'], [1, 16001, 'review'], [1, 20000, 'review'], [1, 20001, 'impossible'], [15, 1, 'public'], [16, 1, 'review'], [0, 0, 'impossible']]) assert.equal(judge({ level, points }), what);
});
test('names: any alphabet, no links, nothing hidden', () => {
  for (const good of ['donk', 'Ник', '小明', 'a.b-c_d 1', 'José', 'mr.robot', '  two  words ', 'हिन्दी', 'محمد']) assert.ok(cleanName(good), good);
  assert.equal(cleanName('  two  words '), 'two words');
  for (const bad of ['a', 'x'.repeat(21), '<script>', 'www.x', 'site.com', 'my.site.ru', 'x . gg', 'a\u202Eb', 'a\u200Bb', 'a\nb', '\u3164\u3164', '...', '--', 'a@b', 'https://x', 'Z\u0351\u0352\u0353\u0354algo', null, 7, {}]) assert.equal(cleanName(bad), '', String(bad));
});
test("the pros' names and ours wait for the owner", async () => {
  const pros = ['donk', 'm0NESY', 's1mple'];
  for (const name of ['donk', 'D0NK', 'd.o.n.k', 'dоnk', 'monesy', 'simple', 'ProPOVCS2', 'pr0p0v_cs2', 'the propov']) assert.ok(reserved(name, pros), `${name} ${looks(name)}`);
  for (const name of ['donkey', 'Ana', 'monster']) assert.ok(!reserved(name, pros), name);
  const { send, top, owner, db } = open(); assert.equal((await send('71F2-JBTN-VK', 'dоnk')).review, true); assert.deepEqual(await top(), []);
  const id = db.prepare('SELECT id FROM scores').get().id;
  assert.equal((await owner('/admin/change', { id, action: 'verify' }, 'wrong')).status, 401); assert.equal((await owner('/admin/list', {}, '')).status, 401);
  assert.equal((await owner('/admin/list')).rows[0].status, 'review'); assert.equal((await owner('/admin/change', { id, action: 'verify' })).ok, true); assert.equal((await top())[0].verified, true);
  await owner('/admin/change', { id, action: 'hide' }); assert.deepEqual(await top(), []); await owner('/admin/change', { id, action: 'approve' }); assert.equal((await top())[0].verified, false);
  assert.equal((await owner('/admin/change', { id, action: 'drop' })).status, 404);
});
test('hiding the best run of a name brings back the one before', async () => {
  const { send, top, owner, db } = open(); await send('10D7-EKV3-CA', 'Ana'); await send('71F2-JBTN-VK', 'Ana');
  await owner('/admin/change', { id: db.prepare('SELECT id FROM scores WHERE level = 7').get().id, action: 'hide' }); assert.deepEqual((await top()).map(r => r.level), [1]);
});
test('five tries a minute and thirty a day from one address, and guesses count', async () => {
  const { send, db } = open();
  for (let i = 0; i < 5; i++) assert.equal((await send('71F2-JBTN-VM', 'guess', '1.2.3.4')).error, 'bad_code');
  assert.equal((await send('71F2-JBTN-VK', 'guess', '1.2.3.4')).error, 'slow'); assert.equal((await send('71F2-JBTN-VK', 'neighbour', '1.2.3.5')).status, 200);
  for (let i = 0; i < 6; i++) { db.exec('UPDATE tries SET at = at - 61000'); for (let j = 0; j < 5; j++) await send('71F2-JBTN-VM', 'guess', '1.2.3.4'); }
  assert.equal(db.prepare('SELECT COUNT(*) n FROM tries GROUP BY who ORDER BY n DESC').get().n, 30);
});
test('addresses are kept short and erased', async () => {
  assert.equal(shortIp('203.0.113.77'), '203.0.113.0'); assert.equal(shortIp('2001:db8:1:2:3:4:5:6'), '2001:db8:1::'); assert.equal(shortIp('2001:db8::7'), '2001:db8::'); assert.equal(shortIp(''), '');
  const { send, db, env } = open(); await send('71F2-JBTN-VK', 'Ana', '203.0.113.77'); await send('10D7-EKV3-CA', 'Bea', '203.0.113.78');
  assert.equal(db.prepare('SELECT ip_short i FROM scores').get().i, '203.0.113.0'); assert.ok(!JSON.stringify(db.prepare('SELECT * FROM tries').all()).includes('203.0'));
  db.exec(`UPDATE scores SET created_at = created_at - ${30 * 864e5} WHERE level = 7; UPDATE tries SET at = at - 864e5 * 2`); await worker.scheduled({}, env);
  assert.deepEqual(db.prepare('SELECT ip_short i FROM scores ORDER BY level').all().map(r => r.i), ['203.0.113.0', null]); assert.equal(db.prepare('SELECT COUNT(*) n FROM tries').get().n, 0);
});
test('only our website, and nothing private in the answers', async () => {
  const { call, env, send } = open(); await send('71F2-JBTN-VK', 'Ana', '203.0.113.77');
  const top = await call('/top', 'GET'); assert.equal(top.headers.get('access-control-allow-origin'), ORIGIN); assert.match(top.headers.get('cache-control'), /max-age=30/);
  assert.deepEqual(Object.keys(top.rows[0]), ['place', 'name', 'level', 'points', 'date', 'verified']);
  assert.equal((await call('/submit', 'POST', {}, { origin: 'https://evil.example' })).error, 'denied'); assert.equal((await call('/submit', 'POST', 'not json')).error, 'bad_code'); assert.equal((await call('/submit', 'POST', 'null')).error, 'bad_code');
  assert.equal((await call('/submit', 'OPTIONS')).status, 204); assert.equal((await call('/nothing', 'GET')).status, 404);
  env.DB.prepare = () => { throw Error('daily limit'); }; const down = await call('/top', 'GET'); assert.equal(down.status, 503); assert.equal(down.error, 'down'); assert.equal(down.headers.get('access-control-allow-origin'), ORIGIN);
});
