import InstallButton from './InstallButton.jsx'

// The app's name on every screen. On a result it also leads back to a new check.
export default function Masthead({ onHome }) {
  const name = (
    <>
      <svg className="mark" viewBox="0 0 32 32" aria-hidden="true">
        <rect x="3" y="3" width="26" height="26" rx="5" />
        <path d="M10 16.5l4 4 8-9" />
      </svg>
      Offer check
    </>
  )
  return (
    <header className="masthead">
      {onHome ? (
        <button type="button" className="brand" onClick={onHome} aria-label="Offer check, check another message">{name}</button>
      ) : (
        <span className="brand">{name}</span>
      )}
      <InstallButton />
    </header>
  )
}
