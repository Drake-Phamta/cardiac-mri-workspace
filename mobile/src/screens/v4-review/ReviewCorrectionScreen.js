// SCR-06 Review / Correction, Direction A: the picture with the source prediction's edge and the edits (ReviewCanvas),
// a slice bar above it, the drawing tools (ReviewTools) and the review (ReviewPanels) under it, Save at the bottom.
// The logic is in reviewScreen.mjs; this file fetches what the controller asks for (the readers), keeps the leave
// guard, and puts the parts together. Ids, revisions and checksums are not on the page: the Details sheet has them.

import React, { useCallback, useEffect, useMemo, useReducer, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Text, View } from 'react-native';

import { RECOVERY, STATE } from '../../api/states.mjs';
import { decodeMaskPng } from '../../lib/maskPng';
import { useCall } from '../../api/RuntimeContext';
import { Button, IconButton } from '../../components/Controls';
import DetailsSheet from '../../components/DetailsSheet';
import { IconInfo, IconStepBack, IconStepForward } from '../../components/icons';
import StateView, { StatePanel } from '../../components/StateView';
import { color, HAIRLINE, space, type } from '../../components/theme';
import confirm from './confirm';
import { sliceNumber, statusWord } from './format.mjs';
import ReviewCanvas from './ReviewCanvas';
import { reviewDetailSections } from './reviewDetails.mjs';
import ReviewPanels from './ReviewPanels';
import { createReviewScreen, PHASE } from './reviewScreen.mjs';
import ReviewTools from './ReviewTools';

// The readers draw nothing: each fetches what the controller asks for and hands the answer back.
// They are keyed by what they fetch, so an answer can never be handed in for the wrong slice.
function RunReader({ ctl, client, runId }) {
  const { view } = useCall(client, 'analysis_run_get', { run_id: runId });
  useEffect(() => { if (view.state !== STATE.LOADING) ctl.provideRun(view); }, [view, ctl]);
  return null;
}

