// The picture on SCR-06: the MRI slice, the source prediction's edge, the edits, the brush ring, and the small glass
// chips over it (the slice's state, what the finger is painting, loading and error messages, the colour key).
// It also takes the touches: one finger paints, two fingers zoom and pan. What a touch does is decided in
// reviewScreen.mjs (ctl.touch); this file only forwards touches and draws ctl's state.

import React, { useCallback, useMemo, useRef } from 'react';
import { Image, PanResponder, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import Svg, { Circle, G, Path, Rect } from 'react-native-svg';

import { runsToPath } from '../../lib/mask.mjs';
import { Button } from '../../components/Controls';
import { color, errorClass, HAIRLINE, overlay, radius, space, type } from '../../components/theme';
import Notice from './Notice';
import { MASK_STATE, PIXELS, TOOL } from './reviewScreen.mjs';

// The layers. The source prediction is drawn as the viewer draws a prediction (orange outline on a dark halo). Edits
// are filled: a saved correction in violet, an unsaved add in green and an unsaved erase in pink (never a red /
// green pair). Every layer also has a word in the key, so colour is never the only cue.
export const LAYER = Object.freeze({
  source: overlay.prediction,
  savedAdd: '#d2a8ff',
  savedErase: '#4b3366',
  unsavedAdd: errorClass.TP,
  unsavedErase: errorClass.FP,
});

const STATE_WORD = Object.freeze({
  [MASK_STATE.SOURCE]: 'Source',
  [MASK_STATE.UNSAVED]: 'Unsaved edits',
  [MASK_STATE.SAVED]: 'Saved',
});

// Why a slice is not drawn, in words for the person.
const PIXEL_REASON = Object.freeze({
  NO_DECODER: 'This version of the app cannot draw masks. Review status still works.',
  CONTRACT_DRIFT: 'The mask the server sent did not pass the app\'s checks, so it is not drawn.',
  VARIANT_MISMATCH: 'The server sent another prediction than this review\'s, so it is not drawn.',
  SOURCE_MASK_MISMATCH: 'The server sent a slice of another mask than this review\'s source prediction, so it is not drawn and cannot be edited.',
  TRANSPORT_UNREACHABLE: 'The mask could not be loaded.',
  BASE_UNAVAILABLE: 'This review is already corrected and continues from its latest version, but that version\'s slice could not be loaded. The slice cannot be edited: editing from the original prediction would drop the earlier correction.',
  BASE_MISMATCH: 'The server answered with another version than the review\'s latest, so the slice is not drawn. Refresh the review.',
});

function Runs({ runs, fill, opacity = 1 }) {
  return runs.map((r, i) => <Rect key={i} x={r.x} y={r.y} width={r.len} height={1} fill={fill} opacity={opacity} />);
}

// A glass chip over the image. It never reaches the image's edge: the row it sits in is inset and the text is cut.
function GlassChip({ text, tint = color.t1, testID, accessibilityLabel }) {
  return (
    <View style={s.chip} accessibilityLabel={accessibilityLabel} testID={testID}>
      <Text style={[s.chipT, { color: tint }]} numberOfLines={1}>{text}</Text>
    </View>
  );
}

// The colour key along the bottom edge: a swatch and a word for each layer.
export function Legend() {
  const item = (fill, label, line = false) => (
    <View style={s.legendItem} key={label}>
      <View style={[s.swatch, line ? { borderColor: fill, borderWidth: 2 } : { backgroundColor: fill }]} />
      <Text style={s.legendT}>{label}</Text>
    </View>
  );
  return (
    <View style={s.legend} pointerEvents="none">
      {item(LAYER.source, 'Source edge', true)}
      {item(LAYER.savedAdd, 'Saved')}
      {item(LAYER.unsavedAdd, 'Added')}
      {item(LAYER.unsavedErase, 'Erased')}
    </View>
  );
}

export default function ReviewCanvas({ ctl, st }) {
  const ref = useRef(null);
  const origin = useRef({ x: 0, y: 0 });
  const points = (evt) => evt.nativeEvent.touches.map((t) => ({ x: t.pageX - origin.current.x, y: t.pageY - origin.current.y }));
  const responder = useMemo(() => PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onMoveShouldSetPanResponder: () => true,
    onPanResponderTerminationRequest: () => false,
    onPanResponderGrant: (evt) => ctl.touch.grant(points(evt)),
    onPanResponderStart: (evt) => ctl.touch.fingers(points(evt)),
    onPanResponderMove: (evt) => ctl.touch.move(points(evt)),
    onPanResponderRelease: () => ctl.touch.release(),
    onPanResponderTerminate: () => ctl.touch.terminate(),
  }), [ctl]);

  const onLayout = useCallback((e) => {
    const { width, height } = e.nativeEvent.layout;
    ctl.setViewport(width, height);
    // Touches arrive in page coordinates whichever child they land on, so keep the canvas origin.
    if (ref.current) ref.current.measure((x, y, w, h, px, py) => { origin.current = { x: px, y: py }; });
  }, [ctl]);

  const t = st.transform;
  const layers = st.layers;
  const edits = layers && !st.sourceOnly;
  const [nx, ny] = st.shape || [0, 0];
  const px = st.slice && st.slice.pixels;
  const word = st.slice && st.slice.maskState ? STATE_WORD[st.slice.maskState] : null;
  // While Source is held the chip says what is shown instead of the slice's state.
  const stateText = word && st.sourceOnly ? 'Source only — release to see your edits' : word;
  const mri = st.slice ? st.slice.mriUri : null;
  const painting = st.ring
    ? `${st.brush.tool === TOOL.ERASE ? 'Erase' : 'Add'} · ${st.brushPx} px`
    : null;
  return (
    <View style={s.canvas} ref={ref} collapsable={false} onLayout={onLayout} {...responder.panHandlers}>
      {t && mri && (
        <Image
          source={{ uri: mri }}
          resizeMode="stretch"
          accessibilityIgnoresInvertColors
          style={{ position: 'absolute', left: t.panX, top: t.panY, width: nx * t.zoom, height: ny * t.zoom }}
        />
      )}
      {t && (
        <Svg width="100%" height="100%" pointerEvents="none">
          <G transform={`translate(${t.panX} ${t.panY}) scale(${t.zoom})`}>
            <Rect x={0} y={0} width={nx} height={ny} fill={mri ? 'none' : color.surface} />
            {layers && st.sourceOnly && (
              <Path d={runsToPath(layers.source)} fill={LAYER.source} opacity={0.4} testID="source-fill" />
            )}
            {/* The source's edge on a dark halo, 1.75 screen pixels wide at any zoom, under the edits: the edits are
                see-through, so the line still shows where an edit crosses it. */}
            {layers && (
              <Path d={layers.sourceOutline} fill="none" stroke={overlay.halo} strokeWidth={3.5 / t.zoom}
                strokeLinecap="square" testID="source-halo" />
            )}
            {layers && (
              <Path d={layers.sourceOutline} fill="none" stroke={LAYER.source} strokeWidth={1.75 / t.zoom}
                strokeLinecap="square" testID="source-outline" />
            )}
            {edits && <Runs runs={layers.saved.filter((r) => r.kind === 'add')} fill={LAYER.savedAdd} opacity={0.75} />}
            {edits && <Runs runs={layers.saved.filter((r) => r.kind === 'erase')} fill={LAYER.savedErase} opacity={0.85} />}
            {edits && <Runs runs={layers.unsaved.filter((r) => r.kind === 'add')} fill={LAYER.unsavedAdd} opacity={0.75} />}
            {edits && <Runs runs={layers.unsaved.filter((r) => r.kind === 'erase')} fill={LAYER.unsavedErase} opacity={0.75} />}
            {/* The brush ring: as wide as one stamp, around the pixel under the finger; white on a dark rim so it
                shows on any image. */}
            {st.ring && (
              <G testID="brush-ring">
                <Circle cx={st.ring.cx} cy={st.ring.cy} r={st.ring.r} fill="none" stroke="#000000" strokeOpacity={0.6}
                  strokeWidth={3 / t.zoom} />
                <Circle cx={st.ring.cx} cy={st.ring.cy} r={st.ring.r} fill="none" stroke="#ffffff" strokeWidth={1.5 / t.zoom} />
              </G>
            )}
          </G>
        </Svg>
      )}

      <View style={s.top} pointerEvents="none">
        <View style={s.topLeft}>
          {stateText ? (
            <GlassChip text={stateText} tint={st.slice.maskState === MASK_STATE.UNSAVED && !st.sourceOnly ? color.warn : color.t1}
              testID="mask-state" />
          ) : null}
          {px && px.kind === PIXELS.SYNTHETIC && (
            <GlassChip text="Synthetic stand-in: fixture mode has no pixels. Not a prediction, not patient data." tint={color.warn} />
          )}
          {px && px.kind === PIXELS.SERVED && !mri && st.slice.mriReason && (
            <GlassChip text="The MRI image could not be loaded; the masks are drawn on a dark background." tint={color.t2} />
          )}
        </View>
        {/* A finger hides the ring when zoomed out, so the stamp is also said in words; the pixel is for a screen reader. */}
        {painting ? (
          <GlassChip text={painting} testID="painting"
            accessibilityLabel={`${painting} wide, at x ${st.ring.x}, y ${st.ring.y}`} />
        ) : null}
      </View>

      {px && px.kind === PIXELS.LOADING && <Text style={s.message}>Loading slice…</Text>}
      {px && px.kind === PIXELS.UNAVAILABLE && (
        <View style={s.messageBox}>
          <Text style={s.messageT} testID="pixels-unavailable">
            {PIXEL_REASON[px.reason] || 'This slice could not be drawn.'}
          </Text>
          {px.retryable && <Button label="Retry slice" variant="secondary" onPress={() => ctl.retrySlice()} />}
        </View>
      )}
      {/* Along the bottom edge: what the last action did (tap to dismiss it), then the colour key. Over the
          picture, so a message appearing never changes the size of the canvas (and so never the zoom). */}
      <View style={s.bottom} pointerEvents="box-none">
        {st.notice ? (
          <TouchableOpacity style={s.notice} onPress={() => ctl.dismissNotice()} accessibilityRole="button"
            accessibilityHint="Dismisses this message">
            <Notice notice={st.notice} />
          </TouchableOpacity>
        ) : null}
        <Legend />
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  canvas: { flex: 1, backgroundColor: color.viewer, overflow: 'hidden', minHeight: 240 },
  top: {
    position: 'absolute', top: space.s, left: space.s, right: space.s,
    flexDirection: 'row', alignItems: 'flex-start', justifyContent: 'space-between', gap: space.s,
  },
  topLeft: { flexShrink: 1, gap: space.xs, alignItems: 'flex-start' },
  chip: {
    maxWidth: '100%', paddingHorizontal: space.s, paddingVertical: space.xs, borderRadius: radius.s,
    backgroundColor: color.glass, borderWidth: HAIRLINE, borderColor: color.glassEdge,
  },
  chipT: { ...type.micro },
  message: { ...type.body, color: color.t1, position: 'absolute', top: '45%', left: space.l, right: space.l, textAlign: 'center' },
  messageBox: { position: 'absolute', top: '30%', left: space.l, right: space.l, alignItems: 'center', gap: space.s },
  messageT: { ...type.body, color: color.t1, textAlign: 'center' },
  bottom: { position: 'absolute', left: space.s, right: space.s, bottom: space.s, gap: space.s },
  notice: {
    paddingHorizontal: space.m, paddingVertical: space.s, borderRadius: radius.m, minHeight: 48, justifyContent: 'center',
    backgroundColor: color.glass, borderWidth: HAIRLINE, borderColor: color.glassEdge,
  },
  legend: {
    flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: space.m, paddingHorizontal: space.s,
    paddingVertical: space.xs, borderRadius: radius.s, backgroundColor: color.glass, borderWidth: HAIRLINE,
    borderColor: color.glassEdge,
  },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: space.xs },
  swatch: { width: 12, height: 12, borderRadius: 2 },
  legendT: { ...type.caption, color: color.t2 },
});
