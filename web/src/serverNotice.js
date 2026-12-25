// What to tell the visitor about the server, kept apart from React so it can be tested.
// `state` is one of: checking, waking, ready, offline, down.
export function serverNotice(state) {
  switch (state) {
    case 'waking':
      return {
        title: 'Waking the checker up',
        detail: 'The free server sleeps when idle and takes about a minute to start. Paste your message meanwhile.',
        counting: true,
      }
    case 'offline':
      return {
        title: 'You’re offline',
        detail: 'Paste the message now, and check it once your phone is back online.',
        counting: false,
      }
    case 'down':
      return {
        title: 'The checker isn’t answering',
        detail: 'Try again in a few minutes.',
        counting: false,
      }
    default:
      return null // checking for the first second and a half, or ready: say nothing
  }
}

export const OFFLINE_PROBLEM = 'You’re offline. Check the message once your phone is back online.'
