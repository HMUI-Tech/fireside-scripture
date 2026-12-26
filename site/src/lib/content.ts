// Loads the structured content at build time. Pages never read files themselves.
import fs from 'node:fs';
import path from 'node:path';
import config from '../../site.config.json';

export type Run = { t: string; b?: boolean; i?: boolean; d?: boolean; ccc?: number[]; ref?: string };
export type Block = { id: string; kind: string; part?: string; runs?: Run[]; text?: string; speaker?: string;
  continued?: boolean; item?: boolean; source?: string; quote?: string; renumbered?: string[] };
export type Section = { id: string; kind: string; heading: string; verses: string[]; blocks: Block[] };
export type Novel = { id: string; book: number; number: number; title: string; sections: Section[] };
export type Companion = { id: string; book: number; number: number; title: string; ccc: number[]; blocks: Block[] };
export type Verse = { id: string; n: number; t: string };
export type BibleChapter = { chapter: number; verses: Verse[]; modern?: number[] };
export type BibleBook = { book: string; name: string; order: number; chapters: BibleChapter[] };
export type Link = { from: string; to: string; kind: string; evidence: string; review?: string };
export type Front = { kind: string; runs?: Run[]; rows?: string[][]; source?: string };
export type Issue = { where: string; url: string; issue: string };

const isPublic = process.env.PUBLIC_SITE === '1';
const showQuotes = process.env.SHOW_CATECHISM_QUOTES === '1';
if (isPublic && showQuotes && process.env.CATECHISM_PERMISSION !== 'granted')
  throw new Error('A public build cannot show Catechism quotations without written permission.');
if (isPublic && Object.values(config.operator).some((v) => !v))
  throw new Error('Fill in the operator in site.config.json: the Impressum needs a name, an address and an email.');

const root = path.resolve(process.env.CONTENT_ROOT ?? path.join(process.cwd(), '..'));
const read = <T>(folder: string, file: string): T => JSON.parse(fs.readFileSync(path.join(root, folder, file), 'utf8'));
const files = fs.readdirSync(path.join(root, 'content')).sort();
const all = <T>(pattern: RegExp) => files.filter((f) => pattern.test(f)).map((f) => read<T>('content', f));
const count = (text: string) => text.split(' ').length;

export const site = config;
export const novels = all<Novel>(/^n\d+\.c\d+\.json$/);
export const companions = all<Companion>(/^c\d+\.ch\d+\.json$/);
export const bible = all<BibleBook>(/^bible\./);
export const links = read<Link[]>('content', 'links.json');
export const novelFronts = read<Record<string, Front[]>>('content', 'novel_fronts.json');
export const companionOpenings = read<Record<string, Front[]>>('content', 'companion_openings.json');
export const issues = read<Issue[]>('data', 'known_issues.json');
const hasQuotes = fs.existsSync(path.join(root, 'content-private', 'catechism_quotes.json'));
const quotes = showQuotes && hasQuotes ? read<Record<string, { runs: Run[] }>>('content-private', 'catechism_quotes.json') : {};
if (isPublic && process.env.CATECHISM_PERMISSION !== 'granted' && read<unknown[]>('content', 'repeated_quotations.json').length)
  throw new Error('Some explanations repeat Catechism sentences word for word. See content/repeated_quotations.json.');
export const quoteRuns = (id: string) => quotes[id]?.runs;

export const anchor = (id: string) => id.replaceAll('.', '-');
export const textOf = (b: { text?: string; runs?: Run[] }) => b.text ?? (b.runs ?? []).map((r) => r.t).join('');
export const code = (id: string) => id.toUpperCase().replaceAll('.', '-');
export const headingOf = (f: Front[]) => textOf(f.find((x) => x.kind === 'title' || x.kind === 'heading')!);

// Long chapters are cut into parts, so that each page stays light on a phone.
function pack<T>(items: T[], size: (item: T) => number, limit: number): T[][] {
  const out: T[][] = []; let used = Infinity;
  for (const item of items) {
    const n = size(item);
    if (used + n > limit) { out.push([]); used = 0; }
    out.at(-1)!.push(item); used += n;
  }
  return out;
}
const group = <T, K>(items: T[], key: (item: T) => K) => {
  const m = new Map<K, T[]>();
  for (const i of items) { const k = key(i); m.has(k) ? m.get(k)!.push(i) : m.set(k, [i]); }
  return m;
};

