import { useEffect, useState } from 'react'
import { api } from './api'
import { shrink } from './imageUtil'

function Result({ r, onPick }) {
  return (
    <div className="fc-result">
      {r.known && (
        <div className="admin-msg">
          <strong>Médicament reconnu :</strong> {r.known.nom}
          {r.known.substance && r.known.substance.toLowerCase() !== r.known.nom.toLowerCase() ? <> · substance : <strong>{r.known.substance}</strong></> : null}
          {r.known.classe ? <> · classe : {r.known.classe}</> : null}
          {r.via ? <><br /><small>Passages cherchés sous la substance « {r.via} ».</small></> : null}
        </div>
      )}
      {r.found ? (
        <>
          <h3>Passages trouvés pour « {r.name} »</h3>
          {r.hits.map((h, i) => (
            <blockquote key={i}>{h.passage}<small className="muted"> {h.source}{h.page ? ', p. ' + h.page : ''}</small></blockquote>
          ))}
        </>
      ) : (
        <>
          {r.known && r.general ? (
            <>
              <p>{r.general}</p>
              <p className="muted small">Information générale, pas une notice. Pour la dose et les précautions, lis la notice de la boîte ou demande à ton pharmacien.</p>
            </>
          ) : (
            <p>{r.known
              ? <>Je reconnais ce médicament, mais je n&apos;ai pas d&apos;explication fiable à te donner.</>
              : <>Je ne reconnais pas « {r.name} » dans ma liste de médicaments.</>} Lis la notice de la boîte ou demande à ton pharmacien.</p>
          )}
          {!r.known && r.proches && r.proches.length > 0 && (
            <p className="small">Tu voulais peut-être : {r.proches.map((n) => <button key={n} type="button" className="chip chip-btn" onClick={() => onPick(n)}>{n}</button>)}</p>
          )}
        </>
      )}
    </div>
  )
}

export default function Drug({ initialFile }) {
  const [name, setName] = useState('')
  const [sugg, setSugg] = useState([])
  const [classes, setClasses] = useState([])
  const [classe, setClasse] = useState('')
  const [src, setSrc] = useState(null)
  const [open, setOpen] = useState(false)
  const [results, setResults] = useState(null)
  const [read, setRead] = useState(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => { if (initialFile) scan(null, initialFile) }, []) // eslint-disable-line

  useEffect(() => { api.drugSuggest('', '').then((r) => { setClasses(r.classes); setSrc(r.source || null) }).catch(() => {}) }, [])
  useEffect(() => {
    const q = name.trim()
    if (q.length < 2 && !classe) { setSugg([]); return }
    const t = setTimeout(() => {
      api.drugSuggest(q, classe).then((r) => setSugg(r.items)).catch(() => setSugg([]))
    }, 200)
    return () => clearTimeout(t)
  }, [name, classe])

  async function run(n) {
    const q = (n ?? name).trim()
    if (q.length < 3) return
    setBusy(true); setErr(''); setResults(null); setRead(null); setOpen(false)
    try { setResults([await api.drugLookup(q)]) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  async function scan(e, given) {
    const f = given || e?.target?.files?.[0]
    if (e?.target) e.target.value = ''
    if (!f) return
    setBusy(true); setErr(''); setResults(null); setRead(null)
    try {
      const r = await api.drugScan(await shrink(f))
      setRead(r.names)
      setResults(r.results)
      if (r.names[0]) setName(r.names[0])
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }

  return (
    <section>
      <h1 className="portal-title">Médicament</h1>
      <p className="muted">Tape un nom pour voir des suggestions, filtre par classe, ou photographie la boîte. Je cherche ensuite ce nom dans les notices de la plateforme et je te montre les passages, sans rien ajouter de moi.</p>
      <form className="admin-form" onSubmit={(e) => { e.preventDefault(); run() }}>
        <div className="admin-row">
          <div className="sugg-wrap">
            <input value={name} maxLength={60} autoComplete="off" placeholder="Nom du médicament ou de la substance"
                   onChange={(e) => { setName(e.target.value); setOpen(true) }} onFocus={() => setOpen(true)}
                   onKeyDown={(e) => { if (e.key === 'Escape') setOpen(false) }} />
            {open && sugg.length > 0 && (
              <ul className="sugg-list" role="listbox">
                {sugg.map((s, i) => (
                  <li key={i}>
                    <button type="button" className="sugg-item" onMouseDown={(e) => e.preventDefault()}
                            onClick={() => { setName(s.nom); run(s.nom) }}>
                      <strong>{s.nom}</strong>
                      <small className="muted">{[s.substance && s.substance !== s.nom ? s.substance : '', s.classe].filter(Boolean).join(' · ')}</small>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <select value={classe} onChange={(e) => { setClasse(e.target.value); setOpen(true) }} aria-label="Filtrer par classe">
            <option value="">Toutes les classes</option>
            {classes.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <button className="primary" disabled={busy || name.trim().length < 3}>{busy ? 'Recherche…' : 'Chercher'}</button>
          <label className="btn-ghost file-btn">
            📷 Photographier la boîte
            <input type="file" accept="image/*" capture="environment" hidden onChange={scan} disabled={busy} />
          </label>
        </div>
        <small className="muted">La photo est envoyée à un service d&apos;IA pour lire le nom, puis supprimée : MedMind IA ne la conserve pas.</small>
      </form>
      {src && <p className="muted small">Liste de médicaments : {src.source}, mise à jour du {src.date}. Elle vient de France : la disponibilité au Maroc peut différer.</p>}
      {err && <p className="form-error" role="alert">{err}</p>}
      {read && read.length === 0 && <p className="admin-msg">Je n&apos;ai pas réussi à lire un nom sur la photo. Rapproche-toi, évite les reflets, ou tape le nom.</p>}
      {read && read.length > 0 && <p className="admin-msg">Nom lu sur la boîte : <strong>{read.join(', ')}</strong>. La lecture peut être fausse : vérifie-la, et corrige le nom ci-dessus si besoin.</p>}
      {results && results.map((r, i) => <Result key={i} r={r} onPick={(n) => { setName(n); run(n) }} />)}
      <p className="muted small">Extraits de documents, pas un conseil médical. Ne change jamais un traitement sans l&apos;avis de ton médecin ou de ton pharmacien.</p>
    </section>
  )
}