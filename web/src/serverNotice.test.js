import assert from 'node:assert/strict'
import { test } from 'node:test'
import { serverNotice } from './serverNotice.js'

test('says nothing while the server answers quickly', () => {
  assert.equal(serverNotice('checking'), null)
  assert.equal(serverNotice('ready'), null)
})

test('counts the seconds while the free server wakes up', () => {
  const notice = serverNotice('waking')
  assert.equal(notice.counting, true)
  assert.match(notice.detail, /about a minute/)
})

test('explains being offline without a timer', () => {
  assert.equal(serverNotice('offline').counting, false)
})
