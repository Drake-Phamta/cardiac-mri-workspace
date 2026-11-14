// One line that says what the last action did: a check for "done", an alert for "refused". Words come from the
// controllers (reviewScreen.mjs, findings.mjs); this only draws them. Used by SCR-06 and SCR-08.

import React from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { IconAlert, IconCheck } from '../../components/icons';
import { color, space, type } from '../../components/theme';

export default function Notice({ notice, style, testID = 'notice' }) {
  if (!notice) return null;
  const refused = notice.kind === 'refused';
  const Icon = refused ? IconAlert : IconCheck;
  return (
    <View style={[s.row, style]} accessibilityRole={refused ? 'alert' : undefined}>
      <Icon size={16} strokeWidth={2} color={refused ? color.warn : color.live} />
      <Text style={[s.text, refused && s.refused]} testID={testID}>{notice.text}</Text>
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-start', gap: space.s },
  text: { ...type.secondary, lineHeight: 18, color: color.t1, flex: 1 },
  refused: { color: color.warn },
});
