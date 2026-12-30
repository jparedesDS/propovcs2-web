// The names people sign with.
const ALLOWED = /^[\p{L}\p{M}\p{N} _.-]+$/u; // no control nor direction characters: they are in none of these
const BLANK = /[\u115F\u1160\u3164\uFFA0\u2800\u034F\u17B4\u17B5\u180B-\u180F\uFE00-\uFE0F\u{E0100}-\u{E01EF}]/u; // letters and marks that are not seen
const LINK = /www\.|\.\s*(?:com|net|org|info|biz|gg|io|co|me|tv|ru|su|xyz|link|shop|store|site|online|live|club|app|dev|bet|casino|win|top|vip|pro|fun|space|website|page|cc|to|ly|eu|es|br|pt|cn|tw|hk|ua|by|kz|pl|de|fr|it|uk|us|ai|gl|be|in|рф)(?![\p{L}\p{N}])/iu;

/** The name as it will be shown, or '' if it is not valid. */
export function cleanName(text) {
  if (typeof text !== 'string' || text.length > 200) return '';
  const name = text.normalize('NFC').replace(/ +/g, ' ').trim(), size = [...name].length;
  return size >= 2 && size <= 20 && ALLOWED.test(name) && /[\p{L}\p{N}]/u.test(name) && !/\p{M}{3}/u.test(name)
    && !BLANK.test(name) && !LINK.test(name) ? name : '';
}

/** The same name in capitals or not is the same person: one row in the table. */
export const nameKey = name => name.normalize('NFKC').toLowerCase();

const ALIKE = { а: 'a', в: 'b', е: 'e', к: 'k', м: 'm', н: 'h', о: 'o', р: 'p', с: 'c', т: 't', у: 'y', х: 'x', і: 'i', ј: 'j', ѕ: 's', п: 'n',
  α: 'a', β: 'b', ε: 'e', ι: 'i', κ: 'k', ν: 'v', ο: 'o', ρ: 'p', τ: 't', υ: 'u', χ: 'x', ø: 'o', ł: 'i', ı: 'i',
  0: 'o', 1: 'i', l: 'i', 3: 'e', 4: 'a', 5: 's', 7: 't', 8: 'b' };
/** What a name looks like: d0nk, D.O.N.K and dоnk (in Cyrillic) are all donk. */
export const looks = name => [...name.normalize('NFKD').toLowerCase()].map(c => ALIKE[c] ?? c).join('').replace(/[^\p{L}\p{N}]/gu, '');

/** Names anyone could borrow: ours, and the pros' on the website. They wait for the owner. */
export function reserved(name, pros) {
  const seen = looks(name);
  return seen.includes('propov') || pros.some(pro => looks(pro) === seen);
}
