import { OFFLINE_PROBLEM } from './serverNotice.js'

// Leave VITE_API_URL empty when the API serves this page.
export const API = import.meta.env.VITE_API_URL ?? ''
const GIVE_UP_MS = 90_000

export async function checkMessage(text) {
  if (!navigator.onLine) throw new Error(OFFLINE_PROBLEM)
  let response
  try {
    response = await fetch(`${API}/api/check`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
      signal: AbortSignal.timeout(GIVE_UP_MS),
    })
  } catch {
    throw new Error(navigator.onLine ? 'Could not reach the checker. Check your connection and try again.' : OFFLINE_PROBLEM)
  }
  if (response.status === 422) {
    throw new Error('There is not enough English text to judge. Paste the whole message.')
  }
  if (!response.ok) throw new Error('The checker is not working right now. Try again in a minute.')
  return response.json()
}
