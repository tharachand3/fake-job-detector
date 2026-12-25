import { useEffect } from 'react'
import { prefersReducedMotion } from '../motion.js'

const LANDS_MS = 420 // when the stamp meets the paper, see @keyframes stamp in index.css

// The verdict, inked like an office rubber stamp. Rubber stamps are cut in
// capitals, so this is the one place the page uses them.
export default function Stamp({ level, label, score }) {
  const word = label.toUpperCase()
  const size = Math.min(34, Math.round(400 / word.length)) // long words get smaller type, to fit the frame
  useEffect(() => {
    if (prefersReducedMotion()) return
    // A short buzz on phones as the stamp lands. Browsers without it skip it.
    const timer = setTimeout(() => navigator.vibrate?.(level === 'low' ? 12 : [18, 40, 28]), LANDS_MS)
    return () => clearTimeout(timer)
  }, [level])

  return (
    <div className="stamp" data-level={level} aria-hidden="true">
      <svg viewBox="0 0 240 132" role="presentation">
        <rect className="stamp-edge" x="6" y="6" width="228" height="120" rx="14" />
        <rect className="stamp-edge thin" x="15" y="15" width="210" height="102" rx="8" />
        <text className="stamp-word" x="120" y="64" textAnchor="middle" fontSize={size}>{word}</text>
        <text className="stamp-score" x="120" y="100" textAnchor="middle">SCORE {score} / 100</text>
      </svg>
    </div>
  )
}

// Ink never prints evenly. This filter breaks the stamp's edges and leaves
// small gaps where the rubber missed the paper. Drawn once for the page.
export function InkFilter() {
  return (
    <svg width="0" height="0" style={{ position: 'absolute' }} aria-hidden="true" focusable="false">
      <filter id="ink" x="-5%" y="-5%" width="110%" height="110%">
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7" result="grain" />
        <feColorMatrix in="grain" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.2 2.05" result="gaps" />
        <feComposite in="SourceGraphic" in2="gaps" operator="in" result="speckled" />
        <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="3" result="warp" />
        <feDisplacementMap in="speckled" in2="warp" scale="3.5" />
      </filter>
    </svg>
  )
}
