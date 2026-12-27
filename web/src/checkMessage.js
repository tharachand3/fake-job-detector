import { OFFLINE_PROBLEM } from './serverNotice.js'

// Leave VITE_API_URL empty when the API serves this page.
export const API = import.meta.env?.VITE_API_URL ?? ''
const GIVE_UP_MS = 90_000
export const MAX_LENGTH = 20_000 // the same limit as in api/main.py

export async function checkMessage(text) {
  // The box stops typing at the limit, but Paste, Share and the extension can go past it.
  if (text.length > MAX_LENGTH) {
    throw new Error('This is too long to check. Keep only the part about the job, up to 20,000 characters.')
  }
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
    throw new Error('The checker reads only English, and there is too little of it here. Never pay to get a job, and call the company on a number from its own website.')
  }
  if (!response.ok) throw new Error('The checker is not working right now. Try again in a minute.')
  return response.json()
}
