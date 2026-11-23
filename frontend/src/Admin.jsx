
import { useEffect, useState } from 'react'
import { api } from './api'
import { LogoMark } from './components/Logo'
import Dashboard from './Dashboard'

const emptyArticle = {
  title: '',
  category: '',
  summary: '',
  audience: 'public',
  read_min: 3,
  body: '',
}

export default function Admin({ onBack }) {
  const [tab, setTab] = useState('dashboard')
  const [articles, setArticles] = useState([])
  const [doctors, setDoctors] = useState([])
  const [form, setForm] = useState(emptyArticle)
  const [editing, setEditing] = useState(null)
  const [showForm, setShowForm] = useState(false)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function loadArticles() {
    setArticles(await api.adminArticles())
  }

  async function loadDoctors() {
    setDoctors(await api.adminDoctors())
  }

  async function loadAll() {
    setLoading(true)
    setError('')
    try {
      await Promise.all([loadArticles(), loadDoctors()])
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  function startNew() {
    setForm(emptyArticle)
    setEditing(null)
    setShowForm(true)
    setMessage('')
    setError('')
  }

  function startEdit(article) {
    setForm({
      title: article.title,
      category: article.category,
      summary: article.summary,
      audience: article.audience,
      read_min: article.read_min,
      body: article.body,
    })
    setEditing(article.id)
    setShowForm(true)
    setMessage('')
    setError('')
  }

  function changeField(e) {
    const { name, value } = e.target
    setForm(current => ({
      ...current,
      [name]: name === 'read_min' ? Number(value) : value,
    }))
  }

  async function saveArticle(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')

    try {
      const result = editing
        ? await api.updateAdminArticle(editing, form)
        : await api.createAdminArticle(form)

      await loadArticles()
      setShowForm(false)
      setEditing(null)
      setForm(emptyArticle)
      setMessage(
        result.indexed
          ? 'Article enregistré et indexé avec succès.'
          : 'Article enregistré, mais son indexation a échoué.'
      )
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function removeArticle(article) {
    if (!window.confirm(`Supprimer l'article « ${article.title} » ?`)) return

    setBusy(true)
    setError('')
    setMessage('')

    try {
      const result = await api.deleteAdminArticle(article.id)
      await loadArticles()
      setMessage(
        result.unindexed
          ? 'Article supprimé avec succès.'
          : 'Article supprimé, mais sa désindexation a échoué.'
      )
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function reindex() {
    setBusy(true)
    setError('')
    setMessage('')

    try {
      const result = await api.reindexAdminArticles()
      setMessage(`${result.indexed} article(s) indexé(s) sur ${result.total}.`)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  async function toggleDoctor(doctor) {
    setBusy(true)
    setError('')
    setMessage('')

    try {
      await api.verifyDoctor(doctor.id, !doctor.verified)
      await loadDoctors()
      setMessage(
        doctor.verified
          ? 'Vérification du médecin retirée.'
          : 'Médecin vérifié avec succès.'
      )
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="admin-page">
      <style>{`
        .admin-page {
          min-height: 100vh;
          background: #f4f8f8;
          color: #173b3b;
          font-family: inherit;
        }
        .admin-head {
          background: white;
          border-bottom: 1px solid #e3eded;
          padding: 17px 5%;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 16px;
        }
        .admin-brand {
          display: flex;
          align-items: center;
          gap: 10px;
          font-size: 20px;
          font-weight: 600;
        }
        .admin-back, .admin-btn {
          border: 0;
          border-radius: 9px;
          padding: 10px 16px;
          cursor: pointer;
          font: inherit;
        }
        .admin-back {
          background: #edf5f4;
          color: #155b59;
        }
        .admin-btn {
          background: #116b68;
          color: white;
        }
        .admin-btn:disabled {
          opacity: .55;
          cursor: not-allowed;
        }
        .admin-content {
          max-width: 1150px;
          margin: 35px auto;
          padding: 0 22px 50px;
        }
        .admin-title {
          margin-bottom: 8px;
          font-size: 28px;
        }
        .admin-subtitle {
          color: #718585;
          margin-bottom: 25px;
        }
        .admin-tabs {
          display: flex;
          gap: 10px;
          border-bottom: 1px solid #dce8e7;
          margin-bottom: 24px;
        }
        .admin-tab {
          background: transparent;
          border: 0;
          padding: 13px 18px;
          cursor: pointer;
          color: #668080;
          font: inherit;
        }
        .admin-tab.active {
          color: #116b68;
          border-bottom: 3px solid #116b68;
          font-weight: 600;
        }
        .admin-panel {
          background: white;
          border: 1px solid #e1ebea;
          border-radius: 14px;
          padding: 22px;
          box-shadow: 0 5px 20px #173b3b08;
        }
        .admin-panel-head {
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 12px;
          margin-bottom: 20px;
        }
        .admin-panel h2 {
          font-size: 19px;
          margin: 0;
        }
        .admin-table-wrap {
          overflow-x: auto;
        }
        .admin-table {
          width: 100%;
          border-collapse: collapse;
          text-align: left;
          min-width: 650px;
        }
        .admin-table th, .admin-table td {
          padding: 14px 12px;
          border-bottom: 1px solid #edf1f1;
          font-size: 14px;
        }
        .admin-table th {
          color: #718585;
          font-weight: 600;
        }
        .admin-actions {
          display: flex;
          gap: 8px;
        }
        .admin-small {
          border: 0;
          border-radius: 7px;
          padding: 7px 10px;
          cursor: pointer;
          background: #edf5f4;
          color: #155b59;
        }
        .admin-delete {
          background: #fff0ef;
          color: #b43c35;
        }
        .admin-status {
          display: inline-block;
          padding: 5px 9px;
          border-radius: 20px;
          font-size: 12px;
          background: #fff4df;
          color: #95651c;
        }
        .admin-status.verified {
          background: #e4f6ed;
          color: #24764c;
        }
        .admin-form {
          display: grid;
          gap: 15px;
          max-width: 750px;
          margin-top: 20px;
        }
        .admin-form label {
          display: grid;
          gap: 7px;
          font-size: 14px;
          font-weight: 600;
        }
        .admin-form input, .admin-form select, .admin-form textarea {
          width: 100%;
          box-sizing: border-box;
          padding: 11px 12px;
          border: 1px solid #d9e5e4;
          border-radius: 8px;
          font: inherit;
          background: white;
          color: #173b3b;
        }
        .admin-form textarea {
          min-height: 180px;
          resize: vertical;
        }
        .admin-form input:focus, .admin-form textarea:focus,
        .admin-form select:focus {
          outline: 2px solid #b5dcda;
          border-color: #116b68;
        }
        .admin-form-actions {
          display: flex;
          gap: 10px;
          margin-top: 5px;
        }
        .admin-message {
          padding: 12px 15px;
          border-radius: 8px;
          margin-bottom: 18px;
          background: #e6f6ed;
          color: #24764c;
        }
        .admin-error {
          padding: 12px 15px;
          border-radius: 8px;
          margin-bottom: 18px;
          background: #fff0ef;
          color: #b43c35;
        }
        .admin-empty {
          padding: 35px;
          text-align: center;
          color: #829393;
        }
        @media(max-width: 650px) {
          .admin-head { padding: 14px 18px; }
          .admin-content { margin-top: 23px; padding: 0 14px 35px; }
          .admin-panel { padding: 15px; }
          .admin-panel-head { align-items: flex-start; flex-direction: column; }
          .admin-title { font-size: 23px; }
        }
      `}</style>

      <header className="admin-head">
        <div className="admin-brand">
          <LogoMark size={30} />
          <span>Med<b>Mind</b> IA</span>
        </div>
        <button className="admin-back" onClick={onBack}>
          ← Retour au portail
        </button>
      </header>

      <main className="admin-content">
        <h1 className="admin-title">Administration</h1>
        <p className="admin-subtitle">
          Gestion des articles et validation des professionnels de santé.
        </p>

        {message && <div className="admin-message">{message}</div>}
        {error && <div className="admin-error">{error}</div>}

        <div className="admin-tabs">
          <button
            className={`admin-tab ${tab === 'dashboard' ? 'active' : ''}`}
            onClick={() => { setTab('dashboard'); setShowForm(false) }}
          >
            Tableau de bord
          </button>
          <button
            className={`admin-tab ${tab === 'articles' ? 'active' : ''}`}
            onClick={() => { setTab('articles'); setShowForm(false) }}
          >
            Articles ({articles.length})
          </button>
          <button
            className={`admin-tab ${tab === 'doctors' ? 'active' : ''}`}
            onClick={() => { setTab('doctors'); setShowForm(false) }}
          >
            Médecins ({doctors.length})
          </button>
        </div>

        {loading ? (
          <div className="admin-panel admin-empty">Chargement...</div>
        ) : tab === 'dashboard' ? (
          <Dashboard />
        ) : tab === 'articles' ? (
          <section className="admin-panel">
            <div className="admin-panel-head">
              <h2>Gestion des articles</h2>
              <div className="admin-actions">
                <button className="admin-back" disabled={busy} onClick={reindex}>
                  Réindexer
                </button>
                <button className="admin-btn" disabled={busy} onClick={startNew}>
                  + Ajouter un article
                </button>
              </div>
            </div>

            {showForm ? (
              <form className="admin-form" onSubmit={saveArticle}>
                <h2>{editing ? 'Modifier un article' : 'Nouvel article'}</h2>

                <label>
                  Titre
                  <input name="title" value={form.title} onChange={changeField} maxLength={150} required />
                </label>

                <label>
                  Catégorie
                  <input name="category" value={form.category} onChange={changeField} maxLength={40} placeholder="Ex : Santé, Nutrition..." required />
                </label>

                <label>
                  Résumé
                  <textarea name="summary" value={form.summary} onChange={changeField} maxLength={300} required />
                </label>

                <label>
                  Audience
                  <select name="audience" value={form.audience} onChange={changeField}>
                    <option value="public">Grand public</option>
                    <option value="pro">Professionnels</option>
                  </select>
                </label>

                <label>
                  Temps de lecture (minutes)
                  <input type="number" name="read_min" min="1" max="60" value={form.read_min} onChange={changeField} required />
                </label>

                <label>
                  Contenu
                  <textarea name="body" value={form.body} onChange={changeField} placeholder="Sépare les paragraphes par une ligne vide." required />
                </label>

                <div className="admin-form-actions">
                  <button className="admin-btn" type="submit" disabled={busy}>
                    {busy ? 'Enregistrement...' : 'Enregistrer'}
                  </button>
                  <button type="button" className="admin-back" onClick={() => setShowForm(false)}>
                    Annuler
                  </button>
                </div>
              </form>
            ) : (
              <div className="admin-table-wrap">
                {articles.length === 0 ? (
                  <div className="admin-empty">Aucun article disponible.</div>
                ) : (
                  <table className="admin-table">
                    <thead>
                      <tr>
                        <th>Titre</th>
                        <th>Catégorie</th>
                        <th>Audience</th>
                        <th>Date</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {articles.map(article => (
                        <tr key={article.id}>
                          <td>{article.title}</td>
                          <td>{article.category}</td>
                          <td>{article.audience === 'pro' ? 'Professionnels' : 'Public'}</td>
                          <td>{article.date}</td>
                          <td>
                            <div className="admin-actions">
                              <button className="admin-small" disabled={busy} onClick={() => startEdit(article)}>
                                Modifier
                              </button>
                              <button className="admin-small admin-delete" disabled={busy} onClick={() => removeArticle(article)}>
                                Supprimer
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            )}
          </section>
        ) : (
          <section className="admin-panel">
            <div className="admin-panel-head">
              <h2>Validation des médecins</h2>
              <button className="admin-back" disabled={busy} onClick={loadDoctors}>
                Actualiser
              </button>
            </div>

            {doctors.length === 0 ? (
              <div className="admin-empty">Aucun médecin inscrit.</div>
            ) : (
              <div className="admin-table-wrap">
                <table className="admin-table">
                  <thead>
                    <tr>
                      <th>Nom</th>
                      <th>Email</th>
                      <th>Inscription</th>
                      <th>Statut</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {doctors.map(doctor => (
                      <tr key={doctor.id}>
                        <td>{doctor.name}</td>
                        <td>{doctor.email}<br /><small>n° Ordre : {doctor.license_no || 'non fourni'}</small></td>
                        <td>{doctor.date}</td>
                        <td>
                          <span className={`admin-status ${doctor.verified ? 'verified' : ''}`}>
                            {doctor.verified ? 'Vérifié' : 'En attente'}
                          </span>
                        </td>
                        <td>
                          <button
                            className="admin-small"
                            disabled={busy}
                            onClick={() => toggleDoctor(doctor)}
                          >
                            {doctor.verified ? 'Retirer validation' : 'Valider'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  )
}
