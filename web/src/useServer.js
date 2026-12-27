import { useEffect, useState } from 'react'
import { API } from './checkMessage.js'

const QUIET_MS = 1500 // an awake server answers well within this
const GIVE_UP_MS = 90_000 // a sleeping free server takes up to a minute to start
const RETRY_MS = 5000
const SLOW_RETRY_MS = 30_000 // once it looks down, ask less often
const DOWN_AFTER_MS = 3 * 60_000
const SLEEPS_AFTER_MS = 10 * 60_000 // the free plan sleeps after 15 idle minutes

// The installed app opens from the phone's saved copy, even when the server is
// asleep. So the app asks the server how it is as soon as it opens, which also
// wakes it up while the visitor pastes a message.
// Returns { state, since }: state is checking, waking, ready, offline or down,
// and since is when that state began.
export function useServer() {
  // Always starts as "checking", even offline: a screen reader only reads out a
  // notice that appears after the page is drawn, and ping() sets offline at once.
  const [status, setStatus] = useState(() => ({ state: 'checking', since: Date.now() }))

  useEffect(() => {
    let stopped = false
    let retry
    let lastReady = 0
    const set = (state) => setStatus((now) => (now.state === state ? now : { state, since: Date.now() }))

    async function ping(startedAt = Date.now()) {
      clearTimeout(retry)
      if (!navigator.onLine) return set('offline')
      const looksDown = () => Date.now() - startedAt > DOWN_AFTER_MS
      const slow = setTimeout(() => { if (!looksDown()) set('waking') }, QUIET_MS)
      try {
        const response = await fetch(`${API}/api/health`, { cache: 'no-store', signal: AbortSignal.timeout(GIVE_UP_MS) })
        if (!response.ok) throw new Error(response.status)
        lastReady = Date.now()
        if (!stopped) set('ready')
      } catch {
        if (stopped) return
        if (!navigator.onLine) return set('offline')
        if (looksDown()) set('down')
        // Keep asking, also when it looks down, so the notice goes away once it is back.
        retry = setTimeout(() => ping(startedAt), looksDown() ? SLOW_RETRY_MS : RETRY_MS)
      } finally {
        clearTimeout(slow)
      }
    }

    // Coming back to the app after a while: the server may have gone to sleep.
    function returned() {
      if (document.visibilityState === 'visible' && Date.now() - lastReady > SLEEPS_AFTER_MS) ping()
    }
    const online = () => ping()
    const offline = () => set('offline')

    ping()
    window.addEventListener('online', online)
    window.addEventListener('offline', offline)
    document.addEventListener('visibilitychange', returned)
    return () => {
      stopped = true
      clearTimeout(retry)
      window.removeEventListener('online', online)
      window.removeEventListener('offline', offline)
      document.removeEventListener('visibilitychange', returned)
    }
  }, [])

  return status
}