export type NovelPage = { novel: Novel; part: number; parts: number; sections: Section[]; url: string };
export const novelPages: NovelPage[] = novels.flatMap((novel) =>
  pack(novel.sections, (s) => s.blocks.reduce((n, b) => n + count(textOf(b)), 0), 9500).map((sections, i, a) => (
    { novel, part: i + 1, parts: a.length, sections, url: `/novels/${novel.book}/${novel.number}/${i ? `${i + 1}/` : ''}` })));
export type BiblePage = { book: BibleBook; chapters: BibleChapter[]; url: string; title: string };
const chapterName = (n: number) => (n === 0 ? 'Prologue' : String(n));
export const biblePages: BiblePage[] = bible.flatMap((book) =>
  pack(book.chapters, (c) => c.verses.reduce((n, v) => n + count(v.t), 0), 10000).map((chapters) => {
    const [a, z] = [chapters[0].chapter, chapters.at(-1)!.chapter];
    return { book, chapters, url: `/bible/${book.book}/${a}/`, title: `${book.name} ${chapterName(a)}${a === z ? '' : ` to ${z}`}` };
  }));
export const chapterTitle = (book: BibleBook, c: BibleChapter) =>
  c.chapter === 0 ? `${book.name}, Prologue` : `${book.book === 'ps' ? 'Psalm' : book.name} ${c.chapter}`;
export const novelUrl = (n: { book: number; number: number }) => `/novels/${n.book}/${n.number}/`;
export const companionUrl = (c: { book: number; number: number }) => `/companion/${c.book}/${c.number}/`;
export const cccUrl = (n: number) => `/catechism/${Math.floor(n / 100)}/#ccc-${n}`;

const verses = new Map<string, { verse: Verse; url: string }>();
export const chapterUrls = new Map<string, string>();
for (const p of biblePages) for (const c of p.chapters) {
  chapterUrls.set(`${p.book.book}.${c.chapter}`, `${p.url}#${p.book.book}-${c.chapter}`);
  for (const v of c.verses) verses.set(v.id, { verse: v, url: `${p.url}#${anchor(v.id)}` });
}
export const verse = (id: string) => verses.get(id)!.verse;
export const verseUrl = (id: string) => verses.get(id)!.url;
/** 'esth.6.1' ... 'esth.6.7' -> 'Esther 6:1 to 7' in the CPDV's own numbers. */
export function rangeLabel(ids: string[]) {
  const [book, c, v] = ids[0].split('.'), [, c2, v2] = ids.at(-1)!.split('.');
  const name = book === 'ps' ? 'Psalm' : bible.find((b) => b.book === book)!.name;
  return `${name} ${c}:${v}` + (c === c2 ? (v === v2 ? '' : `–${v2}`) : `–${c2}:${v2}`);
}

type Place = { url: string; label: string; block?: Block; chapter: Companion | Novel };
const places = new Map<string, Place>();
const retold = new Map<string, string>();
for (const p of novelPages) for (const s of p.sections) {
  places.set(s.id, { url: `${p.url}#${anchor(s.id)}`, label: s.heading, chapter: p.novel });
  for (const v of s.verses) if (!retold.has(v)) retold.set(v, s.id);
  for (const b of s.blocks) places.set(b.id, { url: `${p.url}#${anchor(b.id)}`, label: `${p.novel.title}`, block: b, chapter: p.novel });
}
for (const c of companions) for (const b of c.blocks)
  places.set(b.id, { url: `${companionUrl(c)}#${anchor(b.id)}`, label: c.title, block: b, chapter: c });
export const place = (id: string) => { const p = places.get(id); if (!p) throw new Error(`Link to nowhere: ${id}`); return p; };
/** The novel section that retells a verse, if there is one. */
export const sectionOf = (verseId: string) => retold.get(verseId);

const byTarget = group(links, (l) => l.to);
const bySource = group(links, (l) => l.from);
export const linksFrom = (id: string) => bySource.get(id) ?? [];
export const linksToCcc = (n: number) => byTarget.get(`ccc.${n}`) ?? [];
/** Companion passages that quote or cite any of these verses, one entry per passage. */
export function companionOn(ids: string[]) {
  const seen = new Map<string, Link>();
  for (const id of ids) for (const l of byTarget.get(id) ?? []) seen.set(`${l.from}|${l.evidence}`, l);
  return [...seen.values()].sort((a, b) => Number(b.kind === 'quotes') - Number(a.kind === 'quotes'));
}
export const chapterOnCcc = (n: number) => companions.find((c) => c.ccc.includes(n));
export const cccNumbers = [...byTarget.keys()].filter((k) => k.startsWith('ccc.')).map((k) => Number(k.slice(4))).sort((a, b) => a - b);
export const cccSet = new Set(cccNumbers);
