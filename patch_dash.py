import shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change :", path); return
    shutil.copy(p, str(p) + ".bak22")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

# 1. colonne last_seen (migration sure)
def db(t):
    if "ADD COLUMN last_seen" in t:
        return t
    add = ('        _migrate(c)\n'
           '        try:\n'
           '            c.execute("ALTER TABLE sessions ADD COLUMN last_seen TEXT")\n'
           '        except sqlite3.OperationalError:\n'
           '            pass\n')
    return t.replace("        _migrate(c)\n", add, 1)
edit("app/db.py", db)

# 2. routes admin
ROUTES = r'''


@router.get("/stats")
def stats(_: dict = Depends(require_admin)):
    from datetime import datetime, timedelta, timezone
    from app.db import connect
    now = datetime.now(timezone.utc)
    iso = lambda d: d.isoformat(timespec="seconds")
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today, d7 = iso(midnight), iso(now - timedelta(days=7))
    d14 = iso(midnight - timedelta(days=13))
    with connect() as c:
        one = lambda q, *a: c.execute(q, a).fetchone()[0]
        roles = {(r["role"] or "patient"): r["n"] for r in c.execute("SELECT role, COUNT(*) n FROM users GROUP BY role")}
        per_day = {r["d"]: r["n"] for r in c.execute(
            "SELECT substr(created_at,1,10) d, COUNT(*) n FROM messages WHERE role='user' AND created_at >= ? GROUP BY d", (d14,))}
        try:
            articles = one("SELECT COUNT(*) FROM articles")
        except Exception:
            articles = None
        data = {
            "users_total": one("SELECT COUNT(*) FROM users"),
            "roles": roles,
            "new_users_7d": one("SELECT COUNT(*) FROM users WHERE created_at >= ?", d7),
            "doctors_pending": one("SELECT COUNT(*) FROM users WHERE role='medecin' AND COALESCE(pro_verified,0)=0"),
            "conversations_total": one("SELECT COUNT(*) FROM conversations"),
            "conversations_today": one("SELECT COUNT(*) FROM conversations WHERE created_at >= ?", today),
            "questions_today": one("SELECT COUNT(*) FROM messages WHERE role='user' AND created_at >= ?", today),
            "questions_total": one("SELECT COUNT(*) FROM messages WHERE role='user'"),
            "emergencies_7d": one("SELECT COUNT(*) FROM messages WHERE role='assistant' AND created_at >= ? AND payload LIKE '%\"emergency\": true%'", d7),
            "emergencies_total": one("SELECT COUNT(*) FROM messages WHERE role='assistant' AND payload LIKE '%\"emergency\": true%'"),
            "active_sessions": one("SELECT COUNT(*) FROM sessions WHERE expires_at > ?", iso(now)),
            "articles": articles,
        }
    data["per_day"] = [{"day": (midnight - timedelta(days=i)).strftime("%Y-%m-%d"),
                        "n": per_day.get((midnight - timedelta(days=i)).strftime("%Y-%m-%d"), 0)}
                       for i in range(13, -1, -1)]
    return data


@router.get("/online")
def online(_: dict = Depends(require_admin)):
    from datetime import datetime, timedelta, timezone
    from app.db import connect
    now = datetime.now(timezone.utc)
    recent = (now - timedelta(minutes=5)).isoformat(timespec="seconds")
    with connect() as c:
        rows = c.execute(
            "SELECT u.id, u.name, u.email, u.role, s.created_at, COALESCE(s.last_seen, s.created_at) seen "
            "FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.expires_at > ? "
            "ORDER BY seen DESC LIMIT 100", (now.isoformat(timespec="seconds"),)).fetchall()
    return [{"id": r["id"], "name": r["name"], "email": r["email"], "role": r["role"] or "patient",
             "since": r["created_at"], "last_seen": r["seen"], "online": r["seen"] >= recent} for r in rows]
'''
edit("app/admin.py", lambda t: t if '"/stats"' in t else t.rstrip("\n") + "\n" + ROUTES)

# 3. api.js
def api(t):
    k = "adminDoctors: () => request('GET', '/api/admin/doctors'),"
    if "adminStats" in t:
        return t
    return t.replace(k, k + "\n  adminStats: () => request('GET', '/api/admin/stats'),\n  adminOnline: () => request('GET', '/api/admin/online'),", 1)
edit("frontend/src/api.js", api)

# 4. composant
DASH = r'''import { useEffect, useState } from 'react'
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
'''
Path("frontend/src/Dashboard.jsx").write_text(DASH, encoding="utf-8", newline="\n")
print("cree : Dashboard.jsx")
