import { useEffect, useState } from 'react'
import { api } from './api'

const VERDICT = { identique: 'Diagnostic correct', proche: 'Diagnostic proche', different: 'Diagnostic différent' }

function Checklist({ title, items }) {
  if (!items.length) return null
  return (
    <div>
      <h3>{title}</h3>
      <ul className="sim-check">
        {items.map((it, i) => <li key={i} className={it.ok ? 'ok' : 'ko'}>{it.ok ? '✓' : '✗'} {it.texte}</li>)}
      </ul>
    </div>
  )
}

export function SimPatient() {
  const [arts, setArts] = useState([])
  const [artId, setArtId] = useState('')
  const [sim, setSim] = useState(null)
  const [log, setLog] = useState([])
  const [text, setText] = useState('')
  const [mode, setMode] = useState('ask')
  const [dx, setDx] = useState('')
  const [report, setReport] = useState(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')

  useEffect(() => { api.articles('', 'Tous').then(setArts).catch(() => {}) }, [])

  async function start() {
    setBusy(true); setErr(''); setReport(null); setLog([]); setSim(null); setDx(''); setText('')
    try { setSim(await api.simStart(artId ? Number(artId) : null)) } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  async function send(e) {
    e.preventDefault()
    const t = text.trim()
    if (!t || busy) return
    setBusy(true); setErr('')
    try {
      if (mode === 'ask') {
        const r = await api.simAsk(sim.id, t)
        setLog((l) => [...l, { who: 'student', text: t }, { who: 'patient', text: r.reply }])
      } else {
        const r = await api.simExam(sim.id, t)
        setLog((l) => [...l, { who: 'exam', request: t, name: r.name, text: r.text }])
      }
      setText('')
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  async function submitDx(e) {
    e.preventDefault()
    if (!dx.trim() || busy) return
    setBusy(true); setErr('')
    try { setReport(await api.simDiagnose(sim.id, dx.trim())) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  return (
    <section>
      <h1 className="portal-title">Patient simulé</h1>
      <p className="muted">Un patient fictif, créé à partir d'un article. Mène l'interrogatoire, demande des examens, puis propose ton diagnostic. Cas imaginaire d'entraînement : il ne remplace ni un cours ni un avis médical.</p>

      {!sim && (
        <div className="admin-form">
          <label>Sujet (laisse « Au hasard » pour ne pas deviner le diagnostic)
            <select value={artId} onChange={(e) => setArtId(e.target.value)}>
              <option value="">Au hasard</option>
              {arts.map((a) => <option key={a.id} value={a.id}>{a.title}</option>)}
            </select>
          </label>
          <button className="primary" onClick={start} disabled={busy}>{busy ? 'Création du cas…' : 'Recevoir un patient'}</button>
        </div>
      )}
      {err && <p className="form-error" role="alert">{err}</p>}

      {sim && !report && (
        <>
          <div className="admin-msg"><strong>{sim.intro.sexe === 'femme' ? 'Patiente' : 'Patient'}, {sim.intro.age} ans.</strong> « {sim.intro.motif} »</div>
          <div className="sim-log" role="log" aria-live="polite">
            {log.map((m, i) => m.who === 'exam' ? (
              <div key={i} className="sim-msg exam"><small>Examen demandé : {m.request}</small><br />{m.name && <strong>{m.name} : </strong>}{m.text}</div>
            ) : (
              <div key={i} className={'sim-msg ' + m.who}><small>{m.who === 'student' ? 'Toi' : 'Patient'}</small><br />{m.text}</div>
            ))}
            {busy && <div className="sim-msg patient"><small>…</small></div>}
          </div>
          <form className="admin-form" onSubmit={send}>
            <div className="cats" role="group" aria-label="Type de message">
              <button type="button" className={mode === 'ask' ? 'on' : ''} onClick={() => setMode('ask')}>Poser une question</button>
              <button type="button" className={mode === 'exam' ? 'on' : ''} onClick={() => setMode('exam')}>Demander un examen</button>
            </div>
            <div className="admin-row">
              <input value={text} maxLength={mode === 'ask' ? 500 : 200} onChange={(e) => setText(e.target.value)}
                     placeholder={mode === 'ask' ? 'Ex : Depuis quand avez-vous cette douleur ?' : 'Ex : Prise de tension, ECG, bilan sanguin…'} />
              <button className="primary" disabled={busy || !text.trim()}>Envoyer</button>
            </div>
          </form>
          <form className="admin-form" onSubmit={submitDx}>
            <h2>Mon diagnostic</h2>
            <div className="admin-row">
              <input value={dx} maxLength={200} onChange={(e) => setDx(e.target.value)} placeholder="Ton diagnostic" />
              <button className="btn-solid" disabled={busy || !dx.trim()}>Valider et voir la correction</button>
            </div>
            <small className="muted">Après validation, le cas est terminé.</small>
          </form>
        </>
      )}

      {report && (
        <div className="fc-result">
          <h2>Note : {report.score} / 100</h2>
          <p><span className={'fc-badge ' + (report.verdict === 'identique' ? 'fc-vrai' : report.verdict === 'proche' ? 'fc-partiel' : 'fc-faux')}>{VERDICT[report.verdict]}</span></p>
          <p>Tu as proposé : <strong>{report.propose}</strong>. Diagnostic du cas : <strong>{report.diagnostic}</strong>.</p>
          <Checklist title="Informations clés recherchées" items={report.infos} />
          <Checklist title="Signes d'alerte explorés" items={report.alertes} />
          <Checklist title="Examens utiles demandés" items={report.examens} />
          <h3>Ce que le patient aurait pu dire</h3>
          <ul>{report.recap.histoire.map((s, i) => <li key={i}>{s}</li>)}</ul>
          {report.recap.antecedents.length > 0 && <p><strong>Antécédents :</strong> {report.recap.antecedents.join(' ; ')}</p>}
          {report.recap.traitements.length > 0 && <p><strong>Traitements :</strong> {report.recap.traitements.join(' ; ')}</p>}
          <h3>Résultats des examens du cas</h3>
          <ul>{Object.entries(report.recap.examens).map(([k, v]) => <li key={k}><strong>{k}</strong> : {v}</li>)}</ul>
          {report.article && <p className="muted small">Cas construit à partir de l'article « {report.article.title} ».</p>}
          <p className="muted small">Note calculée ainsi : diagnostic 50 %, informations clés 25 %, signes d'alerte 15 %, examens utiles 10 %. Le jugement « diagnostic proche » et les informations couvertes sont évalués automatiquement par une IA : relativise-les.</p>
          <button className="btn-solid" onClick={() => { setSim(null); setReport(null); setLog([]) }}>Nouveau patient</button>
        </div>
      )}
    </section>
  )
}

const GRADES = [[0, 'À revoir'], [1, 'Difficile'], [2, 'Bien'], [3, 'Facile']]

export function Cards() {
  const [arts, setArts] = useState([])
  const [artId, setArtId] = useState('')
  const [info, setInfo] = useState({ due_total: 0, total: 0 })
  const [queue, setQueue] = useState([])
  const [shown, setShown] = useState(false)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  const load = () => api.cardsDue()
    .then((r) => { setQueue(r.cards); setInfo({ due_total: r.due_total, total: r.total }); setShown(false) })
    .catch((e) => setErr(e.message))
  useEffect(() => {
    load()
    api.articles('', 'Tous').then((a) => { setArts(a); if (a[0]) setArtId(String(a[0].id)) }).catch(() => {})
  }, [])

  async function generate() {
    setBusy(true); setErr(''); setMsg('')
    try {
      const r = await api.cardsGenerate(Number(artId))
      setMsg(r.added + ' carte(s) ajoutée(s)' + (r.rejected ? ' (' + r.rejected + ' écartée(s) car non fidèles à l\u2019article)' : '') + '.')
      await load()
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  async function grade(g) {
    const card = queue[0]
    setBusy(true); setErr('')
    try {
      const r = await api.cardReview(card.id, g)
      setMsg(g === 0 ? 'Elle revient dans cette séance et demain.' : 'Cette carte reviendra dans ' + r.interval + ' jour(s).')
      setQueue((q) => (g === 0 ? [...q.slice(1), card] : q.slice(1)))
      if (g !== 0) setInfo((i) => ({ ...i, due_total: Math.max(0, i.due_total - 1) }))
      setShown(false)
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  async function remove() {
    const card = queue[0]
    if (!window.confirm('Supprimer cette carte ?')) return
    try { await api.cardDelete(card.id); setQueue((q) => q.slice(1)); setInfo((i) => ({ total: i.total - 1, due_total: Math.max(0, i.due_total - 1) })); setShown(false) }
    catch (e) { setErr(e.message) }
  }

  const card = queue[0]
  return (
    <section>
      <h1 className="portal-title">Révision espacée</h1>
      <p className="muted">{info.due_total} carte(s) à revoir aujourd'hui · {info.total} au total. Plus tu réussis une carte, plus elle revient tard.</p>

      <div className="admin-form">
        <label>Créer des cartes à partir d'un article
          <select value={artId} onChange={(e) => setArtId(e.target.value)}>
            {arts.map((a) => <option key={a.id} value={a.id}>{a.title}</option>)}
          </select>
        </label>
        <button className="btn-ghost" onClick={generate} disabled={busy || !artId}>{busy ? 'Création…' : 'Générer des cartes'}</button>
      </div>
      {err && <p className="form-error" role="alert">{err}</p>}
      {msg && <p className="admin-msg" role="status">{msg}</p>}

      {card ? (
        <div className="fc-result">
          <small className="muted">{card.article}</small>
          <h2 className="card-front">{card.front}</h2>
          {shown ? (
            <>
              <p className="fc-reply">{card.back}</p>
              <div className="admin-row">
                {GRADES.map(([g, label]) => <button key={g} className={g === 0 ? 'btn-ghost' : 'btn-solid'} disabled={busy} onClick={() => grade(g)}>{label}</button>)}
              </div>
            </>
          ) : (
            <div className="admin-row">
              <button className="primary" onClick={() => setShown(true)}>Voir la réponse</button>
              <button className="danger-link" onClick={remove}>Supprimer la carte</button>
            </div>
          )}
        </div>
      ) : (
        <p className="admin-msg">{info.total === 0 ? 'Aucune carte pour l\u2019instant. Génère-en à partir d\u2019un article.' : info.due_total > 0 ? 'Série terminée. Il reste des cartes à revoir.' : 'Tout est révisé pour aujourd\u2019hui. Reviens demain.'}
          {info.due_total > 0 && <> <button className="linklike" onClick={load}>Charger la suite</button></>}</p>
      )}
    </section>
  )
}