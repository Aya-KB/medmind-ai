import { useEffect, useState } from 'react'
import { api } from './api'

const METRICS = {
  tension: { label: 'Tension', unit: 'mmHg', two: true, hint: 'Ex : 12 et 8 s\u2019écrivent 120 et 80' },
  glycemie: { label: 'Glycémie', unit: 'g/L', hint: 'Ex : 0,95' },
  poids: { label: 'Poids', unit: 'kg', hint: 'Ex : 72,5' },
  temperature: { label: 'Température', unit: '°C', hint: 'Ex : 37,8' },
  pouls: { label: 'Pouls au repos', unit: 'bpm', hint: 'Ex : 72' },
}
const STATUS = {
  normal: ['Dans les repères', '#1a7a45', '#e3f4ea'],
  haut: ['Au-dessus du repère', '#8a4b00', '#fdeedd'],
  bas: ['En dessous du repère', '#8a4b00', '#fdeedd'],
  urgent: ['À prendre au sérieux', '#a3170f', '#fde7e5'],
  info: ['Enregistré', '#0b4f4b', '#e3f1ef'],
}
const box = { background: '#fff', border: '1px solid #d5e3e1', borderRadius: 14, padding: '14px 16px' }
const fmt = (n) => (n == null ? '' : String(Math.round(n * 100) / 100).replace('.', ','))
const num = (s) => parseFloat(String(s).replace(',', '.'))
const day = (d) => new Date(d).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' })

function Chart({ items, two }) {
  if (items.length < 2) return <p className="muted small">Ajoute au moins deux mesures pour voir la courbe.</p>
  const W = 560, H = 170, P = 30
  const vals = items.flatMap((e) => (two && e.v2 != null ? [e.v1, e.v2] : [e.v1]))
  let lo = Math.min(...vals), hi = Math.max(...vals)
  if (hi - lo < 1e-9) { lo -= 1; hi += 1 }
  const pad = (hi - lo) * 0.15
  lo -= pad; hi += pad
  const x = (i) => P + (i * (W - 2 * P)) / (items.length - 1)
  const y = (v) => H - P - ((v - lo) / (hi - lo)) * (H - 2 * P)
  const line = (k) => items.map((e, i) => (e[k] == null ? '' : `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(e[k]).toFixed(1)}`)).join(' ')
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', maxWidth: 600 }} role="img" aria-label="Courbe de tes mesures">
      <path d={line('v1')} fill="none" stroke="#0f7d77" strokeWidth="2.5" />
      {two && <path d={line('v2')} fill="none" stroke="#7aa8a4" strokeWidth="2.5" strokeDasharray="5 4" />}
      {items.map((e, i) => <circle key={e.id} cx={x(i)} cy={y(e.v1)} r="3.5" fill="#0f7d77" />)}
      <text x={P} y={H - 8} fontSize="10" fill="#5b6f6c">{day(items[0].measured_at)}</text>
      <text x={W - P} y={H - 8} fontSize="10" fill="#5b6f6c" textAnchor="end">{day(items[items.length - 1].measured_at)}</text>
      <text x={4} y={y(hi - pad) + 4} fontSize="10" fill="#5b6f6c">{fmt(hi - pad)}</text>
      <text x={4} y={y(lo + pad) + 4} fontSize="10" fill="#5b6f6c">{fmt(lo + pad)}</text>
    </svg>
  )
}

