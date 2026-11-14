// node --test mobile/test/  - how V4 writes things for people (src/screens/v4-review/format.mjs) and the lines a finding
// shows in its row and in the Details sheet (findings.mjs).
import test from 'node:test';
import assert from 'node:assert/strict';

import { detailLines, evidenceLine, whereLine } from '../src/screens/v4-review/findings.mjs';
import { sliceNumber, sliceOf, statusWord } from '../src/screens/v4-review/format.mjs';

test('RV1 slices are counted from 1 for people: 45 / 88 is z = 44', () => {
  assert.equal(sliceNumber(44), 45);
  assert.equal(sliceNumber(null), null);
  assert.equal(sliceOf(44, 88), '45 / 88');
  assert.equal(sliceOf(0, 88), '1 / 88');
  assert.equal(sliceOf(87, 88), '88 / 88');
  assert.equal(sliceOf(null, 88), '- / -');
  assert.equal(sliceOf(44, undefined), '- / -');
  assert.equal(statusWord('NOT_REVIEWED'), 'Not reviewed');
  assert.equal(statusWord('CORRECTED'), 'Corrected');
  assert.equal(statusWord('SOMETHING_NEW'), 'SOMETHING_NEW', 'an unknown status is shown as it is');
});

test('RV2 a finding reads "CASE · Slice n" in its row; every id is in the Details lines, the PDF keeps its evidence column', () => {
  const f = {
    findingId: 'FINDING_7', studyId: 'STUDY_LA_001', experimentId: 'EXP-D-100', runId: 'RUN_EXP-D-100_CASE_0029', variant: 'RAW',
    caseId: 'CASE_0029', sliceIndex: 44, region: { kind: 'POINT', x: 310, y: 262 }, revision: 3,
  };
  assert.equal(whereLine(f), 'CASE_0029 · Slice 45');
  assert.equal(whereLine({ caseId: 'CASE_0029', sliceIndex: null }), 'CASE_0029');
  assert.equal(whereLine({ caseId: null, sliceIndex: null }), 'No case recorded');
  assert.deepEqual([...detailLines(f)], [
    'Finding FINDING_7', 'Case CASE_0029', 'Slice 45 (z = 44)', 'Run RUN_EXP-D-100_CASE_0029', 'Prediction RAW', 'Experiment EXP-D-100',
    'Region: point at x 310, y 262', 'Study STUDY_LA_001', 'Revision 3',
  ]);
  assert.equal(evidenceLine(f), 'CASE_0029 · slice 45 · run RUN_EXP-D-100_CASE_0029 · RAW · exp EXP-D-100 · point (310, 262)');
  assert.ok(!whereLine(f).includes('RUN_') && !whereLine(f).includes('EXP-'), 'no run and no experiment id in the row');
});
