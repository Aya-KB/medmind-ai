import { useEffect, useRef, useState } from 'react'
import { api } from '../api'

export default function VoiceButton({ value, onChange, disabled }) {
  const [state, setState] = useState('idle') // idle | rec | busy
  const [msg, setMsg] = useState('')
  const recRef = useRef(null)
  const chunks = useRef([])
  const timer = useRef(null)
  const cancelled = useRef(false)
  const valueRef = useRef(value)
  const changeRef = useRef(onChange)
  valueRef.current = value
  changeRef.current = onChange
  const supported = typeof navigator !== 'undefined' && !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== 'undefined'

  useEffect(() => () => {
    clearTimeout(timer.current)
    if (recRef.current && recRef.current.state === 'recording') { cancelled.current = true; recRef.current.stop() }
  }, [])
  useEffect(() => { if (msg) { const t = setTimeout(() => setMsg(''), 5000); return () => clearTimeout(t) } }, [msg])

  async function start() {
    setMsg('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mime = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4'].find((m) => MediaRecorder.isTypeSupported(m)) || ''
      const rec = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined)
      chunks.current = []
      cancelled.current = false
      rec.ondataavailable = (e) => { if (e.data.size) chunks.current.push(e.data) }
      rec.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop())
        clearTimeout(timer.current)
        if (cancelled.current) { setState('idle'); return }
        const type = rec.mimeType || mime || 'audio/webm'
        setState('busy')
        try {
          const ext = type.includes('mp4') ? 'mp4' : 'webm'
          const res = await api.transcribe(new File([new Blob(chunks.current, { type })], 'audio.' + ext, { type }))
          if (res.text) changeRef.current((valueRef.current ? valueRef.current + ' ' : '') + res.text)
          else setMsg("Je n'ai rien entendu. Réessaie.")
        } catch (e) { setMsg(e.message) } finally { setState('idle') }
      }
      rec.start()
      recRef.current = rec
      setState('rec')
      timer.current = setTimeout(() => { if (rec.state === 'recording') rec.stop() }, 60000)
    } catch {
      setMsg('Micro inaccessible : autorise-le dans ton navigateur.')
    }
  }

  function toggle() {
    if (state === 'rec') recRef.current?.stop()
    else if (state === 'idle') start()
  }

  if (!supported) return null
  return (
    <span className="mic-wrap">
      <button type="button" className={'round ghost mic ' + state} onClick={toggle}
              disabled={disabled || state === 'busy'}
              aria-label={state === 'rec' ? "Arrêter l'enregistrement" : 'Parler'}
              title={state === 'rec' ? 'Clique pour arrêter' : state === 'busy' ? 'Transcription…' : 'Parler (toutes langues, darija comprise)'}>
        {state === 'rec' ? (
          <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="2" /></svg>
        ) : state === 'busy' ? (
          <span className="spinner dark" aria-hidden="true" />
        ) : (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="9" y="2" width="6" height="12" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v4" /></svg>
        )}
      </button>
      {msg && <span className="mic-msg" role="alert">{msg}</span>}
    </span>
  )
}