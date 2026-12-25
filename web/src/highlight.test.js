import assert from 'node:assert/strict'
import { test } from 'node:test'
import { highlight } from './highlight.js'

const marked = (pieces) => pieces.filter((p) => p.number).map((p) => [p.number, p.text])
const joined = (pieces) => pieces.map((p) => p.text).join('')

test('marks each quote with its number, ignoring case', () => {
  const text = 'Pay the Registration Fee on Telegram.'
  const pieces = highlight(text, ['telegram', 'registration fee'])
  assert.deepEqual(marked(pieces), [[2, 'Registration Fee'], [1, 'Telegram']])
  assert.equal(joined(pieces), text)
})

test('marks whole words only', () => {
  assert.deepEqual(marked(highlight('Fast internet for the intern', ['intern'])), [[1, 'intern']])
  assert.deepEqual(marked(highlight('Fast internet', ['intern'])), [])
})

test('skips quotes that are empty, missing or overlap an earlier mark', () => {
  const pieces = highlight('Pay the registration fee', [null, 'registration fee', 'fee', 'laptop'])
  assert.deepEqual(marked(pieces), [[2, 'registration fee']])
})
