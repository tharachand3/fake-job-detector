import assert from 'node:assert/strict'
import { test } from 'node:test'
import { VERDICTS, hasUnreadWords, warningText } from './verdicts.js'

const scam = {
  level: 'danger',
  score: 96,
  reasons: [{ title: 'Asks you to pay' }, { title: 'Moves you to WhatsApp or Telegram' }],
}

test('every level has a stamp, a title and advice', () => {
  for (const level of ['low', 'caution', 'danger']) {
    assert.ok(VERDICTS[level].stamp && VERDICTS[level].title && VERDICTS[level].advice)
  }
})

test('a warning names the signs and the score, and links the checker', () => {
  const text = warningText(scam, 'https://example.com')
  assert.match(text, /score 96 of 100/)
  assert.match(text, /asks you to pay and moves you to whatsapp or telegram/)
  assert.ok(text.endsWith('https://example.com'))
})

test('a clean result lists no warning signs', () => {
  const text = warningText({ level: 'low', score: 8, reasons: [{ title: 'Mentions an interview' }] }, 'x')
  assert.doesNotMatch(text, /interview/)
})

test('spots words the model cannot read, but not a stray symbol', () => {
  assert.equal(hasUnreadWords('Interview Thursday को है। ₹1500 शुल्क जमा करें'), true)
  assert.equal(hasUnreadWords('మీరు ఎంపికయ్యారు, pay today'), true)
  assert.equal(hasUnreadWords('𝗣𝗮𝘆 the fee'), true)
  assert.equal(hasUnreadWords('Pay ₹1,500 – don’t wait 🎉 café'), false)
})
