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
  event.waitUntil(saveAll())
  self.skipWaiting()
})

async function saveAll() {
  const cache = await caches.open(CACHE)
  await cache.addAll(['/', ...APP_FILES])
  // For some seconds after a release the old server can still answer. A page from the
  // old one does not fit the new files, so save nothing, and the browser tries again
  // on the next visit.
  const page = await (await cache.match('/')).text()
  const needed = page.match(/\/assets\/[^"]+/g) ?? []
  if (needed.some((name) => !APP_FILES.includes(name))) {
    await caches.delete(CACHE)
    throw new Error('The page and its files are from two versions')
  }
}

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
  // page at once. A new page is never saved here on its own. It asks for new
  // scripts, so it may only arrive together with them, in the install step above.
  if (request.mode === 'navigate') {
    if (url.pathname !== '/') return // other pages, such as /docs, come from the server
    event.respondWith(
      caches.open(CACHE).then((cache) => cache.match('/')).then((saved) => saved ?? fetch('/')),
    )
    return
  }

  // Everything else (scripts, styles, fonts, icons): saved copy first. The page asks for
  // these with an Origin header, and the server says its answers can differ by Origin.
  // Without ignoreVary the browser therefore never finds the saved copy.
  event.respondWith(caches.match(request, { ignoreVary: true }).then((saved) => saved ?? fetch(request)))
})
