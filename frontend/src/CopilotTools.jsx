import { useEffect, useRef, useState } from 'react'
import { Consult, Prep, Timeline } from './Tools'
import Drug from './Drug'
import { LabsPhoto, Rx } from './Docs'

export const COPILOT_TOOLS = [
  ['timeline', 'Mes bilans'],
  ['prep', 'Préparer ma consultation'],
  ['drug', 'Médicament'],
  ['rx', 'Ordonnance'],
  ['labs', 'Bilan en photo'],
]

export default function CopilotTools({ initial, onClose, onChanged, initialFile }) {
  const first = useRef(initialFile || null)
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
              <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? 'on' : ''} onClick={() => { first.current = null; setTab(k) }}>{label}</button>
            ))}
          </div>
          {tab === 'consult' && <Consult />}
          {tab === 'timeline' && <Timeline />}
          {tab === 'prep' && <Prep />}
          {tab === 'drug' && <Drug initialFile={first.current} />}
          {tab === 'rx' && <Rx initialFile={first.current} />}
          {tab === 'labs' && <LabsPhoto onChanged={onChanged} initialFile={first.current} />}
        </div>
      </div>
    </div>
  )
}