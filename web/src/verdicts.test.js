import assert from 'node:assert/strict'
import { test } from 'node:test'
import { VERDICTS, hasUnreadWords, signsHeading, warningText } from './verdicts.js'

const scam = {
  level: 'danger',
  score: 96,
  reasons: [{ kind: 'clue', title: 'Asks you to pay' }, { kind: 'word', title: 'Common in scam posts' }],
  also_spotted: [{ kind: 'clue', title: 'Moves you to WhatsApp or Telegram' }],
}

test('every level has a stamp, a title and advice', () => {
  for (const level of ['low', 'caution', 'danger']) {
    assert.ok(VERDICTS[level].stamp && VERDICTS[level].title && VERDICTS[level].advice)
  }
})

test('a warning names the tricks and the score, and links the checker', () => {
  const text = warningText(scam, 'https://example.com')
  assert.match(text, /score 96 of 100/)
  assert.match(text, /It asks you to pay and moves you to WhatsApp or Telegram\./)
  assert.ok(text.endsWith('https://example.com'))
})

test('when only words raised the score, no trick is claimed', () => {
  const words = [{ kind: 'word', title: 'Common in scam posts' }, { kind: 'word', title: 'Common in scam posts' }]
  const text = warningText({ level: 'danger', score: 90, reasons: words, also_spotted: [] }, 'x')
  assert.equal(text, 'I checked a job offer with Offer check: this looks like a scam (score 90 of 100). Check yours before you pay anything: x')
  assert.match(signsHeading('danger', words), /No known trick/)
  assert.equal(signsHeading('danger', scam.reasons), VERDICTS.danger.signs)
})

test('spots words the model cannot read, but not a stray symbol', () => {
  assert.equal(hasUnreadWords('Interview Thursday को है। ₹1500 शुल्क जमा करें'), true)
  assert.equal(hasUnreadWords('మీరు ఎంపికయ్యారు, pay today'), true)
  assert.equal(hasUnreadWords('𝗣𝗮𝘆 the fee'), true)
  assert.equal(hasUnreadWords('Pay ₹1,500 – don’t wait 🎉 café'), false)
})
