import { useEffect, useState } from 'react'

const STEPS = [
  'Analyse de ta question…',
  'Recherche dans les sources médicales…',
  'Vérification des informations…',
  'Rédaction de la réponse…',
]

export default function Thinking() {
  const [i, setI] = useState(0)
  useEffect(() => {
    const t = setInterval(() => setI((v) => Math.min(v + 1, STEPS.length - 1)), 2200)
    return () => clearInterval(t)
  }, [])
  return (
    <div className="thinking" role="status" aria-live="polite">
      <span className="thinking-dot" />
      <span key={i} className="thinking-text">{STEPS[i]}</span>
    </div>
  )
}
