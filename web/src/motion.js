import { flushSync } from 'react-dom'

export const prefersReducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

export const wait = (ms) => new Promise((done) => setTimeout(done, ms))

// Swap one screen for the next with a short cross-fade, where the browser has
// view transitions. Others simply switch.
export async function changeScreen(update) {
  if (!document.startViewTransition || prefersReducedMotion()) {
    flushSync(update)
    return
  }
  const transition = document.startViewTransition(() => flushSync(update))
  transition.ready.catch(() => {}) // a skipped animation rejects this; the page still changes
  try {
    await transition.finished
  } catch {
    // The browser skipped the animation, for example in a hidden tab. The page did change.
  }
}
