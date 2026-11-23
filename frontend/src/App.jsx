import { useEffect, useState } from 'react'
import { api } from './api'
import AuthScreen from './components/AuthScreen'
import { LogoMark } from './components/Logo'
import Chat from './Chat'
import Portal from './Portal'
import Admin from './Admin'
import Tools from './Tools'
import './App.css'

export default function App() {
  const [user, setUser] = useState(undefined)
  const [view, setView] = useState({ name: 'portal' })
  const home = () => setView({ name: 'portal' })

  useEffect(() => {
    api.me().then((d) => setUser(d.user)).catch(() => setUser(null))
  }, [])

  const logout = () => api.logout().catch(() => {}).finally(() => { setUser(null); home() })

  if (user === undefined) return <div className="boot"><div className="heartbeat"><LogoMark size={60} animated /></div></div>
  if (!user) return <AuthScreen onAuth={setUser} />

  if (view.name === 'admin' && user.role === 'admin') return <Admin onBack={home} />
  if (view.name === 'tools') return <Tools initialTab={view.tab} onBack={home} />
  if (view.name === 'chat') {
    return <Chat key={view.seed || 'free'} user={user} setUser={setUser} seed={view.seed} onBack={home} />
  }
  return (
    <Portal user={user} onLogout={logout}
            onAdmin={() => setView({ name: 'admin' })}
            onTools={(tab) => setView({ name: 'tools', tab })}
            onOpenChat={() => setView({ name: 'chat' })}
            onAskAboutArticle={(a) => setView({
              name: 'chat',
              seed: `Je lis l'article « ${a.title} ». Peux-tu m'en expliquer l'essentiel simplement ? Voici son contenu : ${a.body.join(' ')}`,
            })} />
  )
}