import { useEffect, useState } from 'react'

// Chrome on Android fires "beforeinstallprompt" when the page can be installed:
// it has a manifest, icons and a service worker, and is served over HTTPS.
// Saving the event lets a button of ours open Chrome's own install dialog.
export default function InstallButton() {
  const [offer, setOffer] = useState(null)

  useEffect(() => {
    const keep = (event) => {
      event.preventDefault()
      setOffer(event)
    }
    const done = () => setOffer(null)
    window.addEventListener('beforeinstallprompt', keep)
    window.addEventListener('appinstalled', done)
    return () => {
      window.removeEventListener('beforeinstallprompt', keep)
      window.removeEventListener('appinstalled', done)
    }
  }, [])

  if (!offer) return null
  async function install() {
    await offer.prompt()
    setOffer(null) // Chrome lets a saved offer be used once
  }
  return <button type="button" className="chip install" onClick={install}>Install app</button>
}
