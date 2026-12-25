import { useEffect, useState } from 'react'
import { serverNotice } from '../serverNotice.js'

// A line about the server when it is slow, asleep or out of reach.
export default function ServerNotice({ state, since }) {
  const notice = serverNotice(state)
  const [seconds, setSeconds] = useState(0)

  useEffect(() => {
    if (!notice?.counting) return
    const tick = () => setSeconds(Math.round((Date.now() - since) / 1000))
    tick()
    const timer = setInterval(tick, 1000)
    return () => clearInterval(timer)
  }, [notice?.counting, since])

  return (
    <div className="server" role="status">
      {notice && (
        <p data-state={state}>
          {notice.counting && <span className="pulse" aria-hidden="true" />}
          <strong>{notice.title}</strong>
          {/* Read out once, not every second. */}
          {notice.counting && <span className="seconds" aria-hidden="true">{seconds} s</span>}
          <span className="detail">{notice.detail}</span>
        </p>
      )}
    </div>
  )
}
