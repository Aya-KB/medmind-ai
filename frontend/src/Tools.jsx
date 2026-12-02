import { useEffect, useRef, useState } from 'react'
import { api } from './api'
import { Cards, SimPatient } from './Study'
import { Voice, Watch } from './Lot5'
import Tracker from './Tracker'

const VERDICTS = {
  vrai: ['Vrai', 'fc-vrai'],
  faux: ['Faux', 'fc-faux'],
  partiel: ['Partiellement vrai', 'fc-partiel'],
  non_verifiable: ['Pas de preuve', 'fc-nv'],
  plutot_faux: ['Plutôt faux', 'fc-faux'],
  a_nuancer: ['À nuancer', 'fc-partiel'],
}

function FactCheck() {
  const [text, setText] = useState('')
  const [res, setRes] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)

  async function run(e) {
    e.preventDefault()
    setBusy(true); setErr(''); setRes(null); setCopied(false)
    try { setRes(await api.factcheck(text)) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  function copy() {
    navigator.clipboard?.writeText(res.reponse_courte).then(() => setCopied(true)).catch(() => {})
  }
  const [label, cls] = res ? VERDICTS[res.verdict] || VERDICTS.non_verifiable : []

  return (
    <section>
      <h1 className="portal-title">Anti-rumeurs médicales</h1>
      <p className="muted">Colle un message reçu (WhatsApp, Facebook...). Il est comparé à notre base de sources médicales.</p>
      <form className="admin-form" onSubmit={run}>
        <textarea rows="6" maxLength={3000} required value={text} onChange={(e) => setText(e.target.value)}
                  placeholder="Ex : Boire du citron chaud chaque matin guérit le diabète…" />
        <button className="primary" disabled={busy || text.trim().length < 10}>{busy ? 'Vérification…' : 'Vérifier'}</button>
      </form>
      {err && <p className="form-error" role="alert">{err}</p>}
      {res && (
        <div className="fc-result">
          <span className={'fc-badge ' + cls}>{label}</span>
          <p>{res.explication}</p>
          {false && res.preuves.length > 0 && (
            <>
              <h3>Ce que disent les sources</h3>
              {res.preuves.map((p, i) => (
                <blockquote key={i}>« {p.passage} »<small className="muted"> {p.source}{p.page ? ', p. ' + p.page : ''}</small></blockquote>
              ))}
            </>
          )}
          <h3>À renvoyer au groupe</h3>
          <p className="fc-reply">{res.reponse_courte}</p>
          <button className="btn-ghost" onClick={copy}>{copied ? 'Copié ✓' : 'Copier la réponse'}</button>
          {res.sources.some((s) => /^https?:\/\//.test(s.url || '')) && (
            <div className="sources">
              <span className="sources-label">Pour en savoir plus :</span>
              {res.sources.filter((s) => /^https?:\/\//.test(s.url || '')).map((s, i) => (
                <a key={i} className="chip" href={s.url} target="_blank" rel="noopener noreferrer">{s.source}</a>
              ))}
            </div>
          )}
          <p className="muted small">Outil d'information : il ne remplace pas l'avis d'un médecin.</p>
        </div>
      )}
    </section>
  )
}

function Privacy() {
  const [days, setDays] = useState(null)
  const [msg, setMsg] = useState('')
  useEffect(() => { api.getRetention().then((r) => setDays(r.days)).catch((e) => setMsg(e.message)) }, [])
  async function change(e) {
    const v = Number(e.target.value)
    try { const r = await api.setRetention(v); setDays(r.days); setMsg('Préférence enregistrée.') } catch (x) { setMsg(x.message) }
  }
  return (
    <section>
      <h1 className="portal-title">Confidentialité</h1>
      <div className="admin-form">
        <h2>Oubli programmé</h2>
        <p className="muted">Tes conversations sont supprimées automatiquement après le délai choisi (suppression définitive, y compris les bilans analysés).</p>
        {days === null ? <p className="muted">Chargement…</p> : (
          <select value={days} onChange={change}>
            <option value={0}>Garder jusqu'à ce que je les supprime</option>
            <option value={30}>Supprimer après 30 jours</option>
            <option value={90}>Supprimer après 90 jours</option>
            <option value={365}>Supprimer après 1 an</option>
          </select>
        )}
        {msg && <p className="admin-msg" role="status">{msg}</p>}
      </div>
    </section>
  )
}

