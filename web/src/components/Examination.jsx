import { useEffect, useRef, useState } from 'react'
import { highlight } from '../highlight.js'
import { VERDICTS, hasUnreadWords, signsHeading, warningText } from '../verdicts.js'
import Stamp, { InkFilter } from './Stamp.jsx'

const SLOW_MS = 4000
const list = new Intl.ListFormat('en-IN')

// Shows the message while it is being read (`verdict` is null) and after, so
// the sheet stays in place when the stamp lands and the evidence is marked.
export default function Examination({ text, verdict, waking, onEdit, onRestart }) {
  const [active, setActive] = useState(null)
  const [slow, setSlow] = useState(false)
  const [shared, setShared] = useState('')
  const heading = useRef(null)

  // The button that was pressed is gone, so move focus to the heading, once for
  // "Reading the message" and again for the verdict. A screen reader reads both out.
  useEffect(() => {
    heading.current.focus({ preventScroll: true })
  }, [verdict])

  useEffect(() => {
    if (verdict) return
    const timer = setTimeout(() => setSlow(true), SLOW_MS)
    return () => clearTimeout(timer)
  }, [verdict])

  const words = verdict && VERDICTS[verdict.level]
  const isLow = verdict?.level === 'low'
  let signs = []
  if (verdict) signs = isLow ? verdict.also_spotted : [...verdict.reasons, ...verdict.also_spotted]
  const point = (number) => ({
    className: active === number ? 'active' : undefined,
    onPointerEnter: () => setActive(number),
    onPointerLeave: () => setActive(null),
  })

  async function warn() {
    const message = warningText(verdict, window.location.origin)
    try {
      if (navigator.share) {
        await navigator.share({ text: message })
      } else {
        await navigator.clipboard.writeText(message)
        setShared('Copied. Paste it in your chat.')
      }
    } catch {
      // Closing the share sheet is not a problem worth reporting.
    }
  }

  return (
    <section className="exam" data-level={verdict?.level} aria-labelledby="verdict">
      <InkFilter />
      {/* The key makes the verdict a new heading, because focusing the same one twice says nothing. */}
      <h1 key={verdict ? 'verdict' : 'reading'} id="verdict" ref={heading} tabIndex={-1} aria-describedby={verdict ? undefined : 'waiting'}>
        {verdict ? words.title : 'Reading the message'}
      </h1>
      {verdict && <p className="visually-hidden">Scam score <strong>{verdict.score}</strong> of 100</p>}

      {!verdict && (
        <div id="waiting" className="waiting" role="status">
          {waking && <p>Waking the free server up first. After a quiet spell this takes about a minute.</p>}
          {slow && !waking && <p>This is taking longer than usual. The server may be waking up, which can take a minute.</p>}
        </div>
      )}

      <div className={verdict ? 'sheet letter' : 'sheet letter scanning'}>
        {verdict && <Stamp level={verdict.level} label={words.stamp} score={verdict.score} />}
        {/* Chrome's Translate swaps the words behind React's back, which can crash the page.
            The marks only fit the original words anyway. */}
        <p translate="no">
          {highlight(text, signs.map((sign) => sign.quote)).map((piece, i) =>
            piece.number ? (
              <mark key={i} style={{ '--order': piece.number }} {...point(piece.number)}>
                {piece.text}
                <sup><span className="visually-hidden"> (sign </span>{piece.number}<span className="visually-hidden">) </span></sup>
              </mark>
            ) : (
              piece.text
            ),
          )}
        </p>
      </div>

      {verdict && (
        <div className="findings">
          <p className="advice">{words.advice}</p>
          {signs.length > 0 && (
            <>
              <h2>{signsHeading(verdict.level, signs)}</h2>
              <ol>
                {signs.map((sign, i) => (
                  <li key={sign.title + sign.quote} {...point(i + 1)}>
                    <SignText sign={sign} />
                  </li>
                ))}
              </ol>
            </>
          )}
          {isLow && hasUnreadWords(text) && (
            <>
              <h2>Not fully checked</h2>
              <p>Part of this message is not in plain English letters, so the checker could not read it. It may still ask you to pay.</p>
            </>
          )}
          {isLow && !hasUnreadWords(text) && (
            <>
              <h2>None of these showed up</h2>
              <ul className="absent">
                {verdict.not_found.map((title) => <li key={title}>{title}</li>)}
              </ul>
              {verdict.reasons.length > 0 && (
                <p className="small">
                  Words that lowered the score: {list.format(verdict.reasons.map((r) => r.quote ?? r.title))}.
                </p>
              )}
            </>
          )}
          <div className="next">
            <button type="button" className="cta" onClick={onRestart}>Check another</button>
            {!isLow && <button type="button" className="ghost" onClick={warn}>Warn a friend</button>}
            <button type="button" className="ghost" onClick={onEdit}>Edit this message</button>
          </div>
          <div role="status">{shared && <p className="small">{shared}</p>}</div>
          <p className="caveat small">The score is not a probability. A program made it, and it can be wrong.</p>
        </div>
      )}
    </section>
  )
}

// A clue leads with what it means. A single word leads with the word itself.
function SignText({ sign: { kind, title, quote } }) {
  if (!quote) return title
  return kind === 'word' ? <><q>{quote}</q><small>{title}</small></> : <>{title}<small><q>{quote}</q></small></>
}
