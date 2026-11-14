// An OK / Cancel question before something that cannot be taken back (Save, Reset, Cancel edits, Flag).
import { Alert } from 'react-native';

export default function confirm(title, message, onOk) {
  Alert.alert(title, message, [{ text: 'Cancel', style: 'cancel' }, { text: 'OK', onPress: onOk }]);
}
