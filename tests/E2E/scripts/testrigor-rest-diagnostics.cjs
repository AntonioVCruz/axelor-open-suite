// CLI 3.0.0 syntax validation only. Observe one request; never resend it.

function createDiagnosticFetch(fetchImpl, suite, log) {
  if (!/^[A-Za-z0-9]+$/.test(suite)) throw new Error('Invalid diagnostic suite');
  const endpoint = `https://api2.testrigor.com/api/v1/apps/${suite}/validate-syntax`;
  async function describe(response) {
    let text = '';
    let bodyReadable = true;
    let reader, timer;
    try {
      reader = response.clone().body.getReader();
      const read = async () => {
        const chunks = []; let size = 0;
        while (true) {
          const { done, value } = await reader.read();
          if (done) return Buffer.concat(chunks).toString('utf8');
          size += value.byteLength;
          if (size > 65536) throw new Error('Diagnostic body limit');
          chunks.push(Buffer.from(value));
        }
      };
      text = await Promise.race([read(), new Promise((_, reject) => {
        timer = setTimeout(() => reject(new Error('Diagnostic timeout')), 1000);
      })]);
    } catch { bodyReadable = false; }
    finally { clearTimeout(timer); if (reader) reader.cancel().catch(() => {}); }
    // A textual hint is not a provider attribution or permission to retry.
    const textMentions1010 = bodyReadable && /\b1010\b/.test(text);
    log({ kind: 'testrigor-syntax-http-diagnostic', status: response.status,
      textMentions1010, bodyReadable,
      rayHeaderPresent: response.headers.has('cf-ray'),
      method: 'POST', origin: 'https://api2.testrigor.com',
      path: `/api/v1/apps/${suite}/validate-syntax`, nodeVersion: process.version });
  }

  return async function diagnosticFetch(input, init) {
    // Support precisely the pinned CLI's string URL and JSON-string payload.
    // Reject mutable URL/Request/body inputs rather than silently altering Fetch semantics.
    if (typeof input !== 'string' || input !== endpoint || init?.method !== 'POST' || typeof init.body !== 'string') {
      throw new Error('Syntax diagnostic refuses an unexpected endpoint or method');
    }
    const first = await fetchImpl(endpoint, { ...init, headers: new Headers(init.headers), redirect: 'manual' });
    if (first.status !== 403) return first;
    await describe(first);
    return first;
  };
}

module.exports = { createDiagnosticFetch };

if (process.env.AXELOR_E2E_SYNTAX_DIAGNOSTIC === '1') {
  globalThis.fetch = createDiagnosticFetch(globalThis.fetch.bind(globalThis),
    process.env.TESTRIGOR_SUITE_ID || '', value => require('node:fs').appendFileSync(
      process.env.AXELOR_E2E_SYNTAX_METADATA_FILE, JSON.stringify(value) + '\n', { encoding: 'utf8', mode: 0o600 }));
}
