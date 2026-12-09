import test from 'node:test';
import assert from 'node:assert/strict';
import { generateKeyPairSync, privateDecrypt, constants } from 'node:crypto';
import { main } from './preflight_ai_login.mjs';

const { publicKey, privateKey } = generateKeyPairSync('rsa', { modulusLength: 2048 });
async function run({ mode = 'api-key', roles = ['admin'], status = 200, probeStatus = 200, env, credentials, retry = false, extraArgs = [], defaultMode = false, noProbe = false } = {}) {
  const requests = [], output = [];
  const originalFetch = globalThis.fetch, originalLog = console.log;
  let logins = 0;
  globalThis.fetch = async (url, options) => {
    const path = new URL(url).pathname;
    requests.push({ path, ...options });
    assert.equal(options.redirect, 'error');
    let body = {}, code = 200;
    if (path.endsWith('/ping')) body = { message: 'pong' };
    else if (path.endsWith('/auth-password-public-key')) body = { algorithm: 'RSA-OAEP-256', public_key_pem: publicKey.export({ type: 'spki', format: 'pem' }) };
    else if (path.endsWith('/auth-login')) {
      const payload = JSON.parse(options.body);
      assert.equal(payload.password, undefined);
      assert.equal(privateDecrypt({ key: privateKey, padding: constants.RSA_PKCS1_OAEP_PADDING, oaepHash: 'sha256' }, Buffer.from(payload.password_ciphertext, 'base64')).toString(), 'test-password');
      logins++;
      if (retry && logins === 1) { code = 400; body = { detail: 'password_ciphertext is invalid.' }; }
      else body = { access_token: 'test-access-token' };
    } else {
      assert.equal(options.headers[mode === 'api-key' ? 'X-API-Key' : 'Authorization'], mode === 'api-key' ? 'test-api-key' : 'Bearer test-access-token');
      assert.equal(options.headers[mode === 'api-key' ? 'Authorization' : 'X-API-Key'], undefined);
      if (path.endsWith('/auth-me')) { code = status; body = { roles, detail: 'test-api-key' }; }
      else { code = probeStatus; body = { message: 'test-api-key' }; }
    }
    return { status: code, text: async () => JSON.stringify(body) };
  };
  console.log = value => output.push(value);
  try {
    const exitCode = await main(['--project-url', 'https://example.test/project', ...(defaultMode ? [] : ['--auth', mode]), ...(noProbe ? [] : ['--probe', '_code/modules']), ...extraArgs], env ?? { LAFENICE_API_KEY: 'test-api-key', LAFENICE_AI_ACCOUNT: 'test-account', LAFENICE_AI_PASSWORD: 'test-password' }, credentials);
    const text = output.join('');
    for (const secret of ['test-api-key', 'test-password', 'test-access-token', 'test-account']) assert.ok(!text.includes(secret));
    return { exitCode, requests, result: JSON.parse(text), logins };
  } finally { globalThis.fetch = originalFetch; console.log = originalLog; }
}
test('API Key accepts non-ai owner, uses only Key header, skips login', async () => {
  const r = await run(); assert.equal(r.exitCode, 0); assert.equal(r.logins, 0); assert.equal(r.result.auth_method, 'api-key'); assert.equal(r.result.required_role_verified, null);
});
test('invalid Key stops without fallback', async () => {
  const r = await run({ status: 401 }); assert.equal(r.exitCode, 1); assert.equal(r.logins, 0); assert.ok(!r.requests.some(x => x.path.endsWith('/_code/modules')));
});
test('forbidden development endpoint fails preflight', async () => { assert.equal((await run({ probeStatus: 403 })).exitCode, 1); });
test('missing Key does not fall back to available password', async () => {
  const r = await run({ env: { LAFENICE_AI_ACCOUNT: 'test-account', LAFENICE_AI_PASSWORD: 'test-password' } }); assert.equal(r.exitCode, 2); assert.equal(r.requests.length, 0);
});
test('AI login preserves RSA encryption and ai verification', async () => { const r = await run({ mode: 'ai', roles: ['ai'] }); assert.equal(r.exitCode, 0); assert.equal(r.logins, 1); assert.equal(r.result.required_role_verified, 'ai'); });
test('password mode still rejects admin-only owner', async () => { assert.equal((await run({ mode: 'ai' })).exitCode, 1); });
test('AI login retries stale ciphertext once', async () => { const r = await run({ mode: 'ai', roles: ['ai'], retry: true }); assert.equal(r.exitCode, 0); assert.equal(r.logins, 2); });

test('API Key defaults to a protected Code Registry probe and accepts custom env', async () => {
  const r = await run({ noProbe: true, extraArgs: ['--api-key-env', 'CUSTOM_KEY'], env: { CUSTOM_KEY: 'test-api-key' } });
  assert.equal(r.exitCode, 0); assert.deepEqual(r.result.probes.map(x => x.endpoint), ['_code/modules']);
});
test('historical invocation defaults to ai login even with a Key present', async () => {
  const r = await run({ mode: 'ai', roles: ['ai'], defaultMode: true }); assert.equal(r.exitCode, 0); assert.equal(r.result.auth_method, 'ai');
});
test('invalid authentication mode is rejected before requests', async () => {
  await assert.rejects(() => main(['--project-url', 'https://example.test', '--auth', 'other'], {}), /--auth must be/);
});

test('prompt Key verifies identity and protected endpoint without environment setup', async () => {
  const env = {};
  const r = await run({ env, credentials: { apiKey: 'test-api-key' } });
  assert.equal(r.exitCode, 0);
  assert.equal(r.logins, 0);
  assert.equal(r.result.auth_method, 'api-key');
  assert.deepEqual(r.requests.map(x => x.path), ['/project/api/ping', '/project/api/auth-me', '/project/api/_code/modules']);
  assert.deepEqual(env, {});
});

test('explicit prompt Key takes precedence over an environment Key', async () => {
  const env = { LAFENICE_API_KEY: 'different-environment-key' };
  const r = await run({ env, credentials: { apiKey: 'test-api-key' } });
  assert.equal(r.exitCode, 0);
  assert.equal(env.LAFENICE_API_KEY, 'different-environment-key');
});

test('rejected prompt Key stops without retrying an environment Key or password', async () => {
  const r = await run({ status: 401, credentials: { apiKey: 'test-api-key' }, env: {
    LAFENICE_API_KEY: 'different-environment-key', LAFENICE_AI_ACCOUNT: 'test-account', LAFENICE_AI_PASSWORD: 'test-password',
  } });
  assert.equal(r.exitCode, 1);
  assert.deepEqual(r.requests.map(x => x.path), ['/project/api/ping', '/project/api/auth-me']);
});

test('prompt Key still fails when the protected endpoint denies access', async () => {
  const r = await run({ env: {}, credentials: { apiKey: 'test-api-key' }, probeStatus: 403 });
  assert.equal(r.exitCode, 1);
  assert.equal(r.result.probes[0].status, 403);
});

test('empty explicit Key does not silently select an environment Key', async () => {
  const r = await run({ credentials: { apiKey: '  ' } });
  assert.equal(r.exitCode, 2);
  assert.equal(r.requests.length, 0);
});
