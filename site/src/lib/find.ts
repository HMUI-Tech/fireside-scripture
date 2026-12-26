// Finds text. No page code here, so it can be tested on its own.
export type Row = [url: string, reference: string, kind: string, text: string];
export type Entry = { row: Row; words: string };
export type Found = { row: Row; marks: RegExp; score: number };

/** Lower case, no accents or punctuation; God's, God’s and God"s all become "gods". */
export const simplify = (text: string) => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
  .replace(/(\p{L})['’‘"“”`´](?=\p{L})/gu, '$1').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();

export const prepare = (rows: Row[]): Entry[] => rows.map((row) => ({ row, words: ` ${simplify(row[3])} ` }));

const small = new Set('a an and are as at be but by for from had has have he her him his i in is it its me my not of on or our she so that the their them then there they this to us was we were who will with you your what when where which why how do does did can could should would'.split(' '));
/** A pattern for a word with its usual endings: love finds loves, loved and loving, but go does not find God. */
export function family(word: string) {
  if (word.length <= 3) return `${word}(?:s|es)?`;
  const root = word.replace(/(?:ies|y)$/, '').replace(/(?:ings?|ed|es|s|e)$/, '');
  return root.length >= 3 ? `${root}(?:e|es|ed|s|d|ing|ings|er|ers|y|ies|ied|ly)?` : word;
}
const JOIN = String.raw`(?:(?<=\p{L})['’‘"“”](?=\p{L})|[^\p{L}\p{N}]+)`;
const letters = (word: string) => [...word].map((c) => c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join(String.raw`['’‘]?`);

/** The exact words in the exact order. The last word may still be unfinished while you type. */
export function findPhrase(entries: Entry[], query: string): Found[] {
  const phrase = simplify(query);
  if (!phrase) return [];
  const marks = new RegExp(String.raw`(?<![\p{L}\p{N}])` + phrase.split(' ').map(letters).join(JOIN) + String.raw`[\p{L}\p{N}]*`, 'giu');
  const out: Found[] = [], needle = ` ${phrase}`;
  for (const { row, words } of entries) {
    const at = words.indexOf(needle);
    if (at >= 0) out.push({ row, marks, score: words.startsWith(`${phrase} `, at + 1) ? 0 : 1 });
  }
  return out.sort((a, b) => a.score - b.score);
}

/** All the main words in one passage, in any order. Words that stand close together come first.
 *  With `missing` set to 1, one of the words may be absent. */
export function findWords(entries: Entry[], query: string, missing = 0): Found[] {
  const all = simplify(query).split(' ').filter(Boolean), main = all.filter((w) => !small.has(w));
  const wanted = [...new Set((main.length ? main : all).map((w) => family(w === 'gods' ? 'god' : w)))];
  const need = wanted.length - missing;
  if (need < 2) return missing ? [] : wanted.length === 1 && all.length > 1 ? findPhrase(entries, main[0] ?? all[0]) : [];
  const tests = wanted.map((w) => new RegExp(`^(?:${w})$`, 'u'));
  // "gods" in the simplified text is usually "God's", so an ending "s" never matters.
  const marks = new RegExp(String.raw`(?<![\p{L}\p{N}])(?:${wanted.join('|')})(?:['’]s)?(?![\p{L}\p{N}])`, 'giu');
  const first = wanted.map((w) => ` ${w.replace(/\(.*$/, '')}`);     // a quick test before the exact one
  const out: Found[] = [];
  for (const { row, words } of entries) {
    if (first.filter((s) => words.includes(s)).length < need) continue;
    const seen = new Map<number, number>();
    let best = Infinity;                          // the shortest stretch that holds enough of the words
    words.trim().split(' ').forEach((w, i) => tests.forEach((t, k) => {
      if (!t.test(w)) return;
      seen.set(k, i);
      if (seen.size >= need) best = Math.min(best, i - Math.min(...seen.values()));
    }));
    if (best < Infinity) out.push({ row, marks, score: best });
  }
  return out.sort((a, b) => a.score - b.score);
}

/** "John 3:16" or "psalm 118" -> the place in the Bible. */
export function findReference(entries: Entry[], query: string): Row | undefined {
  const m = query.trim().toLowerCase().replace(/^psalms\b/, 'psalm').match(/^((?:[123] )?\p{L}[\p{L} ]*?) (\d+)(?:[:., ]+(\d+))?$/u);
  if (!m) return undefined;
  const wanted = `${m[1]} ${m[2]}:${m[3] ?? ''}`;
  return entries.find(({ row }) => (m[3] ? row[1].toLowerCase() === wanted : row[1].toLowerCase().startsWith(wanted)))?.row;
}
