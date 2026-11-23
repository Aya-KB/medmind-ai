import { useEffect, useRef, useState } from 'react'
import Icon from './Icon'
import { Wordmark } from './Logo'

const MENU_W = 210
const MENU_H = 200

export default function Sidebar({
  user, conversations, searchPending, query, onQuery, onlyStarred, onToggleStarred,
  activeId, busy, open, onClose, onNew, onOpen, onDelete, onRename, onPin, onStar,
  onMemory, onLimits, onLogout,
}) {
  const [userMenu, setUserMenu] = useState(false)
  const [convMenu, setConvMenu] = useState(null) // { id, top, left }
  const [renamingId, setRenamingId] = useState(null)
  const [draft, setDraft] = useState('')
  const finished = useRef(false)
  const userRef = useRef(null)
  const convMenuRef = useRef(null)

  useEffect(() => {
    if (!userMenu) return
    const close = (e) => { if (!userRef.current?.contains(e.target)) setUserMenu(false) }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [userMenu])

  useEffect(() => {
    if (!convMenu) return
    const close = (e) => {
      if (convMenuRef.current?.contains(e.target) || e.target.closest?.('.conv-more')) return
      setConvMenu(null)
    }
    const onKey = (e) => { if (e.key === 'Escape') setConvMenu(null) }
    document.addEventListener('mousedown', close)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', close)
      document.removeEventListener('keydown', onKey)
    }
  }, [convMenu])

  const label = user.name || user.email
  const initial = (label[0] || '?').toUpperCase()
  const searching = query.trim().length > 0
  const menuConv = convMenu ? conversations.find((c) => c.id === convMenu.id) : null

  function toggleConvMenu(e, c) {
    if (convMenu?.id === c.id) { setConvMenu(null); return }
    const r = e.currentTarget.getBoundingClientRect()
    const top = r.bottom + MENU_H > window.innerHeight ? Math.max(8, r.top - MENU_H) : r.bottom + 4
    const left = Math.max(8, Math.min(r.right - MENU_W, window.innerWidth - MENU_W - 8))
    setConvMenu({ id: c.id, top, left })
  }

  function startRename(c) {
    finished.current = false
    setDraft(c.title)
    setRenamingId(c.id)
    setConvMenu(null)
  }

  function finishRename(save, c) {
    if (finished.current) return
    finished.current = true
    setRenamingId(null)
    const title = draft.trim()
    if (save && title && title !== c.title) onRename(c.id, title)
  }

  function renderItem(c) {
    const renaming = renamingId === c.id
    return (
      <div key={c.id}
           className={`conv-item ${c.id === activeId ? 'active' : ''} ${convMenu?.id === c.id ? 'menu-open' : ''}`}>
        {renaming ? (
          <input className="rename-input" value={draft} maxLength={80} autoFocus
                 aria-label="Nouveau titre de la conversation"
                 onFocus={(e) => e.target.select()}
                 onChange={(e) => setDraft(e.target.value)}
                 onKeyDown={(e) => {
                   if (e.key === 'Enter') finishRename(true, c)
                   if (e.key === 'Escape') finishRename(false, c)
                 }}
                 onBlur={() => finishRename(true, c)} />
        ) : (
          <>
            <button className="conv-btn" onClick={() => onOpen(c.id)} disabled={busy}
                    aria-current={c.id === activeId ? 'true' : undefined}>
              <span className="conv-title">
                {c.pinned && <><Icon name="pin" size={13} /><span className="sr-only">Épinglée : </span></>}
                {c.starred && <><span className="star-on"><Icon name="star" size={13} fill /></span><span className="sr-only">Favori : </span></>}
                <span className="conv-text">{c.title}</span>
              </span>
              {c.snippet && <span className="conv-snippet">{c.snippet}</span>}
            </button>
            <button className="conv-more" onClick={(e) => toggleConvMenu(e, c)} disabled={busy}
                    aria-haspopup="menu" aria-expanded={convMenu?.id === c.id}
                    aria-label={`Options de la conversation ${c.title}`}>
              <Icon name="more" size={16} stroke={3} />
            </button>
          </>
        )}
      </div>
    )
  }

  const pinned = searching ? [] : conversations.filter((c) => c.pinned)
  const others = searching ? conversations : conversations.filter((c) => !c.pinned)

  let empty = null
  if (searchPending) empty = 'Recherche...'
  else if (conversations.length === 0) {
    empty = searching ? `Aucun résultat pour « ${query.trim()} ».`
      : onlyStarred ? "Aucun favori pour l'instant." : 'Tes conversations apparaîtront ici.'
  }

  return (
    <>
      {open && <div className="backdrop" onClick={onClose} />}
      <aside className={`sidebar ${open ? 'open' : ''}`} aria-label="Navigation">
        <div className="sidebar-top">
          <Wordmark size={30} />
          <button className="icon-btn mobile-only" onClick={onClose} aria-label="Fermer le menu">
            <Icon name="close" />
          </button>
        </div>

        <button className="new-chat" onClick={onNew} disabled={busy}>
          <Icon name="plus" size={16} /> Nouvelle conversation
        </button>

        <div className="search-row">
          <div className="search-box">
            <Icon name="search" size={15} />
            <input type="text" value={query} onChange={(e) => onQuery(e.target.value)} maxLength={100}
                   placeholder="Rechercher" aria-label="Rechercher dans les conversations" />
            {query && (
              <button className="clear-btn" onClick={() => onQuery('')} aria-label="Effacer la recherche">
                <Icon name="close" size={14} />
              </button>
            )}
          </div>
          <button className={`filter-btn ${onlyStarred ? 'on' : ''}`} onClick={onToggleStarred}
                  aria-pressed={onlyStarred} aria-label="Afficher seulement les favoris"
                  title="Afficher seulement les favoris">
            <Icon name="star" size={16} fill={onlyStarred} />
          </button>
        </div>

        <nav className="conv-list" aria-label="Conversations">
          {pinned.length > 0 && <h2>Épinglées</h2>}
          {pinned.map(renderItem)}
          {others.length > 0 && <h2>{searching ? 'Résultats' : pinned.length > 0 ? 'Récentes' : 'Récentes'}</h2>}
          {others.map(renderItem)}
          {empty && <p className="empty-list" role="status">{empty}</p>}
        </nav>

        {menuConv && (
          <div className="conv-menu" role="menu" ref={convMenuRef} style={{ top: convMenu.top, left: convMenu.left }}>
            <button role="menuitem" onClick={() => startRename(menuConv)}>
              <Icon name="pencil" size={15} /> Renommer
            </button>
            <button role="menuitem" onClick={() => { setConvMenu(null); onPin(menuConv.id, !menuConv.pinned) }}>
              <Icon name="pin" size={15} /> {menuConv.pinned ? 'Désépingler' : 'Épingler'}
            </button>
            <button role="menuitem" onClick={() => { setConvMenu(null); onStar(menuConv.id, !menuConv.starred) }}>
              <Icon name="star" size={15} fill={menuConv.starred} /> {menuConv.starred ? 'Retirer des favoris' : 'Ajouter aux favoris'}
            </button>
            <button role="menuitem" className="danger" onClick={() => { setConvMenu(null); onDelete(menuConv.id) }}>
              <Icon name="trash" size={15} /> Supprimer
            </button>
          </div>
        )}

        <div className="user-area" ref={userRef}>
          {userMenu && (
            <div className="user-menu" role="menu">
              <button role="menuitem" onClick={() => { setUserMenu(false); onMemory() }}>
                <Icon name="brain" size={16} /> Ma mémoire
              </button>
              <button role="menuitem" onClick={() => { setUserMenu(false); onLimits() }}>
                <Icon name="info" size={16} /> À propos et limites
              </button>
              <button role="menuitem" onClick={() => { setUserMenu(false); onLogout() }}>
                <Icon name="logout" size={16} /> Se déconnecter
              </button>
            </div>
          )}
          <button className="user-btn" onClick={() => setUserMenu((m) => !m)} aria-haspopup="menu" aria-expanded={userMenu}>
            <span className="avatar">{initial}</span>
            <span className="user-label">{label}</span>
          </button>
        </div>
      </aside>
    </>
  )
}
