// Logo MedMind IA : un petit moniteur de rythme cardiaque dont la courbe dessine un « M ».
// animated : la courbe se redessine en boucle et les voyants clignotent (écran de connexion).
export function LogoMark({ size = 32, animated = false }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" role="img" aria-label="MedMind IA">
      <rect width="48" height="48" rx="12" fill="#0e7c7b" />
      <rect x="7" y="9" width="34" height="27" rx="5" fill="#ffffff" />
      <rect x="10.5" y="12.5" width="27" height="15" rx="2.5" fill="#0b5857" />
      <polyline points="12.5,20.5 17,20.5 19.5,15 23,26 26.5,15 29,20.5 35.5,20.5" fill="none"
                stroke="#ffffff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"
                pathLength="100" className={animated ? 'logo-ecg' : undefined} />
      <circle cx="13.5" cy="32" r="1.6" fill="#0e7c7b" className={animated ? 'logo-led' : undefined} />
      <circle cx="18.5" cy="32" r="1.6" fill="#0e7c7b" className={animated ? 'logo-led logo-led-2' : undefined} />
      <rect x="26" y="30.6" width="11" height="2.8" rx="1.4" fill="#bfd9d7" />
      <rect x="19" y="36" width="10" height="3.5" rx="1" fill="#ffffff" />
      <rect x="15" y="39.5" width="18" height="2.5" rx="1.25" fill="#ffffff" />
    </svg>
  )
}

export function Wordmark({ size = 30 }) {
  return (
    <span className="wordmark">
      <LogoMark size={size} />
      <span>MedMind <b>IA</b></span>
    </span>
  )
}
