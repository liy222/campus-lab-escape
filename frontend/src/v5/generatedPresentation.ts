import type { SequenceDevice } from '../api';
import type { GeneratedObject, GeneratedState } from './visual/types';

/** Display names only: saved definitions and submitted device IDs stay untouched. */
export function generatedText(text: string, clues: GeneratedState['clues'] = []): string {
  // Only substitute exact references to notes already in this player's notebook.
  return text.replace(/资料 ([A-Za-z0-9_-]+)/g, (reference, id) => {
    const index = clues.findIndex(clue => clue.clue_id === id);
    if (index < 0) return reference;
    const title = clues[index].title;
    if (title === reference) return `第 ${index + 1} 份资料`;
    return clues.some((other, i) => i !== index && other.title === title)
      ? `第 ${index + 1} 份资料（${title}）` : title;
  }).replace(/(?<![A-Za-z0-9_])device_([a-d])(?![A-Za-z0-9_])/g,
    (_, letter: string) => `设备 ${letter.toUpperCase()}`);
}

export function sequenceDeviceLabel(device: SequenceDevice): string {
  const symbol = generatedText(device.symbol);
  const label = generatedText(device.label);
  return symbol === label ? label : [symbol, label].filter(Boolean).join(' ');
}

export function itemAction(object: GeneratedObject, itemId: string) {
  if (object.completed) return undefined;
  return object.actions.find(entry => entry.tool === 'use_item' && entry.arguments.item_id === itemId);
}
