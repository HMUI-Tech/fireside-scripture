// The text that the search page looks through. One row per verse or passage:
// [address, reference, who is speaking, text]. The search runs in the reader's browser,
// so nothing that a reader types is sent anywhere.
import { bible, chapterTitle, companions, novels, place, quoteRuns, textOf, verseUrl, type Block } from '../../lib/content';

type Row = [string, string, string, string];

const bibleRows = (): Row[] => bible.flatMap((b) => b.chapters.flatMap((c) => c.verses.map((v): Row =>
  [verseUrl(v.id), `${chapterTitle(b, c)}:${v.n}`, 'Bible', v.t.replace(/<\/?I>/g, '')])));

const novelRows = (): Row[] => novels.flatMap((n) => n.sections.flatMap((s) => s.blocks.filter((b) => b.kind !== 'thread_label').map((b): Row =>
  [place(b.id).url, s.kind === 'thread' ? `The Thread: ${n.title}` : s.heading, s.kind === 'thread' ? 'Thread note' : 'Novel', textOf(b)])));

function speaker(b: Block) {
  if (b.kind === 'bible_quote') return `Bible quotation, ${b.source}`;
  if (b.kind === 'catechism_quote') return `Catechism quotation, ${b.source}`;
  return b.speaker ?? 'Companion';
}
const companionRows = (): Row[] => companions.flatMap((c) => c.blocks
  .filter((b) => !['title', 'range', 'part', 'subheading'].includes(b.kind))
  .map((b): Row => [place(b.id).url, c.title, speaker(b), b.quote ? (quoteRuns(b.quote) ?? []).map((r) => r.t).join('') : textOf(b)])
  .filter((r) => r[3]));

const texts = { bible: bibleRows, novel: novelRows, companion: companionRows };
export const getStaticPaths = () => Object.keys(texts).map((text) => ({ params: { text } }));
export const GET = ({ params }: { params: { text?: string } }) => new Response(JSON.stringify(texts[params.text as keyof typeof texts]()));
