import { useEffect, useState } from 'react'
import { api } from './api'
import { shrink } from './imageUtil'

const SLOT_FR = { matin: 'matin', midi: 'midi', soir: 'soir', coucher: 'au coucher' }
const HOURS = { matin: '0800', midi: '1230', soir: '2000', coucher: '2200' }
const STATUT_CLS = { 'bas': 'status-low', 'élevé': 'status-high', 'normal': 'status-ok' }

function icsText(items, start) {
  const d = start.replace(/-/g, '')
  const esc = (s) => String(s).replace(/[\\;,]/g, '\\$&').replace(/\n/g, ' ')
  const stamp = new Date().toISOString().replace(/[-:]/g, '').slice(0, 15) + 'Z'
  const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//MedMind IA//FR', 'CALSCALE:GREGORIAN']
  items.forEach((it, i) => {
    if (!it.slots.length || !it.days) return
    it.slots.forEach((s, j) => {
      lines.push('BEGIN:VEVENT', 'UID:medmind-' + Date.now() + '-' + i + '-' + j + '@medmind', 'DTSTAMP:' + stamp,
        'DTSTART:' + d + 'T' + HOURS[s] + '00', 'DURATION:PT15M', 'RRULE:FREQ=DAILY;COUNT=' + it.days,
        'SUMMARY:' + esc('Prendre ' + it.nom + (it.dosage ? ' ' + it.dosage : '')), 'END:VEVENT')
    })
  })
  lines.push('END:VCALENDAR')
  return lines.join('\r\n')
}

