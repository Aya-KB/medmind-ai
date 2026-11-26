import shutil
from pathlib import Path

def edit(path, fn):
    p = Path(path)
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    n = fn(t)
    if n == t:
        print("rien change :", path); return
    shutil.copy(p, str(p) + ".bak27")
    p.write_text(n, encoding="utf-8", newline="\n")
    print("applique :", path)

def create(path, text):
    p = Path(path)
    p.write_text(text, encoding="utf-8", newline="\n")
    print("cree :", path)

# ---------------------------------------------------------------- backend
create("app/directory.py", r'''"""Annuaire de contacts de santé : médecins vérifiés (base) + OpenStreetMap. Le modèle n'invente jamais un contact."""
import os
import re
import time

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import auth
from app.db import connect, now_iso
from app.guardrails.emergency import detecter_urgence, normaliser

router = APIRouter(prefix="/api/directory")
COUNTRY = os.getenv("DIRECTORY_COUNTRY", "Maroc")
UA = {"User-Agent": "MedMind-IA/1.0 (projet academique)"}
_cache = {}

ASK = ("Dans quelle ville cherches-tu ? Je n'utilise pas ta position sans ton accord : "
       "écris simplement le nom de la ville.")

# (motif sur texte normalisé, libellé, motif OpenStreetMap)
SPECS = [
    (r"cardio", "Cardiologie", "cardio"),
    (r"dermato", "Dermatologie", "dermat"),
    (r"pediatr", "Pédiatrie", "paed|pediat"),
    (r"gyneco|obstetri|sage femme", "Gynécologie", "gyn|obst"),
    (r"ophtalmo|oculiste", "Ophtalmologie", "ophth|ophtal"),
    (r"\borl\b|oto rhino", "ORL", "otolar"),
    (r"psychiatr", "Psychiatrie", "psychiat"),
    (r"neurolog", "Neurologie", "neuro"),
    (r"endocrin|diabetolog", "Endocrinologie-diabétologie", "endocr|diabet"),
    (r"pneumo", "Pneumologie", "pulmo|pneumo|respir"),
    (r"urolog", "Urologie", "urolog"),
    (r"rhumato", "Rhumatologie", "rheumat"),
    (r"gastro", "Gastro-entérologie", "gastro"),
    (r"generaliste|medecin de famille|medecin traitant", "Médecine générale", "general|family"),
]
VERB = re.compile(r"\b(cherch\w*|trouv\w*|besoin d\w*|recommand\w*|conseill\w*|propos\w*|donn\w*|contact\w*|adresse\w*|"
                  r"numero\w*|telephone|rendez vous|rdv|ou (?:est|puis|trouver|aller)|where|find|looking|need|nearest|proche)\b")
EXCL = re.compile(r"^(quand|pourquoi|c est quoi|qu est ce|quel est le role|quelle est la difference|what is|when should)")
CITY_RE = re.compile(r"\b(?:a|au|dans|pres de|autour de|sur|in|near|at|ville de)\s+([a-z][a-z -]{1,30}?)"
                     r"\s*(?:svp|stp|please|merci|s il vous plait)?\s*[?.!,]*\s*$")
BAD_CITY = re.compile(r"^(chez|moi|ici|la |le |les |un |une |mon |ma |mes |l )")


def ensure():
    with connect() as c:
        c.execute("CREATE TABLE IF NOT EXISTS providers (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                  "user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE, "
                  "specialty TEXT NOT NULL DEFAULT '', city TEXT NOT NULL DEFAULT '', "
                  "address TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '', "
                  "visible INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)")


def _target(norm):
    if re.search(r"pharmacie|pharmacy|pharmacien", norm):
        return "pharmacy", "Pharmacie", None, None
    if re.search(r"dentiste|dentist|dentaire", norm):
        return "dentist", "Dentiste", r"dent", None
    for pat, label, osm in SPECS:
        if re.search(pat, norm):
            return "doctor", label, pat, osm
    if re.search(r"hopital|hospital|clinique|clinic|urgences", norm):
        return "hospital", "Hôpital / clinique", None, None
    if re.search(r"medecin|docteur|doctor|cabinet", norm):
        return "doctor", "Médecin", None, None
    return None


def _city(norm):
    m = CITY_RE.search(norm)
    if not m:
        return None
    city = m.group(1).strip()
    if BAD_CITY.match(city) or len(city) < 3:
        return None
    return city.title()


def _internal(kind, pat, city):
    if kind not in ("doctor", "dentist"):
        return []
    ensure()
    with connect() as c:
        rows = c.execute("SELECT p.specialty, p.city, p.address, p.phone, u.name FROM providers p "
                         "JOIN users u ON u.id = p.user_id "
                         "WHERE p.visible = 1 AND u.pro_verified = 1 AND u.role = 'medecin'").fetchall()
    nc, out = normaliser(city), []
    for r in rows:
        rc = normaliser(r["city"])
        if not rc or (nc not in rc and rc not in nc):
            continue
        if pat and not re.search(pat, normaliser(r["specialty"])):
            continue
        name = r["name"] or "Médecin"
        out.append({"name": name if name.lower().startswith("dr") else "Dr " + name, "specialty": r["specialty"],
                    "address": r["address"], "city": r["city"], "phone": r["phone"],
                    "source": "verified", "lat": None, "lon": None})
    return out


def _osm(kind, spec_osm, city):
    key = (kind, spec_osm, normaliser(city))
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < 3600:
        return hit[1]
    try:
        g = httpx.get("https://nominatim.openstreetmap.org/search",
                      params={"q": f"{city}, {COUNTRY}", "format": "json", "limit": 1},
                      headers=UA, timeout=8).json()
        if not g:
            return []
        s, n, w, e = g[0]["boundingbox"]
        filt = {"pharmacy": '["amenity"="pharmacy"]',
                "hospital": '["amenity"~"^(hospital|clinic)$"]',
                "dentist": '["amenity"="dentist"]',
                "doctor": '["amenity"~"^(doctors|clinic)$"]'}[kind]
        if kind == "doctor" and spec_osm:
            filt += f'["healthcare:speciality"~"{spec_osm}",i]'
        q = f"[out:json][timeout:20];nwr{filt}({s},{w},{n},{e});out center 30;"
        data = httpx.post("https://overpass-api.de/api/interpreter", data={"data": q},
                          headers=UA, timeout=25).json()
    except Exception as ex:
        print("annuaire OSM :", type(ex).__name__, str(ex)[:120])
        return []
    items = []
    for el in data.get("elements", []):
        t = el.get("tags", {})
        name = t.get("name") or t.get("name:fr")
        if not name:
            continue
        ctr = el.get("center") or {}
        items.append({"name": name, "specialty": t.get("healthcare:speciality", "").replace(";", ", ").replace("_", " "),
                      "address": " ".join(x for x in (t.get("addr:housenumber"), t.get("addr:street")) if x),
                      "city": t.get("addr:city", city), "phone": t.get("phone") or t.get("contact:phone") or "",
                      "source": "osm", "lat": el.get("lat") or ctr.get("lat"), "lon": el.get("lon") or ctr.get("lon")})
    items.sort(key=lambda i: (not i["phone"], not i["address"]))
    items = items[:6]
    _cache[key] = (time.time(), items)
    return items


def _reply(answer, providers):
    return {"answer": answer, "emergency": False, "categories": [], "niveau": None, "specialite": None,
            "questions": [], "sources": [], "providers": providers, "smalltalk": True}


def directory_guard(messages):
    users = [m["content"] for m in messages if m["role"] == "user"]
    if not users:
        return None
    last = users[-1]
    if len(last) > 200 or detecter_urgence(last)["urgence"]:
        return None
    text = last
    prev = next((m["content"] for m in reversed(messages) if m["role"] == "assistant"), "")
    if prev.startswith(ASK[:30]) and len(users) >= 2 and len(last.split()) <= 4:
        text = users[-2] + " a " + last
    norm = normaliser(text)
    if EXCL.match(norm):
        return None
    tgt = _target(norm)
    if not tgt or not VERB.search(norm):
        return None
    kind, label, pat, osm = tgt
    city = _city(norm)
    if not city:
        return _reply(ASK, [])
    seen, items = set(), []
    for it in _internal(kind, pat, city) + _osm(kind, osm, city):
        k = normaliser(it["name"])
        if k not in seen:
            seen.add(k)
            items.append(it)
    items = items[:8]
    if not items:
        return _reply(f"Je n'ai trouvé aucun contact ({label.lower()}) à {city} dans mes sources. "
                      "Essaie une ville voisine ou demande à ton pharmacien, à ton médecin ou à ta mutuelle.", [])
    extra = " Je ne connais pas les pharmacies de garde du jour : appelle pour vérifier." if kind == "pharmacy" else ""
    return _reply(f"Voici des contacts ({label.lower()}) à {city}. Ce sont des informations publiques, pas une recommandation : "
                  "appelle pour confirmer les horaires et la disponibilité. Les fiches « Vérifié » viennent de médecins contrôlés "
                  "par MedMind IA ; les autres viennent d'OpenStreetMap et peuvent être incomplètes." + extra, items)


class ProfileReq(BaseModel):
    specialty: str = ""
    city: str = ""
    address: str = ""
    phone: str = ""
    visible: bool = False


def _doctor(user):
    if user.get("role") != "medecin":
        raise HTTPException(status_code=403, detail="Réservé aux médecins.")


@router.get("/me")
def me(user: dict = Depends(auth.current_user)):
    _doctor(user)
    ensure()
    with connect() as c:
        r = c.execute("SELECT specialty, city, address, phone, visible FROM providers WHERE user_id = ?", (user["id"],)).fetchone()
    d = dict(r) if r else {"specialty": "", "city": "", "address": "", "phone": "", "visible": 0}
    d["visible"] = bool(d["visible"])
    d["pro_verified"] = bool(user.get("pro_verified"))
    return d


@router.put("/me")
def save(req: ProfileReq, user: dict = Depends(auth.current_user)):
    _doctor(user)
    clean = lambda s, n: re.sub(r"[\x00-\x1f]", "", s).strip()[:n]
    sp, ci, ad, ph = clean(req.specialty, 80), clean(req.city, 60), clean(req.address, 160), clean(req.phone, 20)
    if ph and not re.fullmatch(r"[+0-9 .()-]{6,20}", ph):
        raise HTTPException(status_code=400, detail="Numéro de téléphone invalide.")
    if req.visible and not (sp and ci and ph):
        raise HTTPException(status_code=400, detail="Spécialité, ville et téléphone sont requis pour apparaître dans l'annuaire.")
    ensure()
    with connect() as c:
        c.execute("INSERT INTO providers (user_id, specialty, city, address, phone, visible, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?) "
                  "ON CONFLICT(user_id) DO UPDATE SET specialty=excluded.specialty, city=excluded.city, address=excluded.address, "
                  "phone=excluded.phone, visible=excluded.visible, updated_at=excluded.updated_at",
                  (user["id"], sp, ci, ad, ph, 1 if req.visible else 0, now_iso()))
    return {"ok": True}
''')

