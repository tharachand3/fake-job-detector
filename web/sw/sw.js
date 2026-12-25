// The service worker: a small script the browser keeps between visits. It sits
// between the page and the network, so the app can open with no connection and
// without waiting for the free server to wake up.
//
// vite.config.js copies this file into the build and fills in the two values
// below, because the built file names change with every build.
const VERSION = __VERSION__
const APP_FILES = __APP_FILES__
const CACHE = `app-${VERSION}`

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(['/', ...APP_FILES])))
  self.skipWaiting()
})

// Delete the files of older versions once this one takes over.
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((names) => Promise.all(names.filter((name) => name !== CACHE).map((name) => caches.delete(name))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)
  // Checks always go to the server: an old answer to a new message is no answer.
  if (request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return

  // Opening the app, also with a shared message in the address: show the saved
  // page at once, and fetch a fresh copy for next time.
  if (request.mode === 'navigate') {
    event.respondWith(
      caches.open(CACHE).then(async (cache) => {
        const saved = await cache.match('/')
        const fresh = fetch('/').then((response) => {
          if (response.ok) cache.put('/', response.clone())
          return response
        })
        if (saved) {
          event.waitUntil(fresh.catch(() => {}))
          return saved
        }
        return fresh
      }),
    )
    return
  }

  // Everything else (scripts, styles, fonts, icons): saved copy first.
  event.respondWith(caches.match(request).then((saved) => saved ?? fetch(request)))
})
