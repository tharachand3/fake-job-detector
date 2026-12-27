// Runs the real sw/sw.js with a pretend phone storage and network.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'

const template = readFileSync(new URL('../sw/sw.js', import.meta.url), 'utf8')
const SITE = 'https://app.test'

function phone(version, files) {
  const store = new Map() // cache name -> Map of path -> content
  const pathOf = (request) => new URL(request.url ?? request, SITE).pathname
  const network = { files, online: true }
  const get = async (request) => {
    const path = pathOf(request)
    if (!network.online || !(path in network.files)) throw new TypeError('Failed to fetch')
    return { ok: true, body: network.files[path], text: async () => network.files[path], clone() { return this } }
  }
  const open = async (name) => {
    if (!store.has(name)) store.set(name, new Map())
    const saved = store.get(name)
    return {
      match: async (request) => saved.get(pathOf(request)),
      put: async (request, response) => { saved.set(pathOf(request), response) },
      addAll: async (paths) => {
        const all = await Promise.all(paths.map(get))
        paths.forEach((path, i) => saved.set(path, all[i]))
      },
    }
  }
  const listeners = {}
  const self = { addEventListener: (type, run) => { listeners[type] = run }, skipWaiting() {}, clients: { claim() {} } }
  const caches = {
    open,
    delete: async (name) => store.delete(name),
    // Like a browser: the server says "Vary: Origin", so a page's own script request
    // does not match a saved copy unless told to ignore that.
    match: async (request, options) =>
      request.mode === 'cors' && !options?.ignoreVary ? undefined : [...store.values()].map((saved) => saved.get(pathOf(request))).find(Boolean),
  }
  const source = template.replace('__VERSION__', JSON.stringify(version)).replace('__APP_FILES__', JSON.stringify([`/assets/app-${version}.js`]))
  new Function('self', 'caches', 'fetch', 'location', source)(self, caches, get, { origin: SITE })

  const waits = []
  const event = (extra) => ({ waitUntil: (p) => waits.push(p), ...extra })
  return {
    network,
    saved: () => [...store.keys()],
    async install() { listeners.install(event({})); await Promise.all(waits) },
    // What the page gets, or undefined when the worker leaves it to the network.
    async open(path, mode = 'navigate') {
      let answer
      listeners.fetch(event({ request: { url: SITE + path, method: 'GET', mode }, respondWith: (p) => { answer = p } }))
      const response = await answer
      await Promise.all(waits)
      return response?.body
    },
  }
}

const page = (n) => `<p>page ${n}</p><script src="/assets/app-${n}.js"></script>`
const release = (n) => ({ '/': page(n), [`/assets/app-${n}.js`]: `script ${n}` })

test('the two gaps that the build fills in are there once each', () => {
  for (const gap of ['__VERSION__', '__APP_FILES__']) assert.equal(template.split(gap).length, 2)
})

test('the saved page opens offline, also with a shared message', async () => {
  const app = phone('1', release(1))
  await app.install()
  app.network.online = false
  assert.equal(await app.open('/'), page(1))
  assert.equal(await app.open('/?text=Pay%20Rs%20999'), page(1))
  assert.equal(await app.open('/assets/app-1.js', 'cors'), 'script 1')
})

test('a new release never replaces the saved page without its scripts', async () => {
  const app = phone('1', release(1))
  await app.install()
  app.network.files = release(2)
  await app.open('/') // online once, before the new worker is installed
  app.network.online = false
  assert.equal(await app.open('/'), page(1))
})

test('a page from the old server is not saved with the new scripts', async () => {
  const app = phone('2', { ...release(2), '/': page(1) })
  await assert.rejects(app.install(), /two versions/)
  assert.deepEqual(app.saved(), [])
})

test('other pages and checks go to the server', async () => {
  const app = phone('1', release(1))
  await app.install()
  assert.equal(await app.open('/docs'), undefined)
  assert.equal(await app.open('/api/health', 'cors'), undefined)
})
