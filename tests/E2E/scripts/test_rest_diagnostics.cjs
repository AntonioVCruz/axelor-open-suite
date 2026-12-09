const test = require('node:test');
const assert = require('node:assert/strict');
const { createDiagnosticFetch } = require('./testrigor-rest-diagnostics.cjs');
const suite = 'FixtureSuite123';
const endpoint = `https://api2.testrigor.com/api/v1/apps/${suite}/validate-syntax`;
const secret = 'harmless-auth-body-cookie-marker';
const options = { method: 'POST', body: '{}', headers: { 'auth-token': secret, Accept: 'application/json' } };
test('success preserves inputs and sends once', async () => {
  let calls = 0;
  const fetch = createDiagnosticFetch(async (url, init) => {
    calls++; assert.equal(url, endpoint); assert.equal(init.body, options.body);
    assert.equal(init.headers.get('auth-token'), secret); assert.equal(init.headers.has('User-Agent'), false);
    assert.equal(init.redirect, 'manual'); return new Response('{}');
  }, suite, () => assert.fail('No denial'));
  assert.equal((await fetch(endpoint, options)).status, 200); assert.equal(calls, 1);
});
test('all403 bodies give metadata only without any resend', async () => {
  for (const body of ['Forbidden', 'Cloudflare Error 1010', '{"error":"1010"}', secret]) {
    let calls = 0; const logs = [];
    const fetch = createDiagnosticFetch(async () => {
      calls++; return new Response(body, { status: 403, headers: { 'cf-ray': 'abcdef1234567890-IAD' } });
    }, suite, value => logs.push(value));
    assert.equal((await fetch(endpoint, options)).status, 403); assert.equal(calls, 1);
    assert.equal(logs[0].rayHeaderPresent, true);
    assert.equal(JSON.stringify(logs).includes('abcdef1234567890'), false);
    assert.equal(logs[0].textMentions1010, body.includes('1010'));
    assert.equal(JSON.stringify(logs).includes(secret), false);
  }
});
test('oversized and stalled reads are bounded and never resent', async () => {
  for (const response of [new Response('x'.repeat(65537), { status: 403 }),
    { status: 403, headers: new Headers(), clone: () => ({ body: new ReadableStream({ start() {} }) }) }]) {
    let calls = 0; const logs = []; const start = Date.now();
    const fetch = createDiagnosticFetch(async () => { calls++; return response; }, suite, value => logs.push(value));
    assert.equal((await fetch(endpoint, options)).status, 403); assert.ok(Date.now() - start < 2000);
    assert.equal(calls, 1); assert.equal(logs[0].bodyReadable, false); assert.equal(logs[0].textMentions1010, false);
  }
});
test('mutable and unexpected inputs fail before transport', async () => {
  const fetch = createDiagnosticFetch(() => assert.fail('Unexpected transport'), suite, () => {});
  for (const [url, init] of [[new URL(endpoint), options], [new Request(endpoint, options), {}],
    [endpoint.replace('validate-syntax', 'run'), options], [endpoint.replace(suite, 'Other'), options],
    [endpoint, { ...options, method: 'GET' }], [endpoint, { ...options, body: new Uint8Array(2) }]])
    await assert.rejects(fetch(url, init), /unexpected endpoint/);
});
test('omitted auth stays omitted, headers are snapshotted, redirects stay manual', async () => {
  const headers = { Accept: 'application/json' };
  const fetch = createDiagnosticFetch(async (url, init) => {
    headers['auth-token'] = secret; assert.equal(init.headers.has('auth-token'), false);
    assert.equal(init.redirect, 'manual');
    return new Response(null, { status: 302, headers: { Location: 'https://example.org/' } });
  }, suite, () => {});
  assert.equal((await fetch(endpoint, { ...options, headers })).status, 302);
});
test('malformed Ray and reader failures never expose text', async () => {
  const logs = [];
  const fetch = createDiagnosticFetch(async () => ({ status: 403, headers: new Headers({ 'cf-ray': secret }),
    clone() { throw new Error(secret); } }), suite, value => logs.push(value));
  await fetch(endpoint, options); assert.equal(logs[0].rayHeaderPresent, true); assert.equal(logs[0].bodyReadable, false);
  assert.equal(JSON.stringify(logs).includes(secret), false);
});
