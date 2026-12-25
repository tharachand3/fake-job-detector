// Split `text` into plain and marked pieces. `quotes[i]` is the evidence for
// reason i+1; a quote that is empty or not found word for word is skipped.
export function highlight(text, quotes) {
  const lower = text.toLowerCase()
  const marks = []
  quotes.forEach((quote, i) => {
    if (!quote) return
    const start = findPhrase(lower, quote.toLowerCase())
    if (start < 0) return
    const end = start + quote.length
    const overlaps = marks.some((m) => start < m.end && end > m.start)
    if (!overlaps) marks.push({ start, end, number: i + 1 })
  })
  marks.sort((a, b) => a.start - b.start)

  const pieces = []
  let at = 0
  for (const { start, end, number } of marks) {
    if (start > at) pieces.push({ text: text.slice(at, start) })
    pieces.push({ text: text.slice(start, end), number })
    at = end
  }
  if (at < text.length) pieces.push({ text: text.slice(at) })
  return pieces
}

// Whole words only, so "intern" is not marked inside "internet".
function findPhrase(text, phrase) {
  const isLetter = (c) => c !== undefined && /[a-z]/.test(c)
  let at = text.indexOf(phrase)
  while (at >= 0) {
    const cutsBefore = isLetter(phrase[0]) && isLetter(text[at - 1])
    const cutsAfter = isLetter(phrase.at(-1)) && isLetter(text[at + phrase.length])
    if (!cutsBefore && !cutsAfter) return at
    at = text.indexOf(phrase, at + 1)
  }
  return -1
}
