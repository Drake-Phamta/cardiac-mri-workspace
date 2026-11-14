// How V4 writes things for people. SCR-06 numbers a slice with the shared formatter (lib/sliceNumber.mjs: "45 / 88").
// That one needs the number of slices. A finding row and a history row know only the slice (z = 44), so they say
// "slice 45" with this: the same counting from 1, no total.

export const sliceNumber = (index) => (Number.isInteger(index) ? index + 1 : null);

// A review status in words, for tags and notices: ACCEPTED -> "Accepted", NOT_REVIEWED -> "Not reviewed".
const STATUS_WORD = Object.freeze({
  NOT_REVIEWED: 'Not reviewed', ACCEPTED: 'Accepted', FLAGGED: 'Flagged', CORRECTED: 'Corrected',
});
export const statusWord = (status) => STATUS_WORD[status] || String(status);
