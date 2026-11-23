import { useEffect, useState } from 'react'

const LEVEL_NAMES = { 1: 'urgence vitale', 2: 'urgent (24 h)', 3: 'semi-urgent (dans la semaine)', 4: 'non urgent' }
const ARABIC = /[\u0600-\u06FF]/
const plain = (t) => (t || '').replace(/\*\*/g, '').replace(/^\s*[-•]\s+/gm, '')

const BLOCKS = [
  ['etabli', 'Établi', 'Appuyé par une source', 'unc-etabli'],
  ['debattu', 'Débattu', 'Nuancé ou variable selon les cas', 'unc-debattu'],
  ['inconnu', 'Impossible à savoir ici', 'Demande un examen ou ton dossier', 'unc-inconnu'],
]

function Listen({ text }) {
  const [speaking, setSpeaking] = useState(false)
  const [note, setNote] = useState('')
  useEffect(() => () => window.speechSynthesis?.cancel(), [])
  function toggle() {
    const synth = window.speechSynthesis
    if (!synth) { setNote('Lecture vocale indisponible sur ce navigateur.'); return }
    if (speaking) { synth.cancel(); setSpeaking(false); return }
    const arabic = ARABIC.test(text)
    const v = synth.getVoices().find((x) => x.lang.toLowerCase().startsWith(arabic ? 'ar' : 'fr'))
    if (arabic && !v) { setNote("Aucune voix arabe n'est installée sur cet appareil (Windows : Paramètres > Heure et langue > Voix)."); return }
    const u = new SpeechSynthesisUtterance(plain(text))
    if (v) { u.voice = v; u.lang = v.lang } else u.lang = 'fr-FR'
    u.onend = u.onerror = () => setSpeaking(false)
    synth.cancel(); synth.speak(u); setSpeaking(true); setNote('')
  }
  return (
    <span className="listen">
      <button type="button" className="listen-btn" onClick={toggle} aria-label={speaking ? 'Arrêter la lecture' : 'Écouter la réponse'}>
        {speaking ? '⏹ Arrêter' : '🔊 Écouter'}
      </button>
      {note && <small className="muted"> {note}</small>}
    </span>
  )
}

function Why({ w }) {
  if (w.type === 'garde_fou') {
    return (
      <>
        <p>Une règle de sécurité automatique a reconnu des signes d'urgence vitale dans ton dernier message. Elle s'applique avant toute autre analyse, par prudence.</p>
        {w.categories.length > 0 && <p><strong>Catégories détectées :</strong> {w.categories.join(', ')}</p>}
      </>
    )
  }
  if (w.type === 'questions') {
    return (
      <>
        <p>Il me manque des informations pour évaluer l'urgence de façon fiable (âge, durée, intensité...).</p>
        {w.justification && <p><strong>Raison :</strong> {w.justification}</p>}
      </>
    )
  }
  return (
    <>
      <p><strong>Niveau {w.niveau} : {LEVEL_NAMES[w.niveau]}.</strong> {w.justification}</p>
      {w.fallback && <p className="muted small">L'évaluation automatique n'a pas abouti : le niveau 2 est appliqué par prudence.</p>}
      {w.citations.length > 0 && (
        <>
          <h4>Tes mots qui ont compté</h4>
          {w.citations.map((c, i) => <blockquote key={i}>« {c} »</blockquote>)}
        </>
      )}
      {w.facteurs.length > 0 && (
        <>
          <h4>Facteurs pris en compte (appréciation du modèle)</h4>
          <ul>{w.facteurs.map((f, i) => <li key={i}>{f}</li>)}</ul>
        </>
      )}
      {w.signaux_alerte.length > 0 && (
        <>
          <h4>Appelle les secours si</h4>
          <ul>{w.signaux_alerte.map((f, i) => <li key={i}>{f}</li>)}</ul>
        </>
      )}
      <p className="muted small">Règle appliquée : en cas de doute entre deux niveaux, le plus urgent est retenu. Aide à l'orientation, pas un diagnostic.</p>
    </>
  )
}

export default function Insights({ m, onAsk = () => {}, showSuggestions = false }) {
  if (m.role !== 'assistant' || m.error) return null
  const text = m.answer || m.content || ''
  return (
    <div className="insights">
      {text && <div className="insight-actions"><Listen text={text} /></div>}
      {m.polyglot && (
        <details className="insight">
          <summary>Ce que j'ai compris (traduction)</summary>
          <div className="insight-body">
            <p><strong>Ton message, en français :</strong> « {m.polyglot.user_fr} »</p>
            {m.polyglot.answer_fr && <p><strong>Réponse en français :</strong><br />{m.polyglot.answer_fr}</p>}
            {m.polyglot.warning && <p className="muted small">La traduction de la réponse n'a pas pu être vérifiée (chiffres différents) : seule la version française est fiable.</p>}
            <p className="muted small">Traduction automatique : elle peut contenir des erreurs. Si ce n'est pas ce que tu voulais dire, reformule.</p>
          </div>
        </details>
      )}
      {showSuggestions && m.suggestions?.length > 0 && (
        <div className="suggestions followups">
          {m.suggestions.map((q) => (
            <button key={q} onClick={() => onAsk(q)}>{q}</button>
          ))}
        </div>
      )}
    </div>
  )
}