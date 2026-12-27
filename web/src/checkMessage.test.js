import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'
import { MAX_LENGTH, checkMessage } from './checkMessage.js'

// A stand-in for the network and the phone, so that no server is needed.
const realFetch = globalThis.fetch
let sent
function serverAnswers(status, body = {}) {
  sent = 0
  globalThis.fetch = async () => { sent++; return { status, ok: status < 400, json: async () => body } }
}
Object.defineProperty(globalThis, 'navigator', { value: { onLine: true }, configurable: true })
afterEach(() => { globalThis.fetch = realFetch })

test('gives back the verdict', async () => {
  serverAnswers(200, { score: 96 })
  assert.deepEqual(await checkMessage('Pay Rs 999 to block your seat'), { score: 96 })
})

test('says a message is too long, and does not send it', async () => {
  serverAnswers(422)
  await assert.rejects(checkMessage('a'.repeat(MAX_LENGTH + 1)), /too long/)
  assert.equal(sent, 0)
})

test('says that it reads only English when the server cannot judge a message', async () => {
  serverAnswers(422)
  await assert.rejects(checkMessage('आपको नौकरी मिल गई है'), /reads only English/)
})

test('says the checker is not working when the server fails', async () => {
  serverAnswers(502)
  await assert.rejects(checkMessage('Pay Rs 999 to block your seat'), /not working right now/)
})
