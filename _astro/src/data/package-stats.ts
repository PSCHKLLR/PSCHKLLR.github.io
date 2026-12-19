import clock from './pubdev-snapshot.json' with { type: 'json' };
import keypad from './pubdev-keypad-snapshot.json' with { type: 'json' };

type Snapshot = {
  grantedPoints: number;
  maxPoints: number;
  downloadCount30Days: number | null;
  date: string;
};

export function formatStats(snapshot: Snapshot, platforms: number) {
  const { grantedPoints, maxPoints, downloadCount30Days, date } = snapshot;
  const day = new Date(`${date}T00:00:00Z`);
  const valid = (value: number) => Number.isSafeInteger(value) && value >= 0;
  if (
    !valid(grantedPoints) || !valid(maxPoints) || maxPoints === 0 || grantedPoints > maxPoints
    || (downloadCount30Days !== null && !valid(downloadCount30Days))
    || Number.isNaN(day.getTime()) || day.toISOString().slice(0, 10) !== date
  ) {
    throw new Error('Invalid pub.dev statistics snapshot.');
  }
  return {
    score: grantedPoints,
    maxScore: maxPoints,
    downloads: downloadCount30Days === null ? 'Unavailable' : new Intl.NumberFormat('en-US').format(downloadCount30Days),
    date,
    dateLabel: new Intl.DateTimeFormat('en-GB', {
      day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
    }).format(day),
    platforms,
  };
}

// Keep the featured card and the original package overview on the same snapshot.
export const packageStats = formatStats(clock, 6);
export const statsByProject = new Map([
  ['flutter_true_time', packageStats],
  ['secure_scramble_keypad', formatStats(keypad, 2)],
]);
