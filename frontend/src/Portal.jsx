import { useEffect, useState } from 'react'
import { api } from './api'
import { LogoMark } from './components/Logo'
import ProBanner from './components/ProBanner'

const LEVELS = [
  ['orig', 'Original'],
  ['grand_public', 'Grand public'],
  ['etudiant', 'Étudiant'],
]

export default function Portal({ user, onOpenChat, onAskAboutArticle, onLogout, onAdmin, onTools }) {
  const [query, setQuery] = useState('')
  const [cat, setCat] = useState('Tous')
  const [cats, setCats] = useState(['Tous'])
  const [list, setList] = useState([])
  const [article, setArticle] = useState(null)
  const [level, setLevel] = useState('orig')
  const [shown, setShown] = useState(null)
  const [levelBusy, setLevelBusy] = useState(false)
  const [levelErr, setLevelErr] = useState('')
  const [sel, setSel] = useState('')
  const [explained, setExplained] = useState('')
  const [explainBusy, setExplainBusy] = useState(false)

  useEffect(() => { api.articleCategories().then(setCats).catch(() => {}) }, [])
  useEffect(() => {
    const t = setTimeout(() => api.articles(query, cat).then(setList).catch(() => setList([])), 250)
    return () => clearTimeout(t)
  }, [query, cat])

  async function openArticle(a) {
    try {
      setArticle(await api.article(a.id))
      setLevel('orig'); setShown(null); setLevelErr(''); setSel(''); setExplained('')
    } catch { /* article indisponible */ }
  }

  async function changeLevel(l) {
    setLevel(l); setLevelErr(''); setExplained('')
    if (l === 'orig') { setShown(null); return }
    setLevelBusy(true)
    try {
      const r = await api.rewrite(article.id, l)
      setShown(r.text.split(/\n\s*\n/).filter(Boolean))
    } catch (e) { setLevelErr(e.message); setLevel('orig'); setShown(null) } finally { setLevelBusy(false) }
  }

  function captureSelection() {
    const s = (window.getSelection()?.toString() || '').trim()
    setSel(s.length >= 15 ? s.slice(0, 1500) : '')
  }

  async function explainSelection() {
    setExplainBusy(true); setExplained('')
    try { setExplained((await api.explain(sel, article.id)).text) } catch (e) { setExplained(e.message) } finally { setExplainBusy(false) }
  }

  const paragraphs = shown || article?.body || []

  return (
    <div className="portal">
      <header className="portal-head">
        <span className="wordmark"><LogoMark size={30} /> Med<b>Mind</b> IA</span>
        <div className="portal-user">
          <span>{user.name}</span>
          <button className="linklike" onClick={() => onTools('tracker')}>Mon carnet</button>
          <button className="linklike" onClick={() => onTools('factcheck')}>Anti-rumeurs</button>
          <button className="linklike" onClick={() => onTools('appraise')}>Lecture critique</button>
          <button className="linklike" onClick={() => onTools('privacy')}>Confidentialité</button>
          {user.role === 'admin' && <button className="linklike" onClick={onAdmin}>Administration</button>}
          <button className="linklike" onClick={onLogout}>Déconnexion</button>
        </div>
      </header>

      <main className="portal-main">
        {article ? (
          <article className="article">
            <button className="linklike" onClick={() => setArticle(null)}>← Retour aux articles</button>
            <span className="chip">{article.category}</span>
            <h1>{article.title}</h1>
            <p className="muted">{article.date} · {article.read} min de lecture</p>
            {article.source_url && /^https?:\/\//.test(article.source_url) && (
              <p className="small">Source : <a href={article.source_url} target="_blank" rel="noopener noreferrer">{article.source_name || 'Voir la source'}</a>. Texte repris pour information, à vérifier sur le site d'origine.</p>
            )}

            <div className="cats" role="group" aria-label="Niveau de lecture">
              {LEVELS.map(([k, label]) => (
                <button key={k} className={k === level ? 'on' : ''} disabled={levelBusy} onClick={() => changeLevel(k)}>{label}</button>
              ))}
            </div>
            {levelBusy && <p className="muted">Réécriture en cours…</p>}
            {levelErr && <p className="form-error" role="alert">{levelErr}</p>}
            {level !== 'orig' && !levelBusy && shown && (
              <p className="muted small">Version réécrite par l'IA à partir de l'article original. Vérifie toujours avec l'original.</p>
            )}

            <div className="article-body" onMouseUp={captureSelection} onKeyUp={captureSelection}>
              {paragraphs.map((p, i) => <p key={i}>{p}</p>)}
            </div>

            {sel && (
              <button className="btn-ghost" onClick={explainSelection} disabled={explainBusy}>
                {explainBusy ? 'Explication…' : 'Expliquer le passage sélectionné'}
              </button>
            )}
            {explained && <div className="admin-msg"><strong>Explication :</strong> {explained}</div>}

            <p className="muted small">Contenu informatif. Il ne remplace pas l'avis d'un médecin.</p>
            <button className="primary" onClick={() => onAskAboutArticle(article)}>
              Poser une question sur cet article
            </button>
          </article>
        ) : (
          <>
            <h1 className="portal-title">Actualités et articles médicaux</h1>
            <input className="portal-search" placeholder="Rechercher un article…"
                   value={query} onChange={(e) => setQuery(e.target.value)} />
            <div className="cats">
              {cats.map((c) => (
                <button key={c} className={c === cat ? 'on' : ''} onClick={() => setCat(c)}>{c}</button>
              ))}
            </div>
            <div className="grid">
              {list.map((a) => (
                <button key={a.id} className="card" onClick={() => openArticle(a)}>
                  <span className="chip">{a.category}</span>
                  <h2>{a.title}</h2>
                  <p>{a.summary}</p>
                  <small className="muted">{a.read} min de lecture</small>
                </button>
              ))}
              {list.length === 0 && <p className="muted">Aucun article trouvé.</p>}
            </div>
          </>
        )}
      </main>

      <button className="fab" onClick={onOpenChat} aria-label="Ouvrir le copilote">
        <LogoMark size={26} /> Copilote
      </button>
    </div>
  )
}