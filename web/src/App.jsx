import { useState } from 'react'
import { checkMessage } from './checkMessage.js'
import AlreadyPaid from './components/AlreadyPaid.jsx'
import Examination from './components/Examination.jsx'
import Masthead from './components/Masthead.jsx'
import MessageForm from './components/MessageForm.jsx'
import TrackRecord from './components/TrackRecord.jsx'
import { changeScreen, prefersReducedMotion, wait } from './motion.js'
import { OFFLINE_PROBLEM } from './serverNotice.js'
import { sharedText } from './sharedText.js'
import { useServer } from './useServer.js'

const READ_MS = 1100 // the scan always gets this long, so a fast answer still reads as "read"

function firstText() {
  const text = sharedText(window.location)
  // Clear a shared message from the address, so reopening the app starts fresh.
  if (window.location.search || window.location.hash) history.replaceState(null, '', '/')
  return text
}

export default function App() {
  const [text, setText] = useState(firstText)
  const [stage, setStage] = useState('writing') // writing, checking or result
  const [verdict, setVerdict] = useState(null)
  const [problem, setProblem] = useState('')
  const [returning, setReturning] = useState(false)
  const server = useServer()

  function show(next) {
    setStage(next)
    window.scrollTo({ top: 0, behavior: 'instant' })
  }

  async function check() {
    if (!navigator.onLine) {
      setProblem(OFFLINE_PROBLEM)
      return
    }
    setProblem('')
    setReturning(true)
    const answer = checkMessage(text).then(
      (value) => ({ value }),
      (error) => ({ error }),
    )
    await changeScreen(() => show('checking'))
    const [{ value, error }] = await Promise.all([answer, wait(prefersReducedMotion() ? 0 : READ_MS)])
    await changeScreen(() => {
      if (error) {
        setProblem(error.message)
        show('writing')
      } else {
        setVerdict(value)
        show('result')
      }
    })
  }

  function goBack(nextText) {
    changeScreen(() => {
      setText(nextText)
      setVerdict(null)
      show('writing')
    })
  }

  return (
    <>
      <Masthead onHome={stage === 'result' ? () => goBack('') : null} />
      <main>
        {stage === 'writing' ? (
          <>
            <MessageForm
              text={text}
              onText={(value) => { setText(value); setProblem('') }}
              onCheck={check}
              problem={problem}
              takeFocus={returning}
              server={server}
            />
            <TrackRecord />
          </>
        ) : (
          <Examination
            text={text}
            verdict={verdict}
            waking={server.state === 'waking'}
            onRestart={() => goBack('')}
            onEdit={() => goBack(text)}
          />
        )}
        {stage !== 'checking' && <AlreadyPaid />}
      </main>
    </>
  )
}
