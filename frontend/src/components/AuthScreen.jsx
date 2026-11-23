import { useState } from 'react'
import { api } from '../api'
import { LogoMark } from './Logo'

const FEATURES = [
  'Orientation vers le bon médecin',
  'Lecture de tes bilans, avec les normes du document',
  'Une mémoire que tu contrôles',
]

// Courbe de battement de cœur répétée (pathLength normalisé pour animer le tracé)
const ECG = 'M0 60 H70 L84 60 L98 34 L112 92 L128 14 L144 84 L158 60 H280 L294 60 L308 34 L322 92 L338 14 L354 84 L368 60 H490 L504 60 L518 34 L532 92 L548 14 L564 84 L578 60 H600'

export default function AuthScreen({ onAuth }) {
  const [mode, setMode] = useState('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [consent, setConsent] = useState(false)
  const [role, setRole] = useState('patient')
  const [error, setError] = useState('')
  const [errorKey, setErrorKey] = useState(0)
  const [busy, setBusy] = useState(false)
  const register = mode === 'register'

  function fail(message) {
    setError(message)
    setErrorKey((k) => k + 1) // relance l'animation même si le message est identique
  }

  async function submit(e) {
    e.preventDefault()
    if (busy) return
    setError('')
    if (register && !consent) {
      fail('Tu dois accepter les conditions pour créer un compte.')
      return
    }
    setBusy(true)
    try {
      const data = register
        ? await api.register({ email, password, name, consent, role })
        : await api.login(email, password)
      onAuth(data.user)
    } catch (err) {
      fail(err.status ? err.message : "Impossible de joindre le serveur. Vérifie que l'API tourne.")
    } finally {
      setBusy(false)
    }
  }

  function switchMode(next) {
    setMode(next)
    setError('')
  }

  return (
    <main className="auth">
      <section className="auth-art" aria-hidden="true">
        <div className="blob b1" /><div className="blob b2" /><div className="blob b3" />
        <div className="art-inner">
          <div className="art-logo heartbeat"><LogoMark size={88} animated /></div>
          <h2>Ta santé, mieux comprise.</h2>
          <p>Un copilote qui t'oriente, t'explique tes analyses et garde le fil de tes conversations.</p>
          <ul className="art-features">
            {FEATURES.map((f) => (
              <li key={f}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                     strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12l5 5 9-10" /></svg>
                {f}
              </li>
            ))}
          </ul>
        </div>
        <svg className="ecg" viewBox="0 0 600 120" preserveAspectRatio="none">
          <path className="ecg-base" d={ECG} pathLength="100" />
          <path className="ecg-pulse" d={ECG} pathLength="100" />
        </svg>
      </section>

      <section className="auth-panel">
        <div className="auth-card" key={mode}>
          <div className="card-logo"><LogoMark size={52} animated /></div>
          <h1>{register ? 'Créer ton compte' : 'Content de te revoir'}</h1>
          <p className="auth-sub">
            {register
              ? 'Ton historique et ta mémoire seront enregistrés pour que MedMind IA te connaisse mieux.'
              : 'Connecte-toi pour retrouver tes conversations.'}
          </p>

          <form onSubmit={submit} noValidate>
            {register && (
              <label>
                Prénom (facultatif)
                <input type="text" value={name} onChange={(e) => setName(e.target.value)}
                       autoComplete="given-name" maxLength={60} />
              </label>
            )}
            <label>
              Adresse e-mail
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                     autoComplete="email" required />
            </label>
            <label>
              Mot de passe
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                     autoComplete={register ? 'new-password' : 'current-password'} required minLength={8} />
              {register && <span className="hint">8 caractères minimum</span>}
            </label>

            {register && (
              <label>
                Je suis
                <select value={role} onChange={(e) => setRole(e.target.value)}>
                  <option value="patient">Patient / grand public</option>
                  <option value="etudiant">Étudiant en médecine</option>
                  <option value="medecin">Médecin / professionnel de santé</option>
                </select>
                {role === 'medecin' && (
                  <span className="hint">Le contenu réservé aux professionnels sera activé après vérification de ton statut.</span>
                )}
              </label>
            )}

            {register && (
              <label className="check">
                <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
                <span>
                  J'ai compris que MedMind IA est un outil d'orientation et non un diagnostic. J'accepte que mes
                  conversations soient enregistrées dans mon historique, et je sais que je peux les supprimer à tout moment. Si j'utilise le micro ou la photo d'une boîte, l'audio ou l'image est envoyé à un service d'IA pour être traité, sans être conservé par MedMind IA.
                </span>
              </label>
            )}

            {error && <p className="form-error" role="alert" key={errorKey}>{error}</p>}

            <button type="submit" className="primary" disabled={busy || !email || !password}>
              {busy && <span className="spinner" aria-hidden="true" />}
              {busy ? 'Un instant...' : register ? 'Créer mon compte' : 'Se connecter'}
            </button>
          </form>

          <p className="auth-switch">
            {register ? 'Tu as déjà un compte ?' : 'Pas encore de compte ?'}{' '}
            <button type="button" className="linklike" onClick={() => switchMode(register ? 'login' : 'register')}>
              {register ? 'Se connecter' : 'Créer un compte'}
            </button>
          </p>
        </div>
        <p className="auth-foot">MedMind IA ne remplace pas un médecin. En cas d'urgence, appelle les secours.</p>
      </section>
    </main>
  )
}
