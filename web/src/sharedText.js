// A message can reach the page in two ways:
// - the Chrome extension opens it with the selected text after "#text="
//   (browsers never send the part after "#" to a server);
// - on a phone, Share > Offer check opens "/?title=…&text=…&url=…", because
//   manifest.webmanifest lists the app as a place to share text to.
export function sharedText({ search = '', hash = '' }) {
  const fromExtension = new URLSearchParams(hash.slice(1)).get('text')
  if (fromExtension) return fromExtension

  const shared = new URLSearchParams(search)
  let parts = []
  for (const name of ['title', 'text', 'url']) {
    const part = shared.get(name)?.trim()
    if (!part || parts.some((kept) => kept.includes(part))) continue
    // Some apps repeat the title inside the text. Keep the longer one only.
    parts = [...parts.filter((kept) => !part.includes(kept)), part]
  }
  return parts.join('\n\n')
}
