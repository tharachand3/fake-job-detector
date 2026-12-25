import assert from 'node:assert/strict'
import { test } from 'node:test'
import { sharedText } from './sharedText.js'

test('reads text that the Chrome extension put after #text=', () => {
  assert.equal(sharedText({ hash: '#text=Pay%20Rs%20999' }), 'Pay Rs 999')
})

test('reads a message shared from another app on the phone', () => {
  const search = '?text=' + encodeURIComponent('Pay Rs 999 to block your seat')
  assert.equal(sharedText({ search }), 'Pay Rs 999 to block your seat')
})

test('joins the title, text and link of a share, keeping repeats once', () => {
  const search = '?title=Offer&text=Offer%20letter%20attached&url=https%3A%2F%2Fexample.com'
  assert.equal(sharedText({ search }), 'Offer letter attached\n\nhttps://example.com')
})

test('gives nothing when the app was opened plainly', () => {
  assert.equal(sharedText({ search: '?source=app', hash: '' }), '')
})
