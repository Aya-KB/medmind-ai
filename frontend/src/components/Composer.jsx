import VoiceButton from './VoiceButton'
import { useEffect, useRef } from 'react'
import Icon from './Icon'

export default function Composer({ value, onChange, onSend, onFile, busy, onLimits }) {
  const area = useRef(null)
  const file = useRef(null)

  useEffect(() => {
    const el = area.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 200) + 'px'
  }, [value])

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      onSend()
    }
  }

  return (
    <div className="composer-area">
      <div className="composer">
        <textarea ref={area} rows={1} value={value} onChange={(e) => onChange(e.target.value)}
                  onKeyDown={onKeyDown} placeholder="Décris tes symptômes ou pose une question"
                  aria-label="Ton message" maxLength={2000} />
        <div className="composer-actions">
          <input ref={file} type="file" accept="application/pdf,image/*" hidden
                 onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) onFile(f) }} />
          <button className="round ghost" onClick={() => file.current?.click()} disabled={busy}
                  aria-label="Envoyer un bilan en PDF" title="Envoyer un bilan en PDF">
            <Icon name="clip" />
          </button>
          <div className="composer-right"><VoiceButton value={value} onChange={onChange} disabled={busy} /><button className="round solid" onClick={() => onSend()} disabled={!value.trim() || busy}
                  aria-label="Envoyer">
            <Icon name="send" />
          </button></div>
        </div>
      </div>
      <p className="disclaimer">
        <button className="linklike" onClick={onLimits}>
          MedMind IA est une IA et peut faire des erreurs. Veuillez vérifier les réponses.
        </button>
      </p>
    </div>
  )
}
