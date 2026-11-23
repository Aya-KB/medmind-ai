import { useEffect, useState } from 'react'
import { api } from './api'

const ROLE = { patient: 'Patient', etudiant: 'Étudiant', medecin: 'Médecin', admin: 'Admin' }
const card = { background: '#fff', border: '1px solid #d5e3e1', borderRadius: 14, padding: '14px 16px' }

function Stat({ label, value, hint }) {
  return (
    <div style={card}>
      <div style={{ fontSize: '1.7rem', fontWeight: 700, color: '#0f7d77' }}>{value ?? '–'}</div>
      <div style={{ fontWeight: 600 }}>{label}</div>
      {hint && <div className="muted small">{hint}</div>}
    </div>
  )
}

function Bars({ data }) {
  const max = Math.max(1, ...data.map((d) => d.n))
  const w = 28
  return (
    <svg viewBox={`0 0 ${data.length * w} 130`} style={{ width: '100%', maxWidth: 560 }} role="img" aria-label="Questions par jour">
      {data.map((d, i) => {
        const h = Math.round((d.n / max) * 90)
        return (
          <g key={d.day}>
            <rect x={i * w + 4} y={100 - h} width={w - 8} height={h} rx="4" fill="#0f7d77" />
            <text x={i * w + w / 2} y={96 - h} fontSize="9" textAnchor="middle" fill="#5b6f6c">{d.n || ''}</text>
            <text x={i * w + w / 2} y={118} fontSize="8" textAnchor="middle" fill="#5b6f6c">{d.day.slice(8)}</text>
          </g>
        )
      })}
    </svg>
  )
}

export default function Dashboard() {
  const [s, setS] = useState(null)
  const [users, setUsers] = useState([])
  const [err, setErr] = useState('')

  async function load() {
    try {
      const [a, b] = await Promise.all([api.adminStats(), api.adminOnline()])
      setS(a); setUsers(b); setErr('')
    } catch (e) { setErr(e.message) }
  }
  useEffect(() => { load(); const t = setInterval(load, 30000); return () => clearInterval(t) }, [])

  if (err) return <p className="admin-msg error">{err}</p>
  if (!s) return <p className="muted">Chargement…</p>
  const online = users.filter((u) => u.online)
  const fmt = (d) => new Date(d).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })

  return (
    <div style={{ display: 'grid', gap: 18 }}>
      <div style={{ display: 'grid', gap: 12, gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))' }}>
        <Stat label="Utilisateurs" value={s.users_total} hint={`+${s.new_users_7d} sur 7 jours`} />
        <Stat label="En ligne (5 min)" value={online.length} hint={`${s.active_sessions} sessions ouvertes`} />
        <Stat label="Questions aujourd'hui" value={s.questions_today} hint={`${s.questions_total} au total`} />
        <Stat label="Conversations" value={s.conversations_total} hint={`${s.conversations_today} aujourd'hui`} />
        <Stat label="Urgences détectées" value={s.emergencies_7d} hint={`7 jours · ${s.emergencies_total} au total`} />
        <Stat label="Médecins à vérifier" value={s.doctors_pending} />
        <Stat label="Articles" value={s.articles} />
      </div>

      <div style={card}>
        <strong>Répartition des comptes</strong>
        <p className="small">{Object.entries(s.roles).map(([r, n]) => `${ROLE[r] || r} : ${n}`).join(' · ')}</p>
        <strong>Questions posées, 14 derniers jours</strong>
        <Bars data={s.per_day} />
      </div>

      <div style={card}>
        <strong>Utilisateurs connectés</strong>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Nom</th><th>E-mail</th><th>Rôle</th><th>Connecté depuis</th><th>Dernière activité</th><th /></tr></thead>
            <tbody>
              {users.map((u, i) => (
                <tr key={i}>
                  <td>{u.name || '–'}</td><td>{u.email}</td><td>{ROLE[u.role] || u.role}</td>
                  <td>{fmt(u.since)}</td><td>{fmt(u.last_seen)}</td>
                  <td>{u.online ? <span style={{ color: '#1a9a4a', fontWeight: 600 }}>● en ligne</span> : <span className="muted">inactif</span>}</td>
                </tr>
              ))}
              {users.length === 0 && <tr><td colSpan="6" className="muted">Aucune session ouverte.</td></tr>}
            </tbody>
          </table>
        </div>
        <p className="muted small">Confidentialité : le tableau de bord n'affiche que des chiffres et des comptes, jamais le contenu des conversations.</p>
      </div>
    </div>
  )
}
