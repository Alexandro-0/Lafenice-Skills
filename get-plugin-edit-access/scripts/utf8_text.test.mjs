import test from 'node:test';
import assert from 'node:assert/strict';
import { encodeJsonBody, decodeJsonBytes, assertTextRoundTrip } from './utf8_text.mjs';

const text = '繁體中文／日本語／😀／𠮷／e\u0301';
test('UTF-8 JSON preserves source text including combining marks', () => {
  const decoded = decodeJsonBytes(encodeJsonBody({ content: text }));
  assertTextRoundTrip(text, decoded.content);
  assert.equal(decoded.content, text);
});
test('invalid UTF-8 bytes fail instead of introducing replacement characters', () => {
  assert.throws(() => decodeJsonBytes(Buffer.from([0x22, 0xff, 0x22])));
});
test('valid JSON escapes are decoded before comparison', () => {
  assertTextRoundTrip('中文', decodeJsonBytes(Buffer.from('"\\u4e2d\\u6587"')));
});
test('corruption and unintended normalization fail exact comparison', () => {
  for (const actual of ['????', '\ufffd', text.normalize('NFC')]) {
    assert.throws(() => assertTextRoundTrip(text, actual));
  }
});
test('unpaired surrogates in values and keys cannot be sent', () => {
  assert.throws(() => encodeJsonBody({ content: '\ud800' }));
  assert.throws(() => encodeJsonBody({ ['\ud800']: 'value' }));
});
