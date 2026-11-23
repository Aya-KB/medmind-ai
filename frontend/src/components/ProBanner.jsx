import { useEffect, useState } from 'react'
import { api } from '../api'

export default function ProBanner() {
  const [st, setSt] = useState(null)
  const [no, setNo] = useState('')
  const [msg, setMsg] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => { api.proStatus().then(setSt).catch(() => {}) }, [])
  if (!st || st.verified) return null

  async function send(e) {
    e.preventDefault()
    setBusy(true); setMsg('')
    try {
      await api.proRequest(no)
      setSt({ ...st, license_no: no.trim() }); setNo('')
      setMsg('Demande envoyée : un administrateur va la vérifier.')
    } catch (x) { setMsg(x.message) } finally { setBusy(false) }
  }

  return (
    <div className="admin-msg pro-banner" role="status">
      <strong>Compte médecin en attente de validation.</strong>{' '}
      {st.license_no
        ? <>Ton numéro d&apos;inscription (<b>{st.license_no}</b>) sera vérifié par un administrateur. </>
        : <>Indique ton numéro d&apos;inscription à l&apos;Ordre pour accéder aux contenus réservés aux professionnels. </>}
      <form onSubmit={send} className="admin-row">
        <input value={no} maxLength={40} onChange={(e) => setNo(e.target.value)} placeholder={st.license_no ? 'Corriger mon numéro' : "Numéro d'inscription à l'Ordre"} />
        <button className="btn-solid" disabled={busy || no.trim().length < 3}>{busy ? 'Envoi…' : 'Envoyer'}</button>
      </form>
      {msg && <small>{msg}</small>}
      <small className="muted"> En attendant, tu as accès au contenu étudiant.</small>
    </div>
  )
}