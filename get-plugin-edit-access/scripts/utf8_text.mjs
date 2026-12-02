import { TextDecoder } from 'node:util';

export function assertUnicodeScalarText(text) {
  if (typeof text !== 'string' || !text.isWellFormed()) {
    throw new TypeError('Expected text without unpaired UTF-16 surrogates');
  }
  return text;
}

export function encodeJsonBody(payload) {
  const json = JSON.stringify(payload);
  // JSON escapes lone surrogates; validate parsed strings before sending.
  JSON.parse(json, (_key, value) => {
    if (typeof value === 'string') assertUnicodeScalarText(value);
    if (value && typeof value === 'object') Object.keys(value).forEach(assertUnicodeScalarText);
    return value;
  });
  return Buffer.from(json, 'utf8');
}

export function decodeJsonBytes(bytes) {
  return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes));
}

export function assertTextRoundTrip(expected, actual) {
  assertUnicodeScalarText(expected);
  assertUnicodeScalarText(actual);
  if (expected !== actual) throw new Error('Saved text differs from source; stop subsequent writes and inspect the saved version');
}