function SliceReader({ ctl, client, want }) {
  const prediction = useCall(client, 'prediction_slice_get',
    { run_id: want.runId, slice_index: want.z, variant: want.variant });
  const mri = useCall(client, 'mri_slice_get', { case_id: want.caseId, slice_index: want.z }, { enabled: want.needsMri });
  const reviewed = useCall(client, 'reviewed_mask_slice_get',
    { reviewed_mask_id: want.baseVersionId, slice_index: want.z }, { enabled: Boolean(want.baseVersionId) });
  const done = prediction.view.state !== STATE.LOADING
    && (!want.needsMri || mri.view.state !== STATE.LOADING)
    && (!want.baseVersionId || reviewed.view.state !== STATE.LOADING);
  useEffect(() => {
    if (!done) return;
    ctl.provideSlice(want.z, {
      prediction: prediction.view,
      mri: want.needsMri ? mri.view : null,
      reviewed: want.baseVersionId ? reviewed.view : null,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [done, ctl]);
  return null;
}

// The review's history, read only while the history is open (review_history_list, contract 1.2.0).
function HistoryReader({ ctl, client, want }) {
  const { view } = useCall(client, 'review_history_list', { review_id: want.reviewId });
  useEffect(() => { if (view.state !== STATE.LOADING) ctl.provideHistory(want.revision, view); }, [view, ctl, want.revision]);
  return null;
}

// Above the picture: the slice, with a button on each side (B4: nothing else shares this row, so no text can push the
// Next button off the screen), and Details at the right.
function SliceBar({ ctl, st, onDetails }) {
  const busy = Boolean(st.busy);
  return (
    <View style={s.bar}>
      <View style={s.nav} testID="slice-nav">
        <IconButton icon={IconStepBack} label="Previous slice" tint={color.t1}
          disabled={st.slice.index <= 0 || busy} onPress={() => ctl.prevSlice()} />
        <Text style={s.readout} testID="slice-readout">
          Slice <Text style={s.readoutN}>{sliceNumber(st.slice.index)}</Text> / {st.slice.total}
        </Text>
        <IconButton icon={IconStepForward} label="Next slice" tint={color.t1}
          disabled={st.slice.index >= st.slice.total - 1 || busy} onPress={() => ctl.nextSlice()} />
      </View>
      <IconButton icon={IconInfo} label="Details" onPress={onDetails} testID="review-details" />
    </View>
  );
}

export default function ReviewCorrectionScreen({ runtime, nav, params }) {
  // One AbortController per screen instance: unmounting aborts a byte fetch still in flight.
  const life = useMemo(() => (typeof AbortController === 'function' ? new AbortController() : null), [runtime, params]);
  const ctl = useMemo(
    () => createReviewScreen({ runtime, params, decodeMaskPng, signal: life ? life.signal : null }),
    [runtime, params, life],
  );
  const client = runtime.client;
  const [, tick] = useReducer((n) => n + 1, 0);
  const [detailsOpen, setDetailsOpen] = useState(false);
  useEffect(() => ctl.subscribe(tick), [ctl]);
  useEffect(() => { ctl.start(); }, [ctl]);
  useEffect(() => () => { if (life) life.abort(); }, [life]);
  const st = ctl.getState();

  // A covered screen unmounts in this navigator, so leaving would drop unsaved edits.
  // While a slice is unsaved, every way off the screen (Back, Android back, a tab, a push) asks first.
  const guarded = typeof nav.setLeaveGuard === 'function';
  useEffect(() => {
    if (!guarded) return;
    if (st.canLeave) { nav.setLeaveGuard(null); return; }
    nav.setLeaveGuard(() => new Promise((resolve) => {
      Alert.alert('Unsaved edits', `${ctl.getState().leaveBlockedReason} Leave anyway?`, [
        { text: 'Stay', style: 'cancel', onPress: () => resolve(false) },
        { text: 'Discard and leave', style: 'destructive', onPress: () => resolve(true) },
      ], { cancelable: true, onDismiss: () => resolve(false) });
    }));
  }, [guarded, st.canLeave, nav, ctl]);

  const onAction = useCallback((id) => {
    if (id === RECOVERY.BACK) {
      // With a leave guard the navigator asks; without one, never leave while a slice is unsaved.
      const now = ctl.getState();
      if (guarded || now.canLeave) nav.pop();
      else Alert.alert('Unsaved edits', now.leaveBlockedReason);
    } else if (id === RECOVERY.REFRESH || id === RECOVERY.RETRY) ctl.refresh();
  }, [ctl, nav, guarded]);

  if (st.phase === PHASE.CHOOSE_VARIANT) {
    return (
      <View style={s.pad}>
        <Text style={s.h1}>Which prediction do you want to review?</Text>
        <Text style={s.body}>A review covers one prediction. Choose the one you want to correct; the app never picks one for you.</Text>
        <View style={s.stack}>
          <Button label="RAW prediction" block onPress={() => ctl.chooseVariant('RAW')} testID="variant-RAW" />
          <Button label="PROCESSED prediction" variant="secondary" block onPress={() => ctl.chooseVariant('PROCESSED')} testID="variant-PROCESSED" />
        </View>
      </View>
    );
  }
  const readers = (
    <>
      {st.wants.run && <RunReader key={`run#${st.wants.run.epoch}`} ctl={ctl} client={client} runId={st.wants.run.runId} />}
      {st.wants.slice && <SliceReader key={`slice#${st.wants.slice.ticket}`} ctl={ctl} client={client} want={st.wants.slice} />}
      {st.wants.history && (
        <HistoryReader key={`history#${st.wants.history.reviewId}#${st.wants.history.revision}`} ctl={ctl} client={client}
          want={st.wants.history} />
      )}
    </>
  );
  if (st.phase !== PHASE.READY) {
    return (
      <>
        {readers}
        <StateView view={st.blockedView} what="the review" onAction={onAction} />
      </>
    );
  }

  const r = st.review;
  const b = st.brush;
  const src = b.source;

  const askSave = () => {
    const lines = [
      `Source: ${src.variant} prediction ${src.maskId}${src.synthetic ? ' — synthetic stand-in (fixture mode)' : ''}`,
      `Slice: ${b.unsavedSlices.map(sliceNumber).join(', ')}`,
      `Review: ${statusWord(r.status)} to Corrected. This saves a new version; the source prediction is never changed.`,
    ];
    if (r.status === 'ACCEPTED') lines.push('This review was Accepted; saving a correction moves it to Corrected.');
    confirm('Save correction?', lines.join('\n'), () => ctl.save({ confirmed: r.status === 'ACCEPTED' }));
  };
  const newFinding = () => nav.push('SCR-08', {
    caseId: st.target.caseId, runId: st.target.runId, variant: st.target.variant, sliceIndex: st.slice.index,
    experimentId: st.target.experimentId,
  }, {
    // Back reopens this review on the variant and slice that were on screen.
    caseId: st.target.caseId, variant: st.target.variant, sliceIndex: st.slice.index,
  });

  return (
    <View style={s.root}>
      {readers}
      <SliceBar ctl={ctl} st={st} onDetails={() => setDetailsOpen(true)} />
      {r.view.state !== STATE.SUCCESS && (
        <View style={s.banner}><StatePanel view={r.view} what="the review" onAction={onAction} compact /></View>
      )}

      <ReviewCanvas ctl={ctl} st={st} />

      <ScrollView style={s.tools} contentContainerStyle={s.toolsIn}>
        <ReviewTools ctl={ctl} st={st} />
        {b.baseId && (
          <Text style={s.hint} testID="continuing">
            Continuing from your last saved version. Reset goes back to the original {src.variant} prediction.
          </Text>
        )}
        <ReviewPanels ctl={ctl} st={st} guarded={guarded} onNewFinding={newFinding} />
      </ScrollView>

      <View style={s.footer}>
        <Button label="Cancel edits" variant="secondary" disabled={!st.canEdit || b.unsavedSlices.length === 0}
          onPress={() => confirm('Discard unsaved edits?', 'The working mask goes back to the last save (or the source).', () => ctl.cancel())} />
        <Button label={st.busy === 'saving' ? 'Saving…' : 'Save'} disabled={!st.canSave} onPress={askSave} testID="save" />
      </View>
      {!guarded && !st.canLeave && <Text style={s.footHint}>{st.leaveBlockedReason}</Text>}

      <DetailsSheet visible={detailsOpen} onClose={() => setDetailsOpen(false)} title="Review details"
        sections={detailsOpen ? reviewDetailSections(st) : []} testID="review-details-sheet" />
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: color.bg },
  pad: { flex: 1, padding: space.l, gap: space.m, backgroundColor: color.bg },
  h1: { ...type.screenTitle, color: color.t1 },
  body: { ...type.body, color: color.t2 },
  stack: { gap: space.s, marginTop: space.s },
  bar: { height: 56, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingLeft: space.xs, paddingRight: space.xs },
  nav: { flexDirection: 'row', alignItems: 'center', flexShrink: 0 },
  readout: { ...type.body, color: color.t2, fontVariant: ['tabular-nums'], minWidth: 88, textAlign: 'center' },
  readoutN: { ...type.readout, color: color.t1 },
  banner: { paddingHorizontal: space.l, paddingBottom: space.s },
  tools: { flexGrow: 0, maxHeight: 250, borderTopWidth: HAIRLINE, borderColor: color.hair },
  toolsIn: { padding: space.l, gap: space.m },
  hint: { ...type.caption, color: color.t3 },
  footer: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: space.l, paddingVertical: space.s,
    borderTopWidth: HAIRLINE, borderColor: color.hair,
  },
  footHint: { ...type.caption, color: color.t2, paddingHorizontal: space.l, paddingBottom: space.s },
});
