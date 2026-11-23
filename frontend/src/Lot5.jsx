import { useEffect, useRef, useState } from 'react'
import { api } from './api'

const plain = (t) => (t || '').replace(/\*\*/g, '').replace(/^\s*[-•]\s+/gm, '')

/* ------------------------------------------------------------ lecture critique */
export function Appraise() {
  const [text, setText] = useState('')
  const [file, setFile] = useState(null)
  const [res, setRes] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function run(e) {
    e.preventDefault()
    setBusy(true); setErr(''); setRes(null)
    try { setRes(await api.appraise(file ? '' : text, file)) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  const Row = ({ k, v }) => <p><strong>{k} :</strong> {v}</p>
  const ready = file || text.trim().length >= 200

  return (
    <section>
      <h1 className="portal-title">Lecture critique d'une étude</h1>
      <p className="muted">Réservé aux étudiants et aux médecins vérifiés. Colle le texte (ou le résumé) d'une étude, ou envoie un PDF avec du texte.</p>
      <form className="admin-form" onSubmit={run}>
        <textarea rows="9" value={text} onChange={(e) => setText(e.target.value)} disabled={!!file}
                  placeholder="Colle ici le résumé ou le texte de l'étude (200 caractères minimum)…" />
        <div className="admin-row">
          <input type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          {file && <button type="button" className="btn-ghost" onClick={() => setFile(null)}>Retirer le PDF</button>}
        </div>
        <button className="primary" disabled={busy || !ready}>{busy ? 'Analyse…' : 'Analyser'}</button>
      </form>
      {err && <p className="form-error" role="alert">{err}</p>}
      {res && (
        <div className="fc-result">
          <h3>Repères détectés dans le texte (vérification automatique, sans IA)</h3>
          <ul className="sim-check">
            {res.checks.map((c) => <li key={c.label} className={c.found ? 'ok' : 'ko'}>{c.found ? '✓ mentionné' : '✗ non retrouvé'} : {c.label}</li>)}
          </ul>
          <h3>Synthèse (extraite par l'IA, chiffres vérifiés)</h3>
          <Row k="Type d'étude" v={res.type_etude} />
          <Row k="Population" v={res.population} />
          <Row k="Effectif" v={res.taille_echantillon} />
          <Row k="Critère principal" v={res.critere_principal} />
          <Row k="Résultat principal" v={res.resultat_principal} />
          {res.resultat_cite && <blockquote>« {res.resultat_cite} »</blockquote>}
          <Row k="Significativité statistique" v={res.signif_stat} />
          <Row k="Pertinence clinique" v={res.pertinence_clinique} />
          {res.biais.length > 0 && (
            <>
              <h3>Biais possibles (hypothèses du modèle, à vérifier)</h3>
              {res.biais.map((b, i) => (
                <div key={i}><strong>{b.biais}</strong> : {b.pourquoi}{b.citation && <blockquote>« {b.citation} »</blockquote>}</div>
              ))}
            </>
          )}
          {res.limites.length > 0 && <><h3>Limites reconnues par les auteurs</h3><ul>{res.limites.map((s, i) => <li key={i}>{s}</li>)}</ul></>}
          {res.questions.length > 0 && <><h3>Questions à se poser</h3><ul>{res.questions.map((s, i) => <li key={i}>{s}</li>)}</ul></>}
          {res.truncated && <p className="muted small">Texte tronqué : seuls les 12 000 premiers caractères ont été analysés.</p>}
          {res.removed > 0 && <p className="muted small">{res.removed} élément(s) retiré(s) car contenant un chiffre absent du texte.</p>}
          <p className="muted small">Aide à la lecture, pas une évaluation formelle (type grille CONSORT ou GRADE). Lis toujours l'article complet.</p>
        </div>
      )}
    </section>
  )
}

/* ------------------------------------------------------------ veille */
export function Watch() {
  const [info, setInfo] = useState({ categories: [], followed: [] })
  const [days, setDays] = useState(30)
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => { api.watchGet().then(setInfo).catch((e) => setErr(e.message)) }, [])
  useEffect(() => {
    setBusy(true); setErr('')
    api.watchDigest(days).then(setData).catch((e) => setErr(e.message)).finally(() => setBusy(false))
  }, [days])

  async function toggle(cat) {
    const next = info.followed.includes(cat) ? info.followed.filter((c) => c !== cat) : [...info.followed, cat]
    try {
      const r = await api.watchSet(next)
      setInfo({ ...info, followed: r.followed })
      setBusy(true); setData(await api.watchDigest(days))
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }

  return (
    <section>
      <h1 className="portal-title">Ma veille</h1>
      <p className="muted">Choisis les spécialités que tu suis. Tu vois les articles récents de la plateforme, avec « ce que ça change en pratique ». Sans choix, tu vois tout.</p>
      <div className="cats">
        {info.categories.map((c) => <button key={c} className={info.followed.includes(c) ? 'on' : ''} onClick={() => toggle(c)}>{c}</button>)}
      </div>
      <label>Période{' '}
        <select value={days} onChange={(e) => setDays(Number(e.target.value))}>
          <option value={7}>7 derniers jours</option><option value={30}>30 derniers jours</option>
          <option value={90}>90 derniers jours</option><option value={3650}>Tout</option>
        </select>
      </label>
      {err && <p className="form-error" role="alert">{err}</p>}
      {busy && <p className="muted">Chargement…</p>}
      {data && !busy && data.items.length === 0 && <p className="admin-msg">Aucun article sur cette période pour ces spécialités.</p>}
      {data && !busy && data.items.map((a) => (
        <div key={a.id} className="admin-form">
          <span className="chip">{a.category}</span>
          <strong>{a.title}</strong>
          <small className="muted">{a.date}</small>
          <p>{a.summary}</p>
          {a.points.length > 0 && <><h3 className="small">Ce que ça change en pratique</h3><ul>{a.points.map((p, i) => <li key={i}>{p}</li>)}</ul></>}
        </div>
      ))}
      <p className="muted small">Cette veille couvre les articles publiés sur MedMind IA, pas l'ensemble de la littérature médicale.</p>
    </section>
  )
}

/* ------------------------------------------------------------ voix et darija */
export function Voice() {
  const [text, setText] = useState('')
  const [micLang, setMicLang] = useState('ar-MA')
  const [replyLang, setReplyLang] = useState('auto')
  const [turns, setTurns] = useState([])
  const [history, setHistory] = useState([])
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [note, setNote] = useState('')
  const [listening, setListening] = useState(false)
  const recRef = useRef(null)
  const SR = typeof window !== 'undefined' ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null
  useEffect(() => () => { recRef.current?.stop(); window.speechSynthesis?.cancel() }, [])

  function toggleMic() {
    if (recRef.current) { recRef.current.stop(); recRef.current = null; setListening(false); return }
    const r = new SR()
    r.lang = micLang; r.continuous = false; r.interimResults = false
    r.onresult = (e) => { let t = ''; for (let i = e.resultIndex; i < e.results.length; i++) t += e.results[i][0].transcript + ' '; setText((p) => (p + ' ' + t).trim()) }
    r.onend = () => { recRef.current = null; setListening(false) }
    r.onerror = () => { recRef.current = null; setListening(false) }
    r.start(); recRef.current = r; setListening(true)
  }

  function speak(t, arabic) {
    const synth = window.speechSynthesis
    if (!synth) { setNote('Ton navigateur ne sait pas lire à voix haute.'); return }
    synth.cancel(); setNote('')
    const voices = synth.getVoices()
    const prefix = arabic ? 'ar' : 'fr'
    const v = voices.find((x) => x.lang.toLowerCase().startsWith(prefix))
    if (arabic && !v) { setNote("Aucune voix arabe n'est installée sur cet appareil (Windows : Paramètres > Heure et langue > Voix). Le texte reste lisible."); return }
    const u = new SpeechSynthesisUtterance(plain(t))
    if (v) { u.voice = v; u.lang = v.lang } else u.lang = 'fr-FR'
    synth.speak(u)
  }

  async function send(e) {
    e.preventDefault()
    const m = text.trim()
    if (!m || busy) return
    setBusy(true); setErr(''); setNote('')
    try {
      const r = await api.voiceAsk(m, history, replyLang)
      setTurns((t) => [...t, { you: m, ...r }])
      setHistory((h) => [...h, { role: 'user', content: r.user_fr }, { role: 'assistant', content: r.answer_fr }].slice(-10))
      setText('')
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  return (
    <section>
      <h1 className="portal-title">Darija, arabe et voix</h1>
      <p className="muted">Écris ou dicte en darija, en arabe ou en français. Je traduis, j'analyse avec le copilote, puis je réponds dans ta langue. Pour une urgence, appelle les secours directement.</p>
      <div className="sim-log" role="log" aria-live="polite">
        {turns.map((t, i) => (
          <div key={i}>
            <div className="sim-msg student"><small>Toi</small><br />{t.you}</div>
            <p className="muted small">Ce que j'ai compris : « {t.user_fr} »</p>
            <div className={'sim-msg patient' + (t.emergency ? ' emerg' : '')} style={{ maxWidth: '100%' }}>
              <small>MedMind IA{t.niveau ? ' · niveau ' + t.niveau : ''}{t.specialite ? ' · ' + t.specialite : ''}</small><br />
              {t.answer_local && <div dir="rtl" lang="ar" style={{ whiteSpace: 'pre-wrap', fontSize: 16 }}>{plain(t.answer_local)}</div>}
              <div style={{ whiteSpace: 'pre-wrap', marginTop: t.answer_local ? 8 : 0 }} className={t.answer_local ? 'muted small' : ''}>{plain(t.answer_fr)}</div>
              {t.translation_warning && <p className="muted small">La traduction n'a pas pu être vérifiée (chiffres différents) : seule la version française est fiable.</p>}
              <div className="admin-row">
                {t.answer_local && <button className="btn-ghost" onClick={() => speak(t.answer_local, true)}>🔊 Écouter (arabe)</button>}
                <button className="btn-ghost" onClick={() => speak(t.answer_fr, false)}>🔊 Écouter (français)</button>
              </div>
            </div>
          </div>
        ))}
        {busy && <div className="sim-msg patient"><small>…</small></div>}
      </div>
      {err && <p className="form-error" role="alert">{err}</p>}
      {note && <p className="admin-msg" role="status">{note}</p>}
      <form className="admin-form" onSubmit={send}>
        <textarea rows="3" maxLength={800} value={text} onChange={(e) => setText(e.target.value)} placeholder="Ex : عندي وجع فالحلق من نهار الاثنين  /  3andi wja3 f l7elq…" />
        <div className="admin-row">
          <label>Réponse en{' '}
            <select value={replyLang} onChange={(e) => setReplyLang(e.target.value)}>
              <option value="auto">Même langue que moi</option><option value="darija">Darija</option>
              <option value="arabe">Arabe standard</option><option value="francais">Français</option>
            </select>
          </label>
          {SR && (
            <>
              <select value={micLang} onChange={(e) => setMicLang(e.target.value)} disabled={listening} aria-label="Langue de dictée">
                <option value="ar-MA">Dicter en arabe (Maroc)</option><option value="fr-FR">Dicter en français</option>
              </select>
              <button type="button" className="btn-ghost" onClick={toggleMic}>{listening ? '⏹ Arrêter' : '🎤 Dicter'}</button>
            </>
          )}
          <button className="primary" disabled={busy || !text.trim()}>Envoyer</button>
        </div>
        <small className="muted">Traduction automatique : elle peut contenir des erreurs, vérifie « Ce que j'ai compris ». La dictée passe par le service vocal de ton navigateur. Cette conversation n'est pas enregistrée.</small>
      </form>
    </section>
  )
}