import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import Icon from './Icon'
import { formatDate } from '../utils'

function Modal({ title, onClose, children }) {
  const box = useRef(null)
  useEffect(() => {
    const prev = document.activeElement
    box.current?.focus()
    const onKey = (e) => { if (e.key === 'Escape') onClose() }
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
      prev?.focus?.()
    }
  }, [onClose])

  return (
    <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={box}>
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Fermer"><Icon name="close" /></button>
        </div>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  )
}

export function LimitsModal({ onClose }) {
  return (
    <Modal title="À propos et limites de MedMind IA" onClose={onClose}>
      <p>MedMind IA est un <strong>outil d'aide à l'orientation</strong>. Il ne pose pas de diagnostic et ne remplace pas un médecin.</p>
      <ul>
        <li>Il repose sur un modèle de langage : il peut se tromper, mal comprendre ta situation ou citer une source de façon imparfaite. <strong>Vérifie toujours les réponses</strong>, surtout avant une décision de santé.</li>
        <li>Les réponses d'information s'appuient sur des fiches de l'OMS et indiquent leurs sources.</li>
        <li>Les niveaux d'urgence sont une aide : en cas de doute ou de symptôme qui t'inquiète, consulte.</li>
        <li>La lecture d'un bilan compare les valeurs aux normes <em>imprimées sur ton document</em> ; seul un médecin peut les interpréter.</li>
        <li>Tes conversations et ta mémoire sont enregistrées dans ton compte. Tu peux supprimer chaque conversation et chaque souvenir à tout moment.</li>
      </ul>
      <p className="warn">En cas d'urgence vitale, appelle immédiatement les secours (Maroc : SAMU 141 ou Protection civile 15 ; Europe : 112).</p>
    </Modal>
  )
}

export function MemoryModal({ onClose, onEnabledChange }) {
  const [state, setState] = useState({ loading: true, enabled: true, items: [], error: '' })

  useEffect(() => {
    api.memories()
      .then((d) => setState({ loading: false, enabled: d.enabled, items: d.items, error: '' }))
      .catch((e) => setState((s) => ({ ...s, loading: false, error: e.message })))
  }, [])

  async function toggle() {
    const next = !state.enabled
    setState((s) => ({ ...s, enabled: next }))
    try {
      await api.setMemoryEnabled(next)
      onEnabledChange(next)
    } catch (e) {
      setState((s) => ({ ...s, enabled: !next, error: e.message }))
    }
  }

  async function remove(id) {
    try {
      await api.deleteMemory(id)
      setState((s) => ({ ...s, items: s.items.filter((i) => i.id !== id) }))
    } catch (e) {
      setState((s) => ({ ...s, error: e.message }))
    }
  }

  async function clearAll() {
    if (!window.confirm('Effacer toute ta mémoire ?')) return
    try {
      await api.clearMemories()
      setState((s) => ({ ...s, items: [] }))
    } catch (e) {
      setState((s) => ({ ...s, error: e.message }))
    }
  }

  return (
    <Modal title="Ma mémoire" onClose={onClose}>
      <p>
        MedMind IA retient certaines informations durables que tu donnes sur toi (âge, antécédents, allergies...)
        pour mieux t'orienter sans te reposer les mêmes questions. Elles peuvent devenir périmées : supprime ce qui n'est plus vrai.
      </p>
      <div className="switch-row">
        <span id="mem-switch">Mémoire activée</span>
        <button role="switch" aria-checked={state.enabled} aria-labelledby="mem-switch"
                className={`switch ${state.enabled ? 'on' : ''}`} onClick={toggle}><span /></button>
      </div>
      {state.error && <p className="form-error" role="alert">{state.error}</p>}
      {state.loading ? <p className="muted">Chargement...</p> : state.items.length === 0 ? (
        <p className="muted">Rien n'est mémorisé pour l'instant.</p>
      ) : (
        <ul className="memory-list">
          {state.items.map((i) => (
            <li key={i.id}>
              <div><span>{i.content}</span><small>Ajouté le {formatDate(i.created_at)}</small></div>
              <button className="icon-btn" onClick={() => remove(i.id)} aria-label={`Supprimer : ${i.content}`}>
                <Icon name="trash" size={16} />
              </button>
            </li>
          ))}
        </ul>
      )}
      {state.items.length > 0 && <button className="danger-link" onClick={clearAll}>Tout effacer</button>}
    </Modal>
  )
}
