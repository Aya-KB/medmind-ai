import { useEffect, useState } from 'react'
import { Consult, Prep, Timeline } from './Tools'
import { Watch } from './Lot5'
import Drug from './Drug'
import { LabsPhoto, Rx } from './Docs'

export const COPILOT_TOOLS = [
  ['consult', 'Après la consultation'],
  ['timeline', 'Mes bilans'],
  ['prep', 'Préparer ma consultation'],
  ['watch', 'Veille'],
  ['drug', 'Médicament'],
  ['rx', 'Ordonnance'],
  ['labs', 'Bilan en photo'],
]

export default function CopilotTools({ initial, onClose, onChanged }) {
  const [tab, setTab] = useState(initial)
  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal wide" role="dialog" aria-modal="true" aria-label="Outils du copilote" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h2>Outils du copilote</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Fermer">✕</button>
        </div>
        <div className="modal-body">
          <div className="cats" role="tablist">
            {COPILOT_TOOLS.map(([k, label]) => (
              <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? 'on' : ''} onClick={() => setTab(k)}>{label}</button>
            ))}
          </div>
          {tab === 'consult' && <Consult />}
          {tab === 'timeline' && <Timeline />}
          {tab === 'prep' && <Prep />}
          {tab === 'watch' && <Watch />}
          {tab === 'drug' && <Drug />}
          {tab === 'rx' && <Rx />}
          {tab === 'labs' && <LabsPhoto onChanged={onChanged} />}
        </div>
      </div>
    </div>
  )
}