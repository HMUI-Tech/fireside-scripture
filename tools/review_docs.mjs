// node tools/review_docs.mjs: Word files for reviewers. Every passage has its speaker and its code.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const { Document, Packer, Paragraph, TextRun, HeadingLevel, Footer, PageNumber, ShadingType, BorderStyle } = createRequire(new URL('../site/package.json', import.meta.url))('docx');

const root = path.resolve(import.meta.dirname, '..'), out = path.join(root, 'out', 'review');
const read = (f) => JSON.parse(fs.readFileSync(path.join(root, f), 'utf8'));
const files = fs.readdirSync(path.join(root, 'content')).sort(), quotes = read('content-private/catechism_quotes.json');
const FONT = 'Georgia', code = (id) => id.toUpperCase().replaceAll('.', '-');
const runs = (list) => list.map((r) => new TextRun({ text: r.t, bold: !!r.b, italics: !!r.i }));
const tag = (id) => new TextRun({ text: `  ${code(id)}`, size: 16, color: '5A6B6E' });
const who = (text, extra = {}) => new Paragraph({ keepNext: true, spacing: { before: 160, after: 20 }, children: [new TextRun({ text, bold: true, size: 18 })], ...extra });
const body = (list, id, extra = {}) => new Paragraph({ spacing: { after: 100, line: 300 }, children: [...runs(list), tag(id)], ...extra });
const head = (text, heading, extra = {}) => new Paragraph({ text, heading, ...extra });
const line = { style: BorderStyle.SINGLE, size: 8, color: '10292D', space: 6 };
const boxed = { border: { top: line, bottom: line, left: line, right: line }, indent: { left: 200, right: 200 } };
const tint = { shading: { type: ShadingType.CLEAR, fill: 'FFF3D1' }, indent: { left: 200, right: 200 } };

function companionBlock(b) {
  if (b.kind === 'title') return [head(b.text, HeadingLevel.HEADING_1, { pageBreakBefore: true })];
  if (b.kind === 'part') return [head(b.text, HeadingLevel.HEADING_2)];
  if (b.kind === 'subheading') return [head(b.text, HeadingLevel.HEADING_3)];
  if (b.kind === 'elder') return [who(`The Elder${b.continued ? ', continuing' : ''}`), body(b.runs, b.id)];
  if (b.kind === 'listener') return [who(`${b.speaker}, a listener`, { indent: { left: 500 } }), body(b.runs, b.id, { indent: { left: 500 } })];
  if (b.kind === 'bible_quote') return [who(`The Bible, word for word (${b.source})`, tint), body(b.runs, b.id, tint)];
  if (b.kind === 'catechism_quote') return [who(`The Catechism, word for word (${b.source})`, boxed), body(quotes[b.quote].runs, b.id, boxed)];
  if (b.kind === 'item') return [body(b.runs, b.id, { numbering: { reference: 'dots', level: 0 } })];
  return [body(b.runs, b.id)];
}

const intro = (title) => [head(title, HeadingLevel.TITLE),
  new Paragraph({ spacing: { after: 160 }, children: [new TextRun({ text: 'Private draft for review. Not approved by the Church. Please do not pass it on: it contains Catechism quotations that still need permission.', bold: true })] }),
  new Paragraph({ spacing: { after: 160 }, text: 'To comment, use Word’s comments, write on the paper, or send a message. The small code after each passage tells the author exactly which one you mean.' })];

async function save(name, title, children) {
  const h = (size, before) => ({ run: { font: FONT, size, bold: true, color: '0E3B43' }, paragraph: { spacing: { before, after: 120 }, keepNext: true } });
  const doc = new Document({ title, creator: 'Hilary Martins-Udeze',
    styles: { default: { document: { run: { font: FONT, size: 22 } }, title: h(44, 0), heading1: h(34, 0), heading2: h(27, 320), heading3: h(23, 260) } },
    numbering: { config: [{ reference: 'dots', levels: [{ level: 0, format: 'bullet', text: '•', style: { paragraph: { indent: { left: 400, hanging: 260 } } } }] }] },
    sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1250, bottom: 1250, left: 1300, right: 1300 } } },
      footers: { default: new Footer({ children: [new Paragraph({ children: [new TextRun({ text: `${title}. Private draft. Page `, size: 16 }), new TextRun({ children: [PageNumber.CURRENT], size: 16 })] })] }) },
      children: [...intro(title), ...children] }] });
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out, name), await Packer.toBuffer(doc));
  console.log(name);
}

const chapters = (pattern) => files.filter((f) => pattern.test(f)).map((f) => read(`content/${f}`));
for (const book of [1, 2, 3, 4])
  await save(`Review - Companion Book ${book}.docx`, `Catechism companion, Book ${book}`, chapters(new RegExp(`^c${book}\\.ch`)).flatMap((c) => c.blocks.flatMap(companionBlock)));
await save('Review - Thread notes in the novels.docx', 'Thread notes in the novels', chapters(/^n\d\.c/).flatMap((c) => [
  head(`Book ${c.book}, chapter ${c.number}: ${c.title}`, HeadingLevel.HEADING_2),
  ...c.sections.at(-1).blocks.map((b) => body(b.runs, b.id))]));
