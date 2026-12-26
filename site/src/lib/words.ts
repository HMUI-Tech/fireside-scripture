// The site's own wording for who is speaking. Kept in one place.
export const voices = {
  bible: { label: 'The Bible, word for word', note: 'The exact text of the Catholic Public Domain Version (CPDV).' },
  retelling: { label: 'Novel retelling', note: 'Novel Book 1. The story in simpler English. Not the Bible’s own words.' },
  close: { label: 'Novel version, close to the CPDV', note: 'Novel Books 2 to 6. Mostly the CPDV’s words, with some difficult ones made simpler.' },
  catechism: { label: 'The Catechism, word for word', note: 'An exact quotation, with its paragraph number (CCC).' },
  elder: { label: 'The Elder', note: 'An invented teacher who explains the Catechism in plain words.' },
  listener: { label: 'A listener', note: 'Joy, Daniel, Sam and a few visitors. They are invented. They ask; they do not teach.' },
  thread: { label: 'Thread note', note: 'An explanation from the Catechism at the end of a novel chapter. Not Scripture.' },
};
export const novelVoice = (book: number) => (book === 1 ? voices.retelling : voices.close);
