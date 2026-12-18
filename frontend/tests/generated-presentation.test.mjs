import './register-typescript.mjs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
const { generatedText, sequenceDeviceLabel, itemAction } = await import('../src/v5/generatedPresentation.ts');

test('only the known public device vocabulary is translated; old arbitrary symbols remain readable', () => {
  assert.equal(generatedText('device_a、device_b → device_c；device_d'), '设备 A、设备 B → 设备 C；设备 D');
  const old = 'device_alpha、device_z、old_device_a、device_a_2、E、F、星、月';
  assert.equal(generatedText(old), old);
  assert.equal(sequenceDeviceLabel({ device_id: 'old', symbol: '星', label: '观测仪' }), '星 观测仪');
  assert.equal(sequenceDeviceLabel({ device_id: 'old', symbol: '星', label: '星' }), '星');
  assert.equal(sequenceDeviceLabel({ device_id: 'device_a', symbol: 'device_a', label: '设备 A' }), '设备 A');
});

test('item action lookup accepts only the current unfinished object affordance', () => {
  const entry = { tool: 'use_item', arguments: { item_id: 'key', target_id: 'server-target' } };
  const object = { actions: [entry] };
  assert.equal(itemAction(object, 'key'), entry);
  assert.equal(itemAction(object, 'other'), undefined);
  assert.equal(itemAction({ ...object, completed: true }, 'key'), undefined);
  assert.equal(itemAction({ actions: [] }, 'key'), undefined);
});

test('references match only discovered notes, including ambiguous and legacy titles', () => {
  const notes = [{ clue_id: 'C1', title: '星图' }, { clue_id: 'C10', title: '顺位卡' }];
  assert.equal(generatedText('资料 C10 → 资料 C1；资料 C100；资料 C1_extra', notes),
    '顺位卡 → 星图；资料 C100；资料 C1_extra');
  notes.push({ clue_id: 'C3', title: '星图' }, { clue_id: 'C4', title: '资料 C4' });
  assert.equal(generatedText('资料 C3 → 资料 C4', notes), '第 3 份资料（星图） → 第 4 份资料');
});
