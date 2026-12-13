import snapshot from './pubdev-snapshot.json' with { type: 'json' };

const { grantedPoints, maxPoints, downloadCount30Days, date } = snapshot;
const day = new Date(`${date}T00:00:00Z`);
if (
  ![grantedPoints, maxPoints, downloadCount30Days].every((value) => Number.isSafeInteger(value) && value >= 0)
  || maxPoints === 0 || grantedPoints > maxPoints
  || Number.isNaN(day.getTime()) || day.toISOString().slice(0, 10) !== date
) {
  throw new Error('Invalid pub.dev statistics snapshot.');
}

export const packageStats = {
  score: grantedPoints,
  maxScore: maxPoints,
  downloads: new Intl.NumberFormat('en-US').format(downloadCount30Days),
  date,
  dateLabel: new Intl.DateTimeFormat('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
  }).format(day),
  platforms: 6,
};
