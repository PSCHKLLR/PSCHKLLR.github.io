import productionHomepage from '../../../index.html?raw';

// The scheduled refresh writes these three fields together in the production HTML.
const score = productionHomepage.match(/<dd id="pubdev-score">(\d+)<span> \/ (\d+)<\/span><\/dd>/);
const downloads = productionHomepage.match(/<dd id="pubdev-downloads">([\d,]+)<\/dd>/);
const date = productionHomepage.match(/<time id="pubdev-snapshot" datetime="(\d{4}-\d{2}-\d{2})">([^<]+)<\/time>/);
const platforms = productionHomepage.match(/<dt>Supported platforms<\/dt>\s*<dd>(\d+)<\/dd>/);

if (!score || !downloads || !date || !platforms) {
  throw new Error('The portfolio statistics snapshot is missing or has changed format.');
}

export const packageStats = {
  score: score[1],
  maxScore: score[2],
  downloads: downloads[1],
  date: date[1],
  dateLabel: date[2],
  platforms: platforms[1],
};
