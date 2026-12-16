import './register-typescript.mjs';
import { test, afterEach } from 'node:test';
import assert from 'node:assert/strict';
const { V5Client, sanitize } = await import('../src/v5/client.ts');
const originalFetch = globalThis.fetch;
const originalWindow = globalThis.window;
globalThis.window = { setTimeout, clearTimeout };
afterEach(() => { globalThis.fetch = originalFetch; });
process.on('exit', () => { globalThis.window = originalWindow; });
const response = (data, status = 200) => new Response(JSON.stringify(data), { status });
const auth = { user: { user_id: 'synthetic-user', username: 'student' }, auth_context: 'synthetic-context', csrf_token: 'synthetic-csrf' };
const client = () => Object.assign(new V5Client(), { auth: structuredClone(auth) });

test('mutations bind CSRF and account context; reads do not send a body', async () => {
  const c = client();
  const calls = [];
  globalThis.fetch = async (url, options) => { calls.push({ url, ...options }); return response({ ok: true, data: {} }); };
  await c.request('sessions', { mode: 'classic' });
  await c.request('sessions');
  assert.equal(calls[0].headers['X-CSRF-Token'], auth.csrf_token);
  assert.equal(calls[0].headers['X-Auth-Context'], auth.auth_context);
  assert.equal(calls[0].credentials, 'same-origin');
  assert.equal(calls[0].cache, 'no-store');
  assert.equal(calls[1].method, 'GET');
  assert.equal(calls[1].body, undefined);
});

test('late response after identity change is rejected without invalidating the new account', async () => {
  const c = client(); let resolve;
  globalThis.fetch = () => new Promise(done => { resolve = done; });
  const pending = c.request('levels');
  c.epoch++;
  resolve(response({ ok: true, data: { levels: ['old-private-level'] } }));
  await assert.rejects(pending, { code: 'STALE_AUTH' });
  assert.equal(c.auth.user.username, 'student');
});

test('authentication failures clear credentials and invalidate once', async () => {
  const c = client(); let invalidations = 0;
  c.onInvalid = () => invalidations++;
  globalThis.fetch = async () => response({ ok: false, error: { code: 'AUTH_REQUIRED' } }, 401);
  await assert.rejects(c.request('levels'), { code: 'AUTH_REQUIRED' });
  assert.equal(c.auth.user, null);
  assert.equal(c.auth.csrf_token, '');
  assert.equal(c.epoch, 1);
  assert.equal(invalidations, 1);
});

test('a bound classic adapter refuses a different identity before sending', async () => {
  const c = client(); const adapter = c.classic('synthetic-run');
  c.epoch++;
  let calls = 0;
  globalThis.fetch = async () => { calls++; throw Error('must not send'); };
  assert.throws(() => adapter.state({}), { code: 'STALE_AUTH' });
  assert.equal(calls, 0);
});

test('model keys stay in headers and are removed from companion content', async () => {
  const c = client(); const key = 'synthetic-vendor-key-without-sk-prefix'; let sent;
  globalThis.fetch = async (url, options) => { sent = { url, ...options }; return response({ ok: true, data: {} }); };
  await c.classic('run/escaped').ai({}, { revision: 3, generation: 'g' }, `question ${key}`, { provider: 'deepseek', apiKey: key });
  assert.equal(sent.headers['X-AI-Api-Key'], key);
  assert.equal(sent.body.includes(key), false);
  assert.equal(sent.url.includes(key), false);
  assert.match(sent.url, /run%2Fescaped/);
  assert.match(JSON.parse(sent.body).message, /已隐藏/);
});

test('reflected arbitrary vendor key is redacted from an error', async () => {
  const c = client(); const key = 'synthetic-arbitrary-credential';
  globalThis.fetch = async () => response({ ok: false, error: { code: 'MODEL_UNAVAILABLE', message: `invalid ${key}` } }, 400);
  await assert.rejects(c.request('level-generations', {}, { 'X-AI-Api-Key': key }), error => {
    assert.equal(error.message.includes(key), false);
    assert.match(error.message, /已隐藏/);
    return true;
  });
});

test('malformed and failed network responses give an uncertain result without retry', async () => {
  const c = client(); let calls = 0;
  globalThis.fetch = async () => { calls++; return new Response('<html>offline</html>'); };
  await assert.rejects(c.request('sessions', {}), { code: 'NETWORK_ERROR' });
  assert.equal(calls, 1);
});

test('sanitizer removes all exact key occurrences and conventional secret tokens', () => {
  assert.equal(sanitize('one-secret one-secret sk-abcdefgh1234', 'one-secret'), '[已隐藏] [已隐藏] [已隐藏]');
});

test('an aborted request reports uncertainty and never retries the mutation', async () => {
  let calls = 0;
  globalThis.fetch = (_url, options) => {
    calls++;
    return new Promise((_resolve, reject) => options.signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError'))));
  };
  await assert.rejects(client().request('sessions', {}, {}, 1), { code: 'NETWORK_ERROR' });
  assert.equal(calls, 1);
});