def orch(t):
    if "directory_guard" in t:
        return t
    call = "    from app.directory import directory_guard\n    dirr = directory_guard(messages)\n    if dirr:\n        return dirr\n"
    for a in ("    small = _smalltalk_guard_v2(messages)\n    if small:\n        return small\n",
              "    guard = _dose_guard(messages)\n    if guard:\n        return guard\n"):
        if a in t:
            return t.replace(a, a + call, 1)
    print("ECHEC : repere introuvable dans orchestrator.py")
    return t
edit("app/agents/orchestrator.py", orch)

def main_py(t):
    if "_directory" in t:
        return t
    t = t.replace("from app.polyglot import multilingual", "from app.polyglot import multilingual\nfrom app import directory as _directory", 1)
    t = t.replace("app.include_router(pro.router)", "app.include_router(pro.router)\napp.include_router(_directory.router)", 1)
    t = t.replace('"why", "suggestions", "polyglot")', '"why", "suggestions", "providers", "polyglot")', 1)
    return t
edit("app/api/main.py", main_py)

# ---------------------------------------------------------------- frontend
def api(t):
    k = "adminStats: () => request('GET', '/api/admin/stats'),"
    if "dirMe" in t or k not in t:
        return t
    return t.replace(k, k + "\n  dirMe: () => request('GET', '/api/directory/me'),\n  dirSave: (b) => request('PUT', '/api/directory/me', b),", 1)