function download(text, name, type) {
  const url = URL.createObjectURL(new Blob([text], { type }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

/* ------------------------------------------------------------ ordonnance */
export function Rx({ initialFile }) {
  const [rows, setRows] = useState(null)
  const [plan, setPlan] = useState(null)
  const [err, setErr] = useState('')
  const [info, setInfo] = useState('')
  const [busy, setBusy] = useState(false)
  const [start, setStart] = useState(() => new Date().toISOString().slice(0, 10))
  const empty = () => ({ nom: '', dosage: '', posologie: '', duree: '' })
  useEffect(() => { if (initialFile) pick(null, initialFile) }, []) // eslint-disable-line
  const set = (i, k) => (e) => setRows(rows.map((r, j) => (j === i ? { ...r, [k]: e.target.value } : r)))

  async function pick(e, given) {
    const f = given || e?.target?.files?.[0]
    if (e?.target) e.target.value = ''
    if (!f) return
    setBusy(true); setErr(''); setInfo(''); setPlan(null); setRows(null)
    try {
      const r = await api.rxRead(await shrink(f))
      setRows(r.items.length ? r.items : [empty()])
      setInfo(r.items.length
        ? 'Voici ce que j\u2019ai lu. Vérifie chaque ligne avec ton ordonnance et corrige ce qui est faux avant de valider.'
        : 'Je n\u2019ai rien pu lire. Refais une photo plus nette, ou saisis les médicaments à la main.')
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  async function validate() {
    setBusy(true); setErr(''); setPlan(null)
    try { setPlan(await api.rxPlan(rows.filter((r) => r.nom.trim()))) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  const schedulable = plan ? plan.items.filter((it) => it.slots.length && it.days) : []

  return (
    <section>
      <h1 className="portal-title">Ordonnance</h1>
      <p className="muted">Photographie ton ordonnance. Je recopie ce qui est écrit, tu vérifies, puis je te montre les notices trouvées, un planning de prises et des questions pour ton pharmacien. Je ne change jamais une dose.</p>
      <div className="admin-form">
        <label className="btn-ghost file-btn">
          📷 Photographier l&apos;ordonnance
          <input type="file" accept="image/*" capture="environment" hidden onChange={pick} disabled={busy} />
        </label>
        <small className="muted">La photo est envoyée à un service d&apos;IA pour être lue, puis supprimée : MedMind IA ne la conserve pas. Tu peux aussi <button type="button" className="linklike" onClick={() => { setRows([empty()]); setPlan(null); setInfo('') }}>saisir les médicaments à la main</button>.</small>
      </div>
      {err && <p className="form-error" role="alert">{err}</p>}
      {info && <p className="admin-msg" role="status">{info}</p>}

      {rows && (
        <div className="admin-form">
          <div className="table-wrap">
            <table>
              <thead><tr><th>Médicament</th><th>Dosage</th><th>Comment le prendre</th><th>Durée</th><th /></tr></thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i}>
                    <td><input value={r.nom} maxLength={80} onChange={set(i, 'nom')} aria-label="Médicament" /></td>
                    <td><input value={r.dosage} maxLength={60} onChange={set(i, 'dosage')} aria-label="Dosage" /></td>
                    <td><input value={r.posologie} maxLength={120} onChange={set(i, 'posologie')} placeholder="ex : matin et soir" aria-label="Posologie" /></td>
                    <td><input value={r.duree} maxLength={60} onChange={set(i, 'duree')} placeholder="ex : 7 jours" aria-label="Durée" /></td>
                    <td><button type="button" className="danger-link" onClick={() => setRows(rows.filter((_, j) => j !== i))}>Retirer</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="admin-row">
            <button type="button" className="btn-ghost" onClick={() => setRows([...rows, empty()])}>+ Ajouter une ligne</button>
            <button type="button" className="primary" onClick={validate} disabled={busy || !rows.some((r) => r.nom.trim())}>{busy ? 'Un instant…' : 'Valider et voir le détail'}</button>
          </div>
        </div>
      )}

      {plan && (
        <div className="fc-result">
          <h2>Ton ordonnance, ligne par ligne</h2>
          {plan.items.map((it, i) => (
            <div key={i} className="rx-item">
              <strong>{it.nom}</strong> {it.dosage && <span className="chip">{it.dosage}</span>}
              <p className="small">{it.posologie || 'Posologie non précisée'}{it.duree ? ' · ' + it.duree : ''}</p>
              {it.slots.length > 0 && <p className="small">Prises comprises : <strong>{it.slots.map((s) => SLOT_FR[s]).join(', ')}</strong>{it.days ? ' pendant ' + it.days + ' jour(s)' : ''}. Vérifie que c&apos;est bien ce que dit ton ordonnance.</p>}
              {it.passages.found ? (
                <details>
                  <summary>Passages de notice trouvés ({it.passages.hits.length})</summary>
                  {it.passages.hits.map((h, k) => <blockquote key={k}>{h.passage}<small className="muted"> {h.source}{h.page ? ', p. ' + h.page : ''}</small></blockquote>)}
                </details>
              ) : <p className="muted small">Aucune notice de la plateforme ne mentionne ce médicament : lis la notice de la boîte.</p>}
            </div>
          ))}

          <h3>Interactions citées dans les notices</h3>
          {plan.interactions.length ? plan.interactions.map((x, i) => (
            <blockquote key={i}><strong>{x.a}</strong> et <strong>{x.b}</strong> : la notice de {x.a} cite {x.b}. « {x.passage} »<small className="muted"> {x.source}{x.page ? ', p. ' + x.page : ''}</small></blockquote>
          )) : <p className="small">Aucune interaction citée dans les notices de la plateforme. Cela ne veut pas dire qu&apos;il n&apos;y en a pas : ma base est incomplète. Demande à ton pharmacien.</p>}

          <h3>Questions à poser à ton pharmacien ou à ton médecin</h3>
          <ul>{plan.questions.map((q, i) => <li key={i}>{q}</li>)}</ul>

          {schedulable.length > 0 && (
            <>
              <h3>Rappels dans ton calendrier</h3>
              <div className="admin-row">
                <label>À partir du <input type="date" value={start} onChange={(e) => setStart(e.target.value)} /></label>
                <button type="button" className="btn-ghost" onClick={() => download(icsText(schedulable, start), 'prises-medicaments.ics', 'text/calendar')}>Télécharger le calendrier (.ics)</button>
              </div>
              <small className="muted">Heures par défaut : matin 8 h, midi 12 h 30, soir 20 h, coucher 22 h. Modifie-les dans ton calendrier.</small>
            </>
          )}
          <p className="muted small">Ce récapitulatif reprend ce que tu as confirmé. Ce n&apos;est ni une ordonnance ni un avis médical : ne change jamais une dose sans ton médecin ou ton pharmacien.</p>
        </div>
      )}
    </section>
  )
}

/* ------------------------------------------------------------ bilan en photo */
export function LabsPhoto({ onChanged, initialFile }) {
  const [rows, setRows] = useState(null)
  const [res, setRes] = useState(null)
  const [err, setErr] = useState('')
  const [info, setInfo] = useState('')
  const [busy, setBusy] = useState(false)
  const empty = () => ({ nom: '', valeur: '', unite: '', ref_min: '', ref_max: '' })
  useEffect(() => { if (initialFile) pick(null, initialFile) }, []) // eslint-disable-line
  const set = (i, k) => (e) => setRows(rows.map((r, j) => (j === i ? { ...r, [k]: e.target.value } : r)))
  const num = (v) => { const x = parseFloat(String(v).replace(',', '.')); return Number.isFinite(x) ? x : null }

  async function pick(e, given) {
    const f = given || e?.target?.files?.[0]
    if (e?.target) e.target.value = ''
    if (!f) return
    setBusy(true); setErr(''); setInfo(''); setRes(null); setRows(null)
    try {
      const r = await api.labsRead(await shrink(f))
      setRows(r.rows.length ? r.rows.map((x) => ({ nom: x.nom, valeur: String(x.valeur), unite: x.unite, ref_min: x.ref_min ?? '', ref_max: x.ref_max ?? '' })) : [empty()])
      setInfo(r.rows.length
        ? 'Voici ce que j\u2019ai lu. Compare chaque ligne avec ton bilan, surtout les chiffres et les normes, et corrige avant de valider.'
        : 'Je n\u2019ai rien pu lire. Refais une photo plus nette (page à plat, sans reflet), ou saisis les valeurs à la main.')
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  async function confirm() {
    const payload = []
    for (const r of rows) {
      if (!r.nom.trim() && r.valeur === '') continue
      const v = num(r.valeur)
      if (!r.nom.trim() || v === null) { setErr('Chaque ligne doit avoir un nom et une valeur numérique.'); return }
      payload.push({ nom: r.nom.trim(), valeur: v, unite: r.unite.trim(), ref_min: num(r.ref_min), ref_max: num(r.ref_max) })
    }
    if (!payload.length) { setErr('Ajoute au moins une analyse.'); return }
    setBusy(true); setErr('')
    try { setRes(await api.labsConfirm(payload)); setRows(null); setInfo(''); onChanged && onChanged() } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  return (
    <section>
      <h1 className="portal-title">Bilan en photo</h1>
      <p className="muted">Photographie ton bilan d&apos;analyses. Je recopie les valeurs et les normes imprimées, tu les vérifies, puis je les compare aux normes de ton document et je te les explique.</p>
      <div className="admin-form">
        <label className="btn-ghost file-btn">
          📷 Photographier le bilan
          <input type="file" accept="image/*" capture="environment" hidden onChange={pick} disabled={busy} />
        </label>
        <small className="muted">La photo est envoyée à un service d&apos;IA pour être lue, puis supprimée. Les valeurs confirmées sont enregistrées dans ton historique et ta frise (supprimées selon ton réglage d&apos;oubli programmé). Tu peux aussi <button type="button" className="linklike" onClick={() => { setRows([empty()]); setRes(null); setInfo('') }}>saisir les valeurs à la main</button>.</small>
      </div>
      {err && <p className="form-error" role="alert">{err}</p>}
      {info && <p className="admin-msg" role="status">{info}</p>}

      {rows && (
        <div className="admin-form">
          <div className="table-wrap">
            <table>
              <thead><tr><th>Analyse</th><th>Valeur</th><th>Unité</th><th>Norme min</th><th>Norme max</th><th /></tr></thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i}>
                    <td><input value={r.nom} maxLength={80} onChange={set(i, 'nom')} aria-label="Analyse" /></td>
                    <td><input value={r.valeur} inputMode="decimal" onChange={set(i, 'valeur')} aria-label="Valeur" /></td>
                    <td><input value={r.unite} maxLength={20} onChange={set(i, 'unite')} aria-label="Unité" /></td>
                    <td><input value={r.ref_min} inputMode="decimal" onChange={set(i, 'ref_min')} aria-label="Norme minimale" /></td>
                    <td><input value={r.ref_max} inputMode="decimal" onChange={set(i, 'ref_max')} aria-label="Norme maximale" /></td>
                    <td><button type="button" className="danger-link" onClick={() => setRows(rows.filter((_, j) => j !== i))}>Retirer</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="admin-row">
            <button type="button" className="btn-ghost" onClick={() => setRows([...rows, empty()])}>+ Ajouter une ligne</button>
            <button type="button" className="primary" onClick={confirm} disabled={busy}>{busy ? 'Un instant…' : 'Confirmer et analyser'}</button>
          </div>
          <small className="muted">Laisse la norme vide si elle n&apos;est pas écrite sur ton bilan : l&apos;analyse sera alors marquée « inconnu ».</small>
        </div>
      )}

      {res && (
        <div className="fc-result">
          <h2>{res.nb_anormales} valeur(s) hors des normes de ton document</h2>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Analyse</th><th>Résultat</th><th>Norme</th><th>Statut</th></tr></thead>
              <tbody>
                {res.valeurs.map((v, i) => (
                  <tr key={i}>
                    <td>{v.nom}</td><td>{String(+v.valeur.toFixed(3))} {v.unite}</td><td>{v.norme}</td>
                    <td><span className={'status ' + (STATUT_CLS[v.statut] || 'status-unknown')}>{v.statut}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <h3>Explication</h3>
          <p style={{ whiteSpace: 'pre-wrap' }}>{res.explication}</p>
          <p className="muted small">{res.avertissement}</p>
          <p className="admin-msg">Bilan ajouté à ton historique (« Analyse de bilan (photo) ») et à ta frise <strong>Mes bilans</strong>.</p>
        </div>
      )}
    </section>
  )
}