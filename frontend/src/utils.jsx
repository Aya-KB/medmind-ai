function inline(line) {
  return line.split(/(\*\*[^*]+\*\*)/g).map((p, j) =>
    p.startsWith('**') && p.endsWith('**') ? <strong key={j}>{p.slice(2, -2)}</strong> : p
  )
}

// Mini rendu Markdown : paragraphes, listes à puces, **gras**
export function renderText(text) {
  const out = []
  let list = []
  const flush = () => {
    if (list.length) {
      out.push(<ul key={'ul' + out.length}>{list}</ul>)
      list = []
    }
  }
  String(text ?? '').split('\n').forEach((line, i) => {
    const t = line.trim().replace(/^>\s*/, '')
    if (!t) return
    if (t.startsWith('- ') || t.startsWith('* ')) {
      list.push(<li key={i}>{inline(t.slice(2))}</li>)
    } else {
      flush()
      out.push(<p key={i}>{inline(t)}</p>)
    }
  })
  flush()
  return out
}

export function formatDate(iso) {
  try {
    return new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' })
  } catch {
    return ''
  }
}
