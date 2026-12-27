// The words for each verdict, kept apart from React so they can be tested.
export const VERDICTS = {
  danger: {
    title: 'This looks like a scam',
    stamp: 'Likely scam',
    signs: 'What gave it away',
    advice: 'Do not pay. Do not send ID, bank details or an OTP. A real employer never charges you for a job.',
  },
  caution: {
    title: 'Be careful with this one',
    stamp: 'Check first',
    signs: 'What worried us',
    advice: 'Find the company’s website yourself, not through a link in the message. Call them and ask if this offer is real.',
  },
  low: {
    title: 'No strong signs of a scam',
    stamp: 'No strong signs',
    signs: 'Worth a second look',
    advice: 'That is not proof it is real. Confirm the offer on the company’s own website before you share documents, and never pay to get a job.',
  },
}

// What "Warn a friend" sends. It names the signs, never the message itself,
// because the message can hold the friend's or your own private details.
export function warningText(verdict, link) {
  const { title } = VERDICTS[verdict.level]
  const signs = verdict.level === 'low' ? [] : verdict.reasons.map((reason) => reason.title.toLowerCase())
  const found = signs.length ? ` It ${new Intl.ListFormat('en-IN').format(signs)}.` : ''
  return `I checked a job offer with Offer check: ${title.toLowerCase()} (score ${verdict.score} of 100).${found} Check yours before you pay anything: ${link}`
}

// True when a message has words the model cannot read, such as Hindi or Telugu,
// or the styled letters (𝗣𝗮𝘆) that some scams use. One odd symbol does not count.
export function hasUnreadWords(text) {
  const letters = text.match(/(?!\p{Script=Latin})\p{L}/gu)
  return (letters?.length ?? 0) >= 3
}
