import './register-typescript.mjs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
const { default: ObjectPanel } = await import('../src/v5/GeneratedObjectPanel.tsx');
const noop = () => {};
const base = {
  object: { object_id: 'lock', name: '资料锁', kind: 'device', description: '根据资料推理', mechanism: 'code', actions: [] },
  state: { clues: [], inventory: [] },
  disabled: false, pending: false, code: '', setCode: noop,
  credentials: { username: '', password: '' }, setCredentials: noop,
  sequence: [], setSequence: noop, action: noop,
};
const render = overrides => renderToStaticMarkup(createElement(ObjectPanel, { ...base, ...overrides }));

test('an unready code lock explains missing evidence and does not expose submission', () => {
  const html = render({});
  assert.match(html, /请先收集齐相关资料/);
  assert.doesNotMatch(html, /<form/);
});

test('an admitted code lock exposes a disabled empty draft and enables a filled draft', () => {
  const object = { ...base.object, actions: [{ tool: 'submit_code', arguments: { target_id: 'lock' } }] };
  assert.match(render({ object }), /<button disabled="">提交密码<\/button>/);
  assert.match(render({ object, code: '1234' }), /<button>提交密码<\/button>/);
  assert.match(render({ object, code: '1234', disabled: true }), /<button disabled="">提交密码<\/button>/);
});

test('a sequence draft cannot submit early or after completion', () => {
  const object = { ...base.object, mechanism: 'sequence', actions: [{ tool: 'submit_sequence', arguments: {} }] };
  const seq = { target_id: 'lock', status: 'editing', length: 4, devices: [{ device_id: 'a', label: '设备', symbol: 'A' }] };
  assert.match(render({ object, seq, sequence: ['a'] }), /<button disabled="">提交顺序<\/button>/);
  assert.match(render({ object, seq, sequence: ['a','a','a','a'] }), /<button>提交顺序<\/button>/);
  assert.match(render({ object, seq: { ...seq, status: 'completed' }, sequence: ['a','a','a','a'] }), /<button disabled="">顺序已确认<\/button>/);
});

test('inventory does not create use buttons on completed or unrelated objects', () => {
  const state = { clues: [], inventory: [{ item_id: 'key', name: '钥匙' }] };
  assert.doesNotMatch(render({ state }), /使用 钥匙/);
  const object = { ...base.object, completed: true, actions: [{ tool: 'use_item', label: '使用物品', arguments: { item_id: 'key', target_id: 'lock' } }] };
  assert.doesNotMatch(render({ state, object }), /使用 钥匙|使用物品/);
});

test('an actionable item lock shows one named use button and submits the admitted arguments', () => {
  const entry = { tool: 'use_item', label: '使用物品', arguments: { item_id: 'key', target_id: 'real-lock' } };
  const props = { ...base, object: { ...base.object, mechanism: 'item', actions: [entry] },
    state: { clues: [], inventory: [{ item_id: 'key', name: '钥匙' }, { item_id: 'other', name: '其它物品' }] } };
  const html = render(props);
  assert.equal((html.match(/使用 钥匙/g) || []).length, 1);
  assert.doesNotMatch(html, /使用 其它物品|使用物品/);
  const calls = [];
  const button = elements(ObjectPanel({ ...props, action: (...args) => calls.push(args) })).find(node => node.type === 'button');
  button.props.onClick();
  assert.deepEqual(calls, [['use_item', entry.arguments]]);
});

function elements(node) {
  if (Array.isArray(node)) return node.flatMap(elements);
  if (!node || typeof node !== 'object' || !node.props) return [];
  return [node, ...elements(node.props.children)];
}

test('empty or busy forms ignore submit events, including keyboard submission', () => {
  for (const tool of ['submit_code', 'submit_login']) {
    for (const draft of [
      { code: ' ', credentials: { username: '', password: '' } },
      { code: '1234', credentials: { username: 'user', password: 'pass' }, disabled: true },
    ]) {
      const calls = [];
      const tree = ObjectPanel({ ...base, ...draft, object: { ...base.object, actions: [{ tool, arguments: { target_id: 'lock' } }] },
        action: (...args) => calls.push(args) });
      elements(tree).find(node => node.type === 'form').props.onSubmit({ preventDefault: noop });
      assert.deepEqual(calls, []);
    }
  }
});

test('sequence labels, descriptions and clues translate public IDs once while submission keeps raw IDs', () => {
  const ids = ['device_d', 'device_a', 'device_c', 'device_b'];
  const seq = { target_id: 'lock', status: 'editing', length: 4,
    devices: ids.map(id => ({ device_id: id, label: id, symbol: id })) };
  const object = { ...base.object, description: 'device_a → device_d', mechanism: 'sequence',
    actions: [{ tool: 'submit_sequence', arguments: { target_id: 'real-lock' } }] };
  const state = { inventory: [], clues: [{ clue_id: 'source', object_id: 'lock', title: '资料', text: 'device_c、device_b' }] };
  const html = render({ object, state, seq, sequence: ids });
  assert.doesNotMatch(html.replace(/<[^>]+>/g, ''), /device_[a-d]|设备 A 设备 A/);
  assert.match(html, /data-device-id="device_a"/);
  assert.match(html, /设备 A/);
  assert.match(html, /设备 C、设备 B/);
  const calls = [];
  const tree = ObjectPanel({ ...base, object, state, seq, sequence: ids, action: (...args) => calls.push(args) });
  elements(tree).find(node => node.type === 'button' && node.props.children === '提交顺序').props.onClick();
  assert.deepEqual(calls, [['submit_sequence', { target_id: 'real-lock', device_ids: ids }]]);
});

test('an empty sequence draft has no clear operation and gated sequence explains prerequisites', () => {
  const object = { ...base.object, mechanism: 'sequence' };
  const seq = { target_id: 'lock', status: 'editing', length: 4, devices: [] };
  const html = render({ object, seq });
  assert.match(html, /<button disabled="">清除草稿<\/button>/);
  assert.match(html, /前置装置/);
});
