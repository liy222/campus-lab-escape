import './register-typescript.mjs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
const { acceptsRunState } = await import('../src/v5/stateAcceptance.ts');
const { circuitPorts, durationLabel, saveTimeLabel } = await import('../src/game/presentationLogic.ts');

test('run responses cannot cross sessions, roll back revisions, revive retired generations or update an unmounted view', () => {
  const old = { generation: 'current', revision: 5 };
  const next = { session_id: 'run', generation: 'current', revision: 6 };
  const retired = new Set(['retired']);
  assert.equal(acceptsRunState(next, old, 'run', retired, true), true);
  assert.equal(acceptsRunState({ ...next, session_id: 'other' }, old, 'run', retired, true), false);
  assert.equal(acceptsRunState({ ...next, revision: 4 }, old, 'run', retired, true), false);
  assert.equal(acceptsRunState({ ...next, generation: 'retired' }, old, 'run', retired, true), false);
  assert.equal(acceptsRunState(next, old, 'run', retired, false), false);
  assert.equal(acceptsRunState(next, null, 'run', retired, true), true);
});

test('restart may advance generation and equal-revision synchronization remains valid', () => {
  assert.equal(acceptsRunState({ session_id: 'run', generation: 'new', revision: 6 }, { generation: 'old', revision: 5 }, 'run', new Set(), true), true);
  assert.equal(acceptsRunState({ session_id: 'run', generation: 'same', revision: 5 }, { generation: 'same', revision: 5 }, 'run', new Set(), true), true);
});

test('straight and elbow circuit terminals rotate clockwise for all server rotations', () => {
  const straight = [['N','S'], ['E','W'], ['S','N'], ['W','E']];
  const elbow = [['N','E'], ['E','S'], ['S','W'], ['W','N']];
  for (let rotation = 0; rotation < 4; rotation++) {
    assert.deepEqual(circuitPorts('I', rotation), straight[rotation]);
    assert.deepEqual(circuitPorts('L', rotation), elbow[rotation]);
  }
});

test('elapsed display carries hours, floors fractions and clamps negatives', () => {
  assert.equal(durationLabel(3661.9), '1:01:01');
  assert.equal(durationLabel(-1), '0:00:00');
  assert.equal(durationLabel(0), '0:00:00');
  assert.equal(saveTimeLabel('unavailable'), 'unavailable');
});
