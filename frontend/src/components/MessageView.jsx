import { useState } from 'react'
import Icon from './Icon'
import { LogoMark } from './Logo'
import { renderText } from '../utils'

// Sources affichées : seulement celles qui ont un lien vers un site de santé fiable
const TRUSTED = ['who.int', 'sante.gouv.fr', 'solidarites-sante.gouv.fr', 'santepubliquefrance.fr', 'has-sante.fr', 'ameli.fr',
  'inserm.fr', 'pasteur.fr', 'sante.gov.ma', 'cdc.gov', 'nih.gov', 'nhs.uk', 'medlineplus.gov', 'ansm.sante.fr']
function realSources(list) {
  const seen = new Set()
  return (list || []).filter((s) => {
    try {
      const u = new URL(s.url || '')
      if (!/^https?:$/.test(u.protocol)) return false
      const host = u.hostname.replace(/^www\./, '')
      if (!TRUSTED.some((d) => host === d || host.endsWith('.' + d))) return false
      if (seen.has(s.url)) return false
      seen.add(s.url)
      return true
    } catch { return false }
  })
}

const LEVELS = {
  1: { label: 'Niveau 1 : urgence vitale', hint: 'Appelle les secours maintenant' },
  2: { label: 'Niveau 2 : urgent', hint: 'Consulter dans les 24 heures' },
  3: { label: 'Niveau 3 : semi-urgent', hint: 'Rendez-vous dans la semaine' },
  4: { label: 'Niveau 4 : non urgent', hint: 'Conseils et suivi' },
}
const STATUS_LABEL = { bas: '↓ Bas', 'élevé': '↑ Élevé', normal: 'Normal', inconnu: 'Norme absente' }
const STATUS_CLASS = { bas: 'low', 'élevé': 'high', normal: 'ok', inconnu: 'unknown' }

function UserMessage({ m, index, canEdit, onEdit }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(m.content)
  // Un bilan envoyé n'est pas un texte : on ne le modifie pas
  const editable = canEdit && m.id && !m.content.startsWith('Bilan envoyé :')
  const clean = draft.trim()

  function save() {
    if (!clean || clean === m.content) return
    setEditing(false)
    onEdit(index, clean)
  }

  if (editing) {
    return (
      <div className="msg user">
        <div className="edit-box">
          <textarea value={draft} autoFocus rows={Math.min(8, Math.max(2, draft.split('\n').length))}
                    maxLength={2000} aria-label="Modifier ton message"
                    onChange={(e) => setDraft(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Escape') setEditing(false)
                      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) save()
                    }} />
          <p className="edit-note">Les messages suivants seront remplacés par une nouvelle réponse.</p>
          <div className="edit-actions">
            <button className="btn-ghost" onClick={() => setEditing(false)}>Annuler</button>
            <button className="btn-solid" onClick={save} disabled={!clean || clean === m.content}>
              Enregistrer et renvoyer
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="msg user">
      <div className="user-wrap">
        {editable && (
          <button className="edit-btn" aria-label="Modifier ce message" title="Modifier"
                  onClick={() => { setDraft(m.content); setEditing(true) }}>
            <Icon name="pencil" size={15} />
          </button>
        )}
        <div className="user-bubble">{m.content}</div>
      </div>
    </div>
  )
}

export default function MessageView({ m, index = 0, canEdit = false, onEdit = () => {} }) {
  if (m.role === 'user') return <UserMessage m={m} index={index} canEdit={canEdit} onEdit={onEdit} />

  const level = m.niveau === 1 ? LEVELS[1] : null
  return (
    <div className="msg assistant">
      <div className="avatar-col"><LogoMark size={28} /></div>
      <div className={`assistant-body ${m.emergency ? 'emergency' : ''} ${m.error ? 'error' : ''}`}>
        {m.emergency && (
          <div className="alert-title"><Icon name="alert" size={16} /> Situation potentiellement urgente</div>
        )}
        {level && (
          <div className={`level level-${m.niveau}`}>
            <Icon name="alert" size={16} />
            <div><strong>{level.label}</strong><span>{level.hint}</span></div>
          </div>
        )}

        {m.analysis ? (
          <div className="analysis">
            <p>{m.content}</p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Analyse</th><th>Résultat</th><th>Norme du document</th><th>Statut</th></tr>
                </thead>
                <tbody>
                  {m.analysis.valeurs.map((v, k) => (
                    <tr key={k}>
                      <td>{v.nom}</td>
                      <td>{v.valeur} {v.unite}</td>
                      <td>{v.norme}</td>
                      <td><span className={`status status-${STATUS_CLASS[v.statut]}`}>{STATUS_LABEL[v.statut]}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {renderText(m.analysis.explication)}
            <p className="note">{m.analysis.avertissement}</p>
          </div>
        ) : (
          renderText(m.answer ?? m.content)
        )}

        {m.specialite && m.niveau !== 1 && (
          <div className="specialty"><Icon name="user" size={14} /> Consulter : <strong>{m.specialite}</strong></div>
        )}
        {realSources(m.sources).length > 0 && (
          <div className="sources">
            <span className="sources-label">Pour en savoir plus</span>
            {realSources(m.sources).map((s) => (
              <a key={s.url} className="chip" href={s.url} target="_blank" rel="noopener noreferrer">
                <Icon name="doc" size={12} /> {s.source}
              </a>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
