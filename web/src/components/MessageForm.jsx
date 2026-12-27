import { useEffect, useRef, useState } from 'react'
import { MAX_LENGTH } from '../checkMessage.js'
import { OFFLINE_PROBLEM } from '../serverNotice.js'
import ServerNotice from './ServerNotice.jsx'

const EXAMPLES = [
  {
    name: 'Fake example',
    text: `Congratulations! You are directly selected for the Web Development Internship, no interview needed.

To block your seat, pay a refundable registration fee of Rs 999 within 24 hours. Only 5 seats left.

Contact HR on Telegram for payment details.`,
  },
  {
    name: 'Real example',
    text: `Hi, thank you for applying for the Backend Intern role.

We would like to schedule a 45 minute technical interview with our engineering team this Thursday at 4 pm. Please confirm if this works for you, and carry two copies of your resume to our Hyderabad office.`,
  },
]
const canPaste = () => typeof navigator !== 'undefined' && Boolean(navigator.clipboard?.readText)

export default function MessageForm({ text, onText, onCheck, problem, takeFocus, server }) {
  const [hint, setHint] = useState('')
  const box = useRef(null)
  const go = useRef(null)
  // "You're offline" is only true while it lasts, so it goes away by itself.
  const error = hint || (problem === OFFLINE_PROBLEM && server.state !== 'offline' ? '' : problem)

  // After a result or an error, put keyboard users back where they were.
  useEffect(() => {
    if (takeFocus) box.current.focus({ preventScroll: true })
  }, [takeFocus])

  function change(value) {
    setHint('')
    onText(value)
  }

  // The example buttons disappear once there is text, so focus moves on to Check.
  function tryExample(value) {
    change(value)
    go.current.focus({ preventScroll: true })
  }

  async function paste() {
    try {
      const copied = await navigator.clipboard.readText()
      if (copied.trim()) change(copied)
      else setHint('Your clipboard is empty. Copy the message first, then tap Paste.')
    } catch {
      setHint('Your phone did not let the page read the clipboard. Long-press the box and choose Paste.')
    }
  }

  function submit(event) {
    event.preventDefault()
    if (text.trim().length < 20) {
      setHint('Paste the whole message first. It needs at least 20 characters.')
      box.current.focus()
      return
    }
    onCheck()
  }

  return (
    <form className="intake" onSubmit={submit} noValidate>
      <h1 className="headline">
        <span>Before you pay,</span> <span>paste it here.</span>
      </h1>
      <p className="lede">
        Fake internships and jobs follow the same few tricks. Paste the mail or WhatsApp message and see which ones it uses. It reads English only.
      </p>

      <div className="sheet">
        <label htmlFor="message" className="visually-hidden">The job mail or WhatsApp message</label>
        <textarea
          id="message"
          ref={box}
          value={text}
          maxLength={MAX_LENGTH}
          onChange={(e) => change(e.target.value)}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? 'error privacy' : 'privacy'}
          placeholder="Paste the whole message, with the sender’s number, email and links"
        />
        <div className="sheet-tools">
          {canPaste() && <button type="button" className="chip strong" onClick={paste}>Paste</button>}
          {text && <button type="button" className="chip" onClick={() => { change(''); box.current.focus() }}>Clear</button>}
          {!text && EXAMPLES.map((example) => (
            <button type="button" className="chip" key={example.name} onClick={() => tryExample(example.text)}>{example.name}</button>
          ))}
        </div>
      </div>

      {/* Notices sit with the button, so they stay in view while it does. */}
      <div className="dock">
        {error && <p id="error" className="error" role="alert">{error}</p>}
        {/* The error already says "offline", so the notice does not repeat it. */}
        <ServerNotice state={error === OFFLINE_PROBLEM ? 'ready' : server.state} since={server.since} />
        <button type="submit" className="cta" ref={go}>Check this message</button>
        <p id="privacy">Checked, then forgotten. Nothing is saved.</p>
      </div>
    </form>
  )
}
