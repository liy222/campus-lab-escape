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