export function Consult() {
  const [text, setText] = useState('')
  const [lang, setLang] = useState('fr-FR')
  const [listening, setListening] = useState(false)
  const [res, setRes] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)
  const recRef = useRef(null)
  const SR = typeof window !== 'undefined' ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null
  useEffect(() => () => recRef.current?.stop(), [])

  function toggleMic() {
    if (recRef.current) { recRef.current.stop(); recRef.current = null; setListening(false); return }
    const r = new SR()
    r.lang = lang; r.continuous = true; r.interimResults = false
    r.onresult = (e) => {
      let t = ''
      for (let i = e.resultIndex; i < e.results.length; i++) t += e.results[i][0].transcript + ' '
      setText((prev) => (prev + ' ' + t).trim())
    }
    r.onend = () => { recRef.current = null; setListening(false) }
    r.onerror = () => { recRef.current = null; setListening(false) }
    r.start(); recRef.current = r; setListening(true)
  }

  async function run(e) {
    e.preventDefault()
    setBusy(true); setErr(''); setRes(null); setCopied(false)
    try { setRes(await api.consult(text)) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  const SECTIONS = [
    ['examens', 'Examens à faire'], ['rendez_vous', 'Rendez-vous et contrôles'],
    ['conseils', 'Conseils du médecin'], ['signes_alerte', 'Revenir ou appeler si'],
    ['a_clarifier', 'À redemander au médecin'],
  ]
  function copy() {
    const lines = []
    if (res.resume) lines.push(res.resume, '')
    if (res.medicaments.length) { lines.push('MÉDICAMENTS'); res.medicaments.forEach((m) => lines.push('- ' + m.nom + ' : ' + m.instruction)); lines.push('') }
    SECTIONS.forEach(([k, t]) => { if (res[k].length) { lines.push(t.toUpperCase()); res[k].forEach((s) => lines.push('- ' + s)); lines.push('') } })
    navigator.clipboard?.writeText(lines.join('\n')).then(() => setCopied(true)).catch(() => {})
  }

  return (
    <section>
      <h1 className="portal-title">Après la consultation</h1>
      <p className="muted">Colle ou dicte ce que le médecin t'a dit. Je le remets en liste claire, sans rien ajouter de moi. Rien n'est enregistré sur nos serveurs.</p>
      <form className="admin-form" onSubmit={run}>
        <textarea rows="8" maxLength={4000} required value={text} onChange={(e) => setText(e.target.value)}
                  placeholder="Ex : Il m'a prescrit de l'amoxicilline matin et soir pendant 7 jours, une prise de sang à jeun, et de revenir dans 2 semaines…" />
        <div className="admin-row">
          <button className="primary" disabled={busy || text.trim().length < 20}>{busy ? 'Traduction…' : 'Traduire en liste'}</button>
          {SR && (
            <>
              <select value={lang} onChange={(e) => setLang(e.target.value)} disabled={listening} aria-label="Langue de dictée">
                <option value="fr-FR">Français</option>
                <option value="ar-MA">العربية (Maroc)</option>
              </select>
              <button type="button" className="btn-ghost" onClick={toggleMic}>{listening ? '⏹ Arrêter la dictée' : '🎤 Dicter'}</button>
            </>
          )}
        </div>
        {SR && <small className="muted">La dictée utilise le service vocal de ton navigateur : l'audio peut transiter par ses serveurs.</small>}
      </form>
      {err && <p className="form-error" role="alert">{err}</p>}
      {res && (
        <div className="fc-result">
          {res.resume && <p><strong>{res.resume}</strong></p>}
          {res.medicaments.length > 0 && (
            <>
              <h3>Médicaments</h3>
              {res.medicaments.map((m, i) => <blockquote key={i}><strong>{m.nom}</strong>{m.instruction ? ' : ' + m.instruction : ''}</blockquote>)}
            </>
          )}
          {SECTIONS.map(([k, t]) => res[k].length > 0 && (
            <div key={k}><h3>{t}</h3><ul>{res[k].map((s, i) => <li key={i}>{s}</li>)}</ul></div>
          ))}
          {res.removed > 0 && <p className="muted small">{res.removed} élément(s) retiré(s) car non retrouvés dans ton texte.</p>}
          <button className="btn-ghost" onClick={copy}>{copied ? 'Copié ✓' : 'Copier la liste'}</button>
          <p className="muted small">Cette liste reprend uniquement tes propres mots. En cas de doute sur un médicament ou une dose, demande à ton médecin ou à ton pharmacien.</p>
        </div>
      )}
    </section>
  )
}

const STATUT_CLS = { 'bas': 'status-low', 'élevé': 'status-high', 'normal': 'status-ok' }
const fmtN = (v) => String(+Number(v).toFixed(2))
const fmtDate = (d) => d.split('-').reverse().join('/')

function Chart({ s }) {
  const W = 520, H = 190, L = 46, R = 16, T = 14, B = 30
  const pts = s.points
  const all = pts.flatMap((p) => [p.value, p.ref_min, p.ref_max]).filter((v) => v != null)
  let lo = Math.min(...all), hi = Math.max(...all)
  if (lo === hi) { lo -= 1; hi += 1 }
  const pad = (hi - lo) * 0.1
  lo -= pad; hi += pad
  const x = (i) => (pts.length === 1 ? (L + W - R) / 2 : L + (i * (W - L - R)) / (pts.length - 1))
  const y = (v) => T + ((hi - v) * (H - T - B)) / (hi - lo)
  const last = pts[pts.length - 1]
  const hasBand = last.ref_min != null || last.ref_max != null
  const top = last.ref_max != null ? y(last.ref_max) : T
  const bot = last.ref_min != null ? y(last.ref_min) : H - B
  const ticks = [hi, (hi + lo) / 2, lo]
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="tl-chart" role="img" aria-label={'Évolution de ' + s.name}>
      {hasBand && <rect x={L} y={top} width={W - L - R} height={Math.max(2, bot - top)} className="tl-band" />}
      {ticks.map((t, i) => (
        <g key={i}>
          <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="tl-grid" />
          <text x={L - 6} y={y(t) + 4} textAnchor="end" className="tl-txt">{fmtN(t)}</text>
        </g>
      ))}
      {pts.length > 1 && <polyline className="tl-line" points={pts.map((p, i) => `${x(i)},${y(p.value)}`).join(' ')} />}
      {pts.map((p, i) => (
        <g key={i}>
          <circle cx={x(i)} cy={y(p.value)} r="5" className={'tl-dot tl-' + (p.statut === 'normal' ? 'ok' : p.statut === 'inconnu' ? 'nv' : 'bad')}>
            <title>{fmtDate(p.date) + ' : ' + fmtN(p.value) + ' ' + s.unit}</title>
          </circle>
          {(pts.length <= 5 || i === 0 || i === pts.length - 1) && (
            <text x={x(i)} y={H - 10} textAnchor="middle" className="tl-txt">{fmtDate(p.date)}</text>
          )}
        </g>
      ))}
    </svg>
  )
}

export function Timeline() {
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')
  useEffect(() => { api.timeline().then((r) => setData(r.series)).catch((e) => setErr(e.message)) }, [])
  return (
    <section>
      <h1 className="portal-title">Mes bilans dans le temps</h1>
      <p className="muted">Chaque bilan que tu analyses avec le copilote alimente cette frise. La zone verte est la norme imprimée sur ton dernier document : elle peut varier d'un laboratoire à l'autre.</p>
      {err && <p className="form-error" role="alert">{err}</p>}
      {data === null && !err && <p className="muted">Chargement…</p>}
      {data && data.length === 0 && <p className="admin-msg">Aucun bilan pour l'instant. Dans le copilote, envoie un PDF de bilan avec le trombone : ses valeurs apparaîtront ici.</p>}
      {data && data.map((s) => (
        <div key={s.name + s.unit} className="admin-form">
          <div className="tl-head">
            <strong>{s.name}</strong>
            <span className={'status ' + (STATUT_CLS[s.last_statut] || 'status-unknown')}>
              {fmtN(s.points[s.points.length - 1].value)} {s.unit} · {s.last_statut}
            </span>
          </div>
          <Chart s={s} />
          <p className="small"><strong>{s.trend}</strong> Norme du dernier document : {s.norme} {s.unit}.</p>
        </div>
      ))}
      {data && data.length > 0 && <p className="muted small">Lecture informative. Une variation n'a de sens que pour ton médecin, avec ton dossier complet.</p>}
    </section>
  )
}

export function Prep() {
  const [f, setF] = useState({ symptoms: '', meds: '', questions: '', include_labs: true })
  const [res, setRes] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  async function run(e) {
    e.preventDefault()
    setBusy(true); setErr(''); setRes(null)
    try { setRes(await api.prepSheet(f)) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  const List = ({ title, items }) => items.length > 0 && (
    <div><h3>{title}</h3><ul>{items.map((s, i) => <li key={i}>{s}</li>)}</ul></div>
  )
  return (
    <section>
      <h1 className="portal-title no-print">Préparer ma consultation</h1>
      <form className="admin-form no-print" onSubmit={run}>
        <label>Mes symptômes (depuis quand, comment ça évolue)
          <textarea rows="5" maxLength={3000} value={f.symptoms} onChange={set('symptoms')}
                    placeholder="Ex : Depuis lundi, mal à la gorge. Hier, fièvre à 38,5. Ce matin, toux sèche…" />
        </label>
        <label>Les médicaments que je prends (facultatif)
          <textarea rows="3" maxLength={3000} value={f.meds} onChange={set('meds')} />
        </label>
        <label>Mes questions pour le médecin (facultatif)
          <textarea rows="3" maxLength={3000} value={f.questions} onChange={set('questions')} />
        </label>
        <label className="check"><input type="checkbox" checked={f.include_labs} onChange={(e) => setF({ ...f, include_labs: e.target.checked })} />
          <span>Ajouter mes valeurs de bilan hors normes (depuis mes analyses déjà faites ici)</span></label>
        <button className="primary" disabled={busy || f.symptoms.trim().length + f.questions.trim().length < 15}>{busy ? 'Préparation…' : 'Créer ma fiche'}</button>
      </form>
      {err && <p className="form-error no-print" role="alert">{err}</p>}
      {res && (
        <>
          <button className="btn-solid no-print" onClick={() => window.print()}>Imprimer / Enregistrer en PDF</button>
          <div className="fc-result print-sheet">
            <div className="sheet-head">
              <span className="sheet-brand">MedMind IA</span>
              <span className="sheet-date">Préparée le {new Date().toLocaleDateString('fr-FR')}</span>
            </div>
            <h2>Fiche de consultation</h2>
            {res.resume && <div className="sheet-motif"><span>Motif de la consultation</span><p>{res.resume}</p></div>}
            {res.chronologie.length > 0 && (
              <div><h3>Chronologie</h3>
                <ul className="chrono">{res.chronologie.map((c, i) => <li key={i}><span className="when">{c.quand || '—'}</span><span>{c.evenement}</span></li>)}</ul></div>
            )}
            {res.medicaments.length > 0 && (
              <div><h3>Médicaments pris</h3>
                <ul>{res.medicaments.map((m, i) => <li key={i}><strong>{m.nom}</strong>{m.precision ? ' : ' + m.precision : ''}</li>)}</ul></div>
            )}
            {res.labs.length > 0 && (
              <div><h3>Valeurs de bilan hors normes (dernier résultat)</h3>
                <ul>{res.labs.map((l, i) => (
                  <li key={i}><strong>{l.nom}</strong> : {fmtN(l.valeur)} {l.unite} ({l.statut}, norme {l.norme}) · {fmtDate(l.date)}. {l.tendance}</li>
                ))}</ul>
                {res.labs_ok > 0 && <p className="small">{res.labs_ok} autre(s) valeur(s) dans les normes du document.</p>}</div>
            )}
            <List title="Mes questions" items={res.questions} />
            <List title="Autres questions possibles" items={res.suggestions} />
            <List title="À préciser au médecin" items={res.a_preciser} />
            {res.removed > 0 && <p className="muted small no-print">{res.removed} élément(s) retiré(s) car non retrouvés dans ce que tu as écrit.</p>}
            <div className="sheet-notes"><h3>Notes du médecin</h3><div className="lines" /></div>
            <p className="muted small">Fiche préparée par le patient avec MedMind IA, à partir de ses propres déclarations et de ses bilans. Ce n'est ni un diagnostic ni un avis médical.</p>
          </div>
        </>
      )}
    </section>
  )
}

function Drug() {
  const [name, setName] = useState('')
  const [res, setRes] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  async function run(e) {
    e.preventDefault()
    setBusy(true); setErr(''); setRes(null)
    try { setRes(await api.drugLookup(name)) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  return (
    <section>
      <h1 className="portal-title">Recherche de médicament</h1>
      <p className="muted">Tape le nom écrit sur la boîte. Je cherche ce nom dans les notices et documents de la plateforme et je te montre les passages, sans rien ajouter de moi.</p>
      <form className="admin-form" onSubmit={run}>
        <div className="admin-row">
          <input value={name} maxLength={60} onChange={(e) => setName(e.target.value)} placeholder="Nom du médicament" />
          <button className="primary" disabled={busy || name.trim().length < 3}>{busy ? 'Recherche…' : 'Chercher'}</button>
        </div>
      </form>
      {err && <p className="form-error" role="alert">{err}</p>}
      {res && res.found && (
        <div className="fc-result">
          <h3>Passages trouvés pour « {res.name} »</h3>
          {res.hits.map((h, i) => (
            <blockquote key={i}>{h.passage}<small className="muted"> {h.source}{h.page ? ', p. ' + h.page : ''}</small></blockquote>
          ))}
        </div>
      )}
      {res && !res.found && (
        <p className="admin-msg">Aucune notice de la plateforme ne mentionne « {res.name} ». Je ne peux donc rien en dire. Lis la notice dans la boîte ou demande à ton pharmacien.</p>
      )}
      <p className="muted small">Extraits de documents, pas un conseil médical. Ne change jamais un traitement sans l'avis de ton médecin ou de ton pharmacien.</p>
    </section>
  )
}

export default function Tools({ initialTab = 'factcheck', onBack }) {
  const [tab, setTab] = useState(initialTab)
  return (
    <div className="portal">
      <header className="portal-head">
        <span className="wordmark">Outils</span>
        <button className="linklike" onClick={onBack}>← Retour au portail</button>
      </header>
      <main className="portal-main">
        <div className="cats">
          <button className={tab === 'factcheck' ? 'on' : ''} onClick={() => setTab('factcheck')}>Anti-rumeurs</button>
          <button className={tab === 'appraise' ? 'on' : ''} onClick={() => setTab('appraise')}>Lecture critique</button>
          <button className={tab === 'privacy' ? 'on' : ''} onClick={() => setTab('privacy')}>Confidentialité</button>
        </div>
        {tab === 'factcheck' ? <FactCheck /> : tab === 'timeline' ? <Timeline /> : tab === 'prep' ? <Prep /> : tab === 'sim' ? <SimPatient /> : tab === 'tracker' ? <Tracker /> : tab === 'cards' ? <Cards /> : tab === 'watch' ? <Watch /> : tab === 'voice' ? <Voice /> : <Privacy />}
      </main>
    </div>
  )
}