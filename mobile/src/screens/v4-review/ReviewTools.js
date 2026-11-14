// The drawing tools of SCR-06, under the picture: which tool (Brush, Pan, Add, Erase, hold Source), the brush size,
// and a row of icon buttons (Undo, Redo, Reset; zoom out, Fit, zoom in). The shared ToolButton and IconButton draw
// the buttons; what a tap does is decided by the controller (ctl). Nothing here writes to the review.

import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';

import { IconButton, SegmentedControl } from '../../components/Controls';
import { ToolButton } from '../../components/Floating';
import { IconEye } from '../../components/icons';
import { color, size, space, type } from '../../components/theme';
import { brushSizePx, RADII } from './brush.mjs';
import confirm from './confirm';
import { MASK_STATE, MODE, TOOL } from './reviewScreen.mjs';
import {
  IconBrush, IconEraser, IconFit, IconMove, IconPlus, IconRedo, IconReset, IconUndo, IconZoomIn, IconZoomOut,
} from './toolIcons';

// Press and hold to see the source prediction alone; releasing brings the edits back. It looks like a ToolButton, but
// never dims while the finger is down (a pressed TouchableOpacity fades to 20%, which read as "disabled", B6):
// activeOpacity is 1, and holding is shown by the selected colours and by the chip on the picture.
function HoldSource({ ctl, on, disabled }) {
  const tint = on ? color.accent : color.t2;
  return (
    <TouchableOpacity
      style={[s.tool, on && s.toolOn, disabled && s.off]}
      activeOpacity={1}
      onPressIn={() => ctl.holdSource(true)}
      onPressOut={() => ctl.holdSource(false)}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel="Hold to show only the source prediction"
      accessibilityState={{ disabled: Boolean(disabled), selected: Boolean(on) }}
      testID="hold-source"
    >
      <IconEye size={size.iconSmall} color={tint} />
      <Text style={[s.toolT, { color: tint }]}>Hold source</Text>
    </TouchableOpacity>
  );
}

// A tool or a group that cannot be used on this slice (no pixels yet) is dimmed and takes no touch.
function Dim({ off, children, style }) {
  return <View style={[style, off && s.off]} pointerEvents={off ? 'none' : 'auto'}>{children}</View>;
}

export default function ReviewTools({ ctl, st }) {
  const b = st.brush;
  const editable = st.canEdit;
  return (
    <View style={s.root}>
      <View style={s.toolRow}>
        <View style={s.cell}><ToolButton icon={IconBrush} label="Brush" selected={st.mode === MODE.BRUSH} onPress={() => ctl.setMode(MODE.BRUSH)} /></View>
        <View style={s.cell}><ToolButton icon={IconMove} label="Pan" selected={st.mode === MODE.PAN} onPress={() => ctl.setMode(MODE.PAN)} /></View>
        <Dim off={!editable} style={s.cell}>
          <ToolButton icon={IconPlus} label="Add" selected={b.tool === TOOL.ADD} onPress={() => ctl.setTool(TOOL.ADD)} />
        </Dim>
        <Dim off={!editable} style={s.cell}>
          <ToolButton icon={IconEraser} label="Erase" selected={b.tool === TOOL.ERASE} onPress={() => ctl.setTool(TOOL.ERASE)} />
        </Dim>
        <View style={s.cell}><HoldSource ctl={ctl} on={st.sourceOnly} disabled={!st.layers} /></View>
      </View>

      <View style={s.sizeRow}>
        <Text style={s.sizeLabel}>Brush size</Text>
        <Dim off={!editable}>
          <SegmentedControl
            label="Brush size, pixels across"
            options={RADII.map((rad) => ({ value: rad, label: `${brushSizePx(rad)} px` }))}
            value={b.radius}
            onChange={(rad) => ctl.setRadius(rad)}
          />
        </Dim>
      </View>

      <View style={s.iconRow}>
        <IconButton icon={IconUndo} label="Undo" disabled={!editable || !b.canUndo} onPress={() => ctl.undo()} />
        <IconButton icon={IconRedo} label="Redo" disabled={!editable || !b.canRedo} onPress={() => ctl.redo()} />
        <IconButton icon={IconReset} label="Reset" tint={color.danger}
          disabled={!editable || (b.maskState === MASK_STATE.SOURCE && !b.canRedo)}
          onPress={() => confirm('Reset to the source?', 'Every open slice goes back to the source mask and the undo history is cleared.', () => ctl.reset())} />
        <View style={s.grow} />
        <IconButton icon={IconZoomOut} label="Zoom out" onPress={() => ctl.zoomBy(0.5)} />
        <IconButton icon={IconFit} label="Fit" onPress={() => ctl.fitView()} />
        <IconButton icon={IconZoomIn} label="Zoom in" onPress={() => ctl.zoomBy(2)} />
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  root: { gap: space.s },
  toolRow: { flexDirection: 'row', gap: space.xs },
  cell: { flex: 1 },
  // the Hold source cell: the same 52 dp tool as the shared ToolButton
  tool: { height: size.tool, borderRadius: 7, alignItems: 'center', justifyContent: 'center', gap: 2 },
  toolOn: { backgroundColor: color.accentSoft },
  toolT: { ...type.micro, letterSpacing: 0 },
  off: { opacity: 0.4 },
  sizeRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: space.s, minHeight: size.segmented + 16 },
  sizeLabel: { ...type.secondary, color: color.t2 },
  iconRow: { flexDirection: 'row', alignItems: 'center' },
  grow: { flex: 1 },
});