edit("frontend/src/api.js", api)

create("frontend/src/components/ProviderCards.jsx", r'''import { useState } from 'react'

const box = { background: '#fff', border: '1px solid #d5e3e1', borderRadius: 14, padding: '12px 14px' }
const btn = { border: '1px solid #d5e3e1', background: '#fff', borderRadius: 10, padding: '5px 12px', fontSize: '0.85rem',
  cursor: 'pointer', color: '#17332f', textDecoration: 'none' }
const tel = (p) => (p || '').replace(/[^0-9+]/g, '')
const route = (p) => (p.lat && p.lon)
  ? `https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lon}`
  : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([p.name, p.address, p.city].filter(Boolean).join(' '))}`
const asText = (items) => items.map((p) => [p.name, p.specialty, [p.address, p.city].filter(Boolean).join(', '),
  p.phone && 'Tél : ' + p.phone].filter(Boolean).join('\n')).join('\n\n')

export default function ProviderCards({ items }) {
  const [done, setDone] = useState('')
  if (!items?.length) return null
  const text = asText(items)
  const mail = 'mailto:?subject=' + encodeURIComponent('Contacts de santé (MedMind IA)')
    + '&body=' + encodeURIComponent(text + '\n\nInformations à confirmer par téléphone.')
  async function copy() {
    try { await navigator.clipboard.writeText(text); setDone('Liste copiée') } catch { setDone('Copie impossible') }
  }
  return (
    <div style={{ display: 'grid', gap: 10, margin: '12px 0' }}>
      {items.map((p, i) => (
        <div key={i} style={box}>
          <div style={{ fontWeight: 700 }}>{p.name}</div>
          {p.specialty && <div className="small">{p.specialty}</div>}
          {(p.address || p.city) && <div className="small muted">{[p.address, p.city].filter(Boolean).join(', ')}</div>}
          <div className="small" style={{ margin: '4px 0 8px', color: p.source === 'verified' ? '#1a7a45' : '#8a6d1d' }}>
            {p.source === 'verified' ? '✓ Vérifié MedMind IA' : 'OpenStreetMap (à confirmer par téléphone)'}
          </div>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {p.phone && <a style={btn} href={'tel:' + tel(p.phone)}>📞 {p.phone}</a>}
            <a style={btn} href={route(p)} target="_blank" rel="noopener noreferrer">Itinéraire</a>
          </div>
        </div>
      ))}
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
        <button style={btn} onClick={copy}>Copier la liste</button>
        <a style={btn} href={mail}>Envoyer par e-mail</a>
        {navigator.share && <button style={btn} onClick={() => navigator.share({ title: 'Contacts de santé', text }).catch(() => {})}>Partager</button>}
        {done && <span className="small muted">{done}</span>}
      </div>
    </div>
  )
}
''')

