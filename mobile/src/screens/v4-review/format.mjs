// How V4 writes a slice for people. The API and the code count slices from 0 (z = 44); a person counts from 1,
// so the slice with z = 44 of 88 is "45 / 88". Same output as the shared slice formatter V1 is adding
// (B5): when that lands in the shell, replace sliceNumber and sliceOf here with it.

export const sliceNumber = (index) => (Number.isInteger(index) ? index + 1 : null);

// "45 / 88"; "- / -" while the slice or the number of slices is not known.
export function sliceOf(index, total) {
  return Number.isInteger(index) && Number.isInteger(total) ? `${index + 1} / ${total}` : '- / -';
}

// A review status in words, for tags and notices: ACCEPTED -> "Accepted", NOT_REVIEWED -> "Not reviewed".
const STATUS_WORD = Object.freeze({
  NOT_REVIEWED: 'Not reviewed', ACCEPTED: 'Accepted', FLAGGED: 'Flagged', CORRECTED: 'Corrected',
});
export const statusWord = (status) => STATUS_WORD[status] || String(status);
