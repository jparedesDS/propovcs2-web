// The code a player types: the map's own function (propovcs2-lab, src/codigo.js), number by number.
const LETRAS = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'; // No I, L, O or U.
const LARGO = 10, PUNTOS = 2 ** 20 - 1, AZAR = 2 ** 9, FIRMA = 2 ** 16;
/** The rules a run was played with. If they change, the map signs with others and there is another table. */
export const RULES = 'propovcs2-ladder-1';

function firmar(datos) {
  let h = 0x811c9dc5;
  for (const c of `${RULES}|${datos}`) h = Math.imul(h ^ c.charCodeAt(0), 0x01000193);
  h = Math.imul(h ^ (h >>> 16), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return ((h ^ (h >>> 16)) >>> 0) % FIRMA;
}

/** The 10 clean characters: what is kept as the unique key. */
export const normalise = text => String(text ?? '').toUpperCase().replace(/[\s-]/g, '').replace(/O/g, '0').replace(/[IL]/g, '1');

/** Whether the clean code has the right shape (its signature is another matter). */
export const wellFormed = clean => clean.length === LARGO && [...clean].every(c => LETRAS.includes(c));

/** { level, points }, or null if it is badly typed or not ours. */
export function readCode(text) {
  const clean = normalise(text);
  if (!wellFormed(clean)) return null;
  const n = [...clean].reduce((a, c) => a * 32 + LETRAS.indexOf(c), 0);
  const datos = Math.floor(n / FIRMA), nota = Math.floor(datos / AZAR);
  return n % FIRMA === firmar(datos) ? { level: Math.floor(nota / (PUNTOS + 1)), points: nota % (PUNTOS + 1) } : null;
}

/** 'public', 'review' (looked at by hand first) or 'impossible'. */
export function judge({ level, points }) {
  if (level < 1 || points > level * 20000) return 'impossible';
  return level > 15 || points > level * 16000 ? 'review' : 'public';
}