create("frontend/src/DoctorProfile.jsx", r'''import { useEffect, useState } from 'react'
import { api } from './api'

const box = { background: '#fff', border: '1px solid #d5e3e1', borderRadius: 14, padding: '16px 18px', margin: '0 0 18px' }
const row = { display: 'grid', gap: 4, marginBottom: 10 }

export default function DoctorProfile() {
  const [f, setF] = useState(null)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  useEffect(() => { api.dirMe().then(setF).catch((e) => setErr(e.message)) }, [])
  if (err && !f) return null
  if (!f) return null
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  async function save() {
    setMsg(''); setErr('')
    try { await api.dirSave(f); setMsg('Fiche enregistrée.') } catch (e) { setErr(e.message) }
  }
  return (
    <section style={box}>
      <h2 style={{ marginTop: 0 }}>Ma fiche dans l'annuaire</h2>
      <p className="muted small">Les patients qui cherchent un médecin dans ta ville peuvent voir ces informations. Rien n'est affiché sans ton accord.</p>
      <label style={row}>Spécialité<input value={f.specialty} maxLength={80} onChange={set('specialty')} placeholder="Cardiologie" /></label>
      <label style={row}>Ville<input value={f.city} maxLength={60} onChange={set('city')} placeholder="Casablanca" /></label>
      <label style={row}>Adresse du cabinet<input value={f.address} maxLength={160} onChange={set('address')} /></label>
      <label style={row}>Téléphone<input value={f.phone} maxLength={20} onChange={set('phone')} placeholder="+212 6 00 00 00 00" /></label>
      <label style={{ display: 'flex', gap: 8, alignItems: 'flex-start', margin: '8px 0 12px' }}>
        <input type="checkbox" checked={f.visible} onChange={set('visible')} />
        <span className="small">J'accepte que ces informations soient communiquées aux patients qui demandent un contact (loi 09-08).</span>
      </label>
      <button className="btn-solid" onClick={save}>Enregistrer</button>
      {msg && <p className="small" style={{ color: '#1a7a45' }}>{msg}</p>}
      {err && <p className="small" style={{ color: '#b3261e' }}>{err}</p>}
    </section>
  )
}
''')

edit("frontend/src/components/MessageView.jsx", lambda t: t if "ProviderCards" in t else
     t.replace("import { renderText } from '../utils'", "import { renderText } from '../utils'\nimport ProviderCards from './ProviderCards'", 1)
      .replace("{m.specialite && m.niveau !== 1 && (", "<ProviderCards items={m.providers} />\n        {m.specialite && m.niveau !== 1 && (", 1))

edit("frontend/src/Portal.jsx", lambda t: t if "DoctorProfile" in t else
     t.replace("export default function Portal(", "import DoctorProfile from './DoctorProfile'\n\nexport default function Portal(", 1)
      .replace("{user.role === 'medecin' && !user.pro_verified && <ProBanner />}",
               "{user.role === 'medecin' && !user.pro_verified && <ProBanner />}\n        {user.role === 'medecin' && user.pro_verified && <DoctorProfile />}", 1))