function Journal() {
  const [metric, setMetric] = useState('tension')
  const [items, setItems] = useState([])
  const [f, setF] = useState({ v1: '', v2: '', moment: '', note: '', date: '' })
  const [last, setLast] = useState(null)
  const [err, setErr] = useState('')
  const m = METRICS[metric]

  async function load(k = metric) {
    try { setItems(await api.trackerList(k)) } catch (e) { setErr(e.message) }
  }
  useEffect(() => { setLast(null); setErr(''); load(metric) }, [metric])

  async function add(e) {
    e.preventDefault()
    setErr(''); setLast(null)
    try {
      const r = await api.trackerAdd({ metric, v1: num(f.v1), v2: m.two ? num(f.v2) : null, moment: f.moment, note: f.note, date: f.date })
      setLast(r)
      setF({ v1: '', v2: '', moment: '', note: '', date: '' })
      load()
    } catch (x) { setErr(x.message) }
  }
  async function del(id) {
    if (!window.confirm('Supprimer cette mesure ?')) return
    try { await api.trackerDelete(id); load() } catch (x) { setErr(x.message) }
  }
  const st = last ? STATUS[last.status] || STATUS.info : null
  const today = new Date().toISOString().slice(0, 10)

  return (
    <div style={{ display: 'grid', gap: 16 }}>
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {Object.entries(METRICS).map(([k, v]) => (
          <button key={k} className={metric === k ? 'chip on' : 'chip'} onClick={() => setMetric(k)}
                  style={{ cursor: 'pointer', fontWeight: metric === k ? 700 : 500 }}>{v.label}</button>
        ))}
      </div>

      <form className="admin-form" onSubmit={add} style={box}>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'end' }}>
          <label>{m.two ? 'Haute (systolique)' : m.label} ({m.unit})
            <input inputMode="decimal" value={f.v1} onChange={(e) => setF({ ...f, v1: e.target.value })} required style={{ width: 130 }} />
          </label>
          {m.two && (
            <label>Basse (diastolique)
              <input inputMode="decimal" value={f.v2} onChange={(e) => setF({ ...f, v2: e.target.value })} required style={{ width: 130 }} />
            </label>
          )}
          {metric === 'glycemie' && (
            <label>Moment
              <select value={f.moment} onChange={(e) => setF({ ...f, moment: e.target.value })}>
                <option value="">Non précisé</option>
                <option value="a_jeun">À jeun</option>
                <option value="apres_repas">Après un repas</option>
              </select>
            </label>
          )}
          <label>Date
            <input type="date" max={today} value={f.date} onChange={(e) => setF({ ...f, date: e.target.value })} />
          </label>
        </div>
        <label>Note (facultatif)
          <input maxLength={120} value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} placeholder="Ex : après le sport" />
        </label>
        <p className="muted small">{m.hint}. Laisse la date vide pour aujourd&apos;hui.</p>
        <button className="primary" disabled={!f.v1 || (m.two && !f.v2)}>Ajouter la mesure</button>
      </form>

      {err && <p className="form-error" role="alert">{err}</p>}
      {last && (
        <div style={{ ...box, background: st[2], borderColor: st[1] }}>
          <strong style={{ color: st[1] }}>{st[0]}</strong>
          <p style={{ margin: '4px 0 0' }}>{last.message}</p>
        </div>
      )}

      <div style={box}>
        <strong>Ta courbe : {m.label.toLowerCase()}</strong>
        <Chart items={items} two={m.two} />
      </div>

      <div style={box}>
        <strong>Historique</strong>
        {items.length === 0 ? <p className="muted small">Aucune mesure pour l&apos;instant.</p> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Date</th><th>Valeur</th><th>Repère</th><th /></tr></thead>
              <tbody>
                {[...items].reverse().slice(0, 30).map((e) => {
                  const s = STATUS[e.status] || STATUS.info
                  return (
                    <tr key={e.id}>
                      <td>{new Date(e.measured_at).toLocaleDateString('fr-FR')}</td>
                      <td>{fmt(e.v1)}{e.v2 != null ? ' / ' + fmt(e.v2) : ''} {m.unit}{e.moment === 'a_jeun' ? ' (à jeun)' : e.moment === 'apres_repas' ? ' (après repas)' : ''}{e.note ? ' · ' + e.note : ''}</td>
                      <td><span style={{ color: s[1], fontWeight: 600 }}>{s[0]}</span></td>
                      <td><button className="linklike" onClick={() => del(e.id)}>Supprimer</button></td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <p className="muted small">Repères indicatifs, pas un diagnostic. Une seule mesure ne suffit pas à conclure : parle de tes résultats à un médecin. En cas d&apos;urgence, appelle les secours (SAMU 141, 15).</p>
    </div>
  )
}

function Calculators() {
  const [which, setWhich] = useState('imc')
  const [v, setV] = useState({ poids: '', taille: '', age: '' })
  const [out, setOut] = useState(null)
  const set = (k) => (e) => { setV({ ...v, [k]: e.target.value }); setOut(null) }
  const pick = (k) => { setWhich(k); setOut(null) }

  function calc(e) {
    e.preventDefault()
    const p = num(v.poids), a = num(v.age)
    let t = num(v.taille)
    if (t > 0 && t < 3) t = t * 100  // 1,64 m -> 164 cm
    if (which === 'imc') {
      if (!(p >= 2 && p <= 400) || !(t >= 50 && t <= 250)) return setOut({ err: 'Indique un poids en kg (ex : 57) et une taille (ex : 164 ou 1,64).' })
      const imc = p / ((t / 100) ** 2)
      const cat = imc < 18.5 ? 'insuffisance pondérale' : imc < 25 ? 'poids dans la norme' : imc < 30 ? 'surpoids' : 'obésité'
      return setOut({ main: 'IMC : ' + fmt(imc), text: cat + ' (repères de l\u2019OMS pour adultes).', note: 'Ne s\u2019applique pas aux enfants, aux femmes enceintes ni aux sportifs très musclés. L\u2019IMC ne remplace pas l\u2019avis d\u2019un médecin.' })
    }
    if (which === 'eau') {
      if (!(p >= 2 && p <= 400)) return setOut({ err: 'Indique un poids en kg (ex : 57).' })
      return setOut({ main: 'Environ ' + fmt(p * 0.03) + ' à ' + fmt(p * 0.035) + ' litres d\u2019eau par jour', text: '(30 à 35 ml par kg).', note: 'Repère général. Il faut plus en cas de chaleur, de sport ou de fièvre. En cas de maladie du rein ou du cœur, demande l\u2019avis de ton médecin.' })
    }
    if (!(a >= 1 && a <= 100)) return setOut({ err: 'Indique ton âge en années (ex : 30).' })
    if (a < 10) return setOut({ err: 'Ce calcul concerne les adolescents et les adultes (à partir de 10 ans). Chez un enfant, le pouls normal est plus rapide : demande conseil à un médecin ou un pédiatre.' })
    setOut({ main: 'Fréquence cardiaque maximale théorique : ' + (220 - a) + ' battements par minute', text: '', note: 'Formule simple (220 moins l\u2019âge), indicative. Elle varie d\u2019une personne à l\u2019autre. Demande conseil à un médecin avant de reprendre un sport intense.' })
  }

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {[['imc', 'IMC'], ['eau', 'Besoin en eau'], ['fc', 'Fréquence cardiaque max']].map(([k, l]) => (
          <button key={k} type="button" className={which === k ? 'chip on' : 'chip'} onClick={() => pick(k)}
                  style={{ cursor: 'pointer', fontWeight: which === k ? 700 : 500 }}>{l}</button>
        ))}
      </div>
      <form className="admin-form" onSubmit={calc} style={box}>
        {(which === 'imc' || which === 'eau') && <label>Poids (kg)<input inputMode="decimal" value={v.poids} onChange={set('poids')} style={{ width: 140 }} /></label>}
        {which === 'imc' && <label>Taille (cm ou m)<input inputMode="decimal" value={v.taille} onChange={set('taille')} placeholder="164 ou 1,64" style={{ width: 140 }} /></label>}
        {which === 'fc' && <label>Âge (ans)<input inputMode="numeric" value={v.age} onChange={set('age')} style={{ width: 140 }} /></label>}
        <button className="primary" type="submit">Calculer</button>
      </form>
      {out?.err && <p className="form-error" role="alert">{out.err}</p>}
      {out && !out.err && (
        <div style={{ ...box, background: '#e3f1ef' }}>
          <strong>{out.main}</strong>{out.text ? ' : ' + out.text : ''}
          <p className="muted small">{out.note}</p>
        </div>
      )}
    </div>
  )
}

export default function Tracker() {
  const [tab, setTab] = useState('carnet')
  return (
    <section>
      <h1 className="portal-title">Mon carnet de santé</h1>
      <p className="muted">Note tes mesures et suis leur évolution, ou utilise un calculateur. Tes données restent privées.</p>
      <div style={{ display: 'flex', gap: 8, margin: '12px 0 16px' }}>
        <button className={tab === 'carnet' ? 'btn-solid' : 'btn-ghost'} onClick={() => setTab('carnet')}>Mon carnet</button>
        <button className={tab === 'calc' ? 'btn-solid' : 'btn-ghost'} onClick={() => setTab('calc')}>Calculateurs</button>
      </div>
      {tab === 'carnet' ? <Journal /> : <Calculators />}
    </section>
  )
}
