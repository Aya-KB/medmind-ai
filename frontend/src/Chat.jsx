import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'
import { shrink } from './imageUtil'
import Icon from './components/Icon'
import { LogoMark } from './components/Logo'
import Sidebar from './components/Sidebar'
import MessageView from './components/MessageView'
import Insights from './components/Insights'
import Thinking from './components/Thinking'
import CopilotTools from './CopilotTools'
import Composer from './components/Composer'
import { LimitsModal, MemoryModal } from './components/Modals'

const SUGGESTIONS = [
  "Quels sont les facteurs de risque de l'hypertension ?",
  'Comment prévenir le diabète de type 2 ?',
  "Quels sont les signes d'un AVC ?",
  "J'ai mal à la gorge depuis deux jours",
]

export default function Chat({ user, setUser, onBack, seed }) {
  const [convs, setConvs] = useState([])
  const [activeId, setActiveId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const reqRef = useRef(0)
  const [sidebar, setSidebar] = useState(false)
  const [modal, setModal] = useState(null)
  const [toolTab, setToolTab] = useState(null)
  const [toolFile, setToolFile] = useState(null)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState(null)
  const [onlyStarred, setOnlyStarred] = useState(false)
  const [version, setVersion] = useState(0)
  const endRef = useRef(null)
  const seeded = useRef(false)
  useEffect(() => {
    if (seed && !seeded.current) { seeded.current = true; send(seed) }
    // eslint-disable-next-line
  }, [])

  const guard = useCallback((e) => { if (e?.status === 401) setUser(null) }, [setUser])
  const refresh = useCallback(() => {
    setVersion((v) => v + 1) // relance aussi la recherche en cours
    return api.conversations().then(setConvs).catch(guard)
  }, [guard])

  useEffect(() => { refresh() }, [refresh])

  // Recherche avec un léger délai (250 ms) pour ne pas interroger le serveur à chaque touche
  useEffect(() => {
    const q = query.trim()
    if (!q) { setResults(null); return }
    let cancelled = false
    const timer = setTimeout(() => {
      api.conversations(q).then((r) => { if (!cancelled) setResults(r) }).catch(guard)
    }, 250)
    return () => { cancelled = true; clearTimeout(timer) }
  }, [query, version, guard])
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, loading])

  const errorMessage = (e) => ({
    role: 'assistant',
    error: true,
    answer: e.status ? e.message : "Le service ne répond pas. Vérifie que l'API tourne sur le port 8000, puis réessaie.",
  })

  async function openConversation(id) {
    reqRef.current++
    setLoading(true)
    try {
      const d = await api.conversation(id)
      setActiveId(d.id)
      setMessages(d.messages)
      setSidebar(false)
    } catch (e) {
      guard(e)
    } finally {
      setLoading(false)
    }
  }

  function newConversation() {
    reqRef.current++
    setLoading(false)
    setActiveId(null)
    setMessages([])
    setInput('')
    setSidebar(false)
  }

  async function removeConversation(id) {
    if (!window.confirm('Supprimer cette conversation ?')) return
    try {
      await api.deleteConversation(id)
      if (id === activeId) newConversation()
      refresh()
    } catch (e) {
      guard(e)
    }
  }

  async function patchConversation(id, patch) {
    try {
      await api.patchConversation(id, patch)
      refresh()
    } catch (e) {
      guard(e)
      if (e.status !== 401) window.alert(e.message)
    }
  }

  async function editMessage(index, text) {
    const target = messages[index]
    const message = text.trim()
    if (!target?.id || !message || loading || !activeId) return
    const original = messages
    const keep = messages.slice(0, index)
    setMessages([...keep, { role: 'user', content: message }])
    setLoading(true)
    try {
      const data = await api.editMessage(activeId, target.id, message)
      setMessages([
        ...keep,
        { role: 'user', content: message, id: data.user_message_id },
        { role: 'assistant', ...data, id: data.assistant_message_id },
      ])
      refresh()
    } catch (e) {
      guard(e)
      setMessages([...original, errorMessage(e)])
    } finally {
      setLoading(false)
    }
  }

  async function send(text) {
    const message = (typeof text === 'string' ? text : input).trim()
    if (!message || loading) return
    setInput('')
    setMessages((m) => [...m, { role: 'user', content: message }])
    setLoading(true)
    const my = reqRef.current
    try {
      const data = await api.chat(activeId, message)
      if (my !== reqRef.current) { refresh(); return }
      setActiveId(data.conversation_id)
      setMessages((m) => {
        const copy = m.slice()
        copy[copy.length - 1] = { ...copy[copy.length - 1], id: data.user_message_id }
        return [...copy, { role: 'assistant', ...data, id: data.assistant_message_id }]
      })
      refresh()
    } catch (e) {
      guard(e)
      if (my === reqRef.current) setMessages((m) => [...m, errorMessage(e)])
    } finally {
      if (my === reqRef.current) setLoading(false)
    }
  }

  async function uploadFile(file) {
    if (loading) return
    const isImage = (file.type || '').startsWith('image/')
    setMessages((m) => [...m, { role: 'user', content: (isImage ? 'Photo envoyée : ' : 'Document envoyé : ') + file.name }])
    setLoading(true)
    try {
      const sent = isImage ? await shrink(file) : file
      const data = await api.analyzeDoc(sent, activeId)
      if (data.kind === 'labs_pdf') {
        const res = await api.analyze(file, activeId)
        if (!res.ok) {
          setMessages((m) => [...m, { role: 'assistant', error: true, answer: res.erreur }])
        } else {
          setActiveId(res.conversation_id)
          setMessages((m) => {
            const copy = m.slice()
            copy[copy.length - 1] = { ...copy[copy.length - 1], id: res.user_message_id }
            return [...copy, { role: 'assistant', analysis: res, content: res.resume, id: res.assistant_message_id }]
          })
          refresh()
        }
      } else {
        setActiveId(data.conversation_id)
        setMessages((m) => {
          const copy = m.slice()
          copy[copy.length - 1] = { ...copy[copy.length - 1], id: data.user_message_id }
          return [...copy, { role: 'assistant', ...data, id: data.assistant_message_id }]
        })
        refresh()
        if (data.open_tool) {
          setToolFile(isImage ? sent : null)
          setToolTab(data.open_tool)
        }
      }
    } catch (e) {
      guard(e)
      setMessages((m) => [...m, errorMessage(e)])
    } finally {
      setLoading(false)
    }
  }

  function logout() {
    api.logout().catch(() => {}).finally(() => setUser(null))
  }

  const searching = query.trim().length > 0
  const source = searching ? results ?? [] : convs
  const visible = onlyStarred ? source.filter((c) => c.starred) : source
  const firstName = (user.name || '').split(' ')[0]
  const empty = messages.length === 0
  const composer = (
    <Composer value={input} onChange={setInput} onSend={send} onFile={uploadFile}
              busy={loading} onLimits={() => setModal('limits')} />
  )

  return (
    <div className="shell">
      <Sidebar user={user} conversations={visible} searchPending={searching && results === null}
               query={query} onQuery={setQuery} onlyStarred={onlyStarred}
               onToggleStarred={() => setOnlyStarred((v) => !v)}
               activeId={activeId} busy={false} open={sidebar}
               onClose={() => setSidebar(false)} onNew={newConversation} onOpen={openConversation}
               onDelete={removeConversation}
               onRename={(id, title) => patchConversation(id, { title })}
               onPin={(id, pinned) => patchConversation(id, { pinned })}
               onStar={(id, starred) => patchConversation(id, { starred })}
               onMemory={() => setModal('memory')}
               onLimits={() => setModal('limits')} onLogout={logout} />

      <main className="main">
        <div className="top-actions">
          <button className="back-portal" onClick={() => setToolTab('timeline')}>Outils</button>
          <button className="back-portal" onClick={onBack}>← Portail</button>
        </div>
        <header className="topbar">
          <button className="icon-btn" onClick={() => setSidebar(true)} aria-label="Ouvrir le menu">
            <Icon name="menu" />
          </button>
          <span className="topbar-title"><LogoMark size={24} /> MedMind IA</span>
          <button className="icon-btn" onClick={newConversation} aria-label="Nouvelle conversation">
            <Icon name="plus" />
          </button>
        </header>

        {empty ? (
          <div className="hero">
            <LogoMark size={56} />
            <h1>{firstName ? `Bonjour, ${firstName}` : 'Bonjour'}</h1>
            <p>Décris ce que tu ressens ou pose une question de santé. Je t'aide à évaluer l'urgence et à choisir le bon médecin.</p>
            <div className="hero-composer">{composer}</div>
            <div className="suggestions">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => send(s)} disabled={loading}>{s}</button>
              ))}
            </div>
          </div>
        ) : (
          <>
            <div className="chat" role="log" aria-live="polite">
              <div className="thread">
                {messages.map((m, i) => (
                  <div key={i}>
                    <MessageView m={m} index={i} canEdit={!loading} onEdit={editMessage} />
                    <Insights m={m} onAsk={send} showSuggestions={i === messages.length - 1 && !loading} />
                  </div>
                ))}
                {loading && (
                  <div className="msg assistant">
                    <div className="avatar-col"><LogoMark size={28} /></div>
                    <Thinking />
                  </div>
                )}
                <div ref={endRef} />
              </div>
            </div>
            {composer}
          </>
        )}
      </main>

      {toolTab && <CopilotTools initial={toolTab} initialFile={toolFile} onClose={() => { setToolTab(null); setToolFile(null) }} onChanged={refresh} />}
      {modal === 'limits' && <LimitsModal onClose={() => setModal(null)} />}
      {modal === 'memory' && (
        <MemoryModal onClose={() => setModal(null)}
                     onEnabledChange={(enabled) => setUser({ ...user, memory_enabled: enabled })} />
      )}
    </div>
  )
}
