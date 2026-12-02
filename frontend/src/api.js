async function request(method, url, body, isForm = false) {
  const opts = { method, headers: {}, credentials: 'same-origin' }
  if (body !== undefined && !isForm) {
    opts.headers['Content-Type'] = 'application/json'
    opts.body = JSON.stringify(body)
  }
  if (isForm) opts.body = body
  const res = await fetch(url, opts)
  let data = null
  try {
    data = await res.json()
  } catch {
    /* réponse sans corps */
  }
  if (!res.ok) {
    const detail = typeof data?.detail === 'string' ? data.detail : null
    const err = new Error(detail || 'Une erreur est survenue (' + res.status + ').')
    err.status = res.status
    throw err
  }
  return data
}

export const api = {
  me: () => request('GET', '/api/auth/me'),
  login: (email, password) => request('POST', '/api/auth/login', { email, password }),
  register: (payload) => request('POST', '/api/auth/register', payload),
  logout: () => request('POST', '/api/auth/logout'),
  conversations: (q) => request('GET', '/api/conversations' + (q ? '?q=' + encodeURIComponent(q) : '')),
  conversation: (id) => request('GET', '/api/conversations/' + id),
  deleteConversation: (id) => request('DELETE', '/api/conversations/' + id),
  patchConversation: (id, patch) => request('PATCH', '/api/conversations/' + id, patch),
  editMessage: (conversationId, messageId, message) =>
    request('POST', '/api/conversations/' + conversationId + '/messages/' + messageId + '/edit', { message }),
  chat: (conversationId, message) =>
    request('POST', '/api/chat', { conversation_id: conversationId, message }),
  analyze: (file, conversationId) => {
    const form = new FormData()
    form.append('file', file)
    if (conversationId) form.append('conversation_id', String(conversationId))
    return request('POST', '/api/analyze', form, true)
  },
  articles: (q, category) => {
    const p = new URLSearchParams()
    if (q) p.set('q', q)
    if (category && category !== 'Tous') p.set('category', category)
    return request('GET', '/api/articles' + (p.toString() ? '?' + p : ''))
  },
  article: (id) => request('GET', '/api/articles/' + id),
  articleCategories: () => request('GET', '/api/articles/categories'),
  factcheck: (text) => request('POST', '/api/features/factcheck', { text }),
  rewrite: (article_id, level) => request('POST', '/api/features/rewrite', { article_id, level }),
  explain: (text, article_id) => request('POST', '/api/features/explain', { text, article_id }),
  getRetention: () => request('GET', '/api/features/retention'),
  setRetention: (days) => request('PUT', '/api/features/retention', { days }),
  consult: (text) => request('POST', '/api/consult/translate', { text }),
  timeline: () => request('GET', '/api/timeline'),
  prepSheet: (p) => request('POST', '/api/prep/sheet', p),
  simStart: (article_id) => request('POST', '/api/study/sim/start', { article_id }),
  simAsk: (id, message) => request('POST', '/api/study/sim/' + id + '/ask', { message }),
  simExam: (id, message) => request('POST', '/api/study/sim/' + id + '/exam', { message }),
  simDiagnose: (id, diagnostic) => request('POST', '/api/study/sim/' + id + '/diagnose', { diagnostic }),
  cardsGenerate: (article_id) => request('POST', '/api/study/cards/generate', { article_id }),
  cardsDue: () => request('GET', '/api/study/cards/due'),
  cardReview: (id, grade) => request('POST', '/api/study/cards/' + id + '/review', { grade }),
  cardDelete: (id) => request('DELETE', '/api/study/cards/' + id),
  appraise: (text, file) => {
    const f = new FormData()
    if (text) f.append('text', text)
    if (file) f.append('file', file)
    return request('POST', '/api/appraise', f, true)
  },
  watchGet: () => request('GET', '/api/watch'),
  watchSet: (categories) => request('PUT', '/api/watch', { categories }),
  watchDigest: (days) => request('GET', '/api/watch/digest?days=' + days),
  voiceAsk: (message, history, reply_lang) => request('POST', '/api/voice/ask', { message, history, reply_lang }),
  drugLookup: (name) => request('POST', '/api/drug/lookup', { name }),
  transcribe: (file) => {
    const f = new FormData()
    f.append('file', file)
    return request('POST', '/api/voice/transcribe', f, true)
  },
  adminArticles: () => request('GET', '/api/admin/articles'),
  adminSave: (id, a) => id ? request('PUT', '/api/admin/articles/' + id, a) : request('POST', '/api/admin/articles', a),
  adminDelete: (id) => request('DELETE', '/api/admin/articles/' + id),
  adminReindex: () => request('POST', '/api/admin/reindex'),
  adminDoctors: () => request('GET', '/api/admin/doctors'),
  trackerList: (m) => request('GET', '/api/tracker?metric=' + m),
  trackerAdd: (b) => request('POST', '/api/tracker', b),
  trackerDelete: (id) => request('DELETE', '/api/tracker/' + id),
  adminStats: () => request('GET', '/api/admin/stats'),
  adminOnline: () => request('GET', '/api/admin/online'),
  adminVerify: (id, verified) => request('POST', '/api/admin/users/' + id + '/verify', { verified }),
  drugScan: (file) => { const f = new FormData(); f.append('file', file); return request('POST', '/api/drug/scan', f, true) },
  drugSuggest: (q, classe) => request('GET', '/api/drug/suggest?q=' + encodeURIComponent(q || '') + (classe ? '&classe=' + encodeURIComponent(classe) : '')),
  rxRead: (file) => { const f = new FormData(); f.append('file', file); return request('POST', '/api/docs/rx/read', f, true) },
  rxPlan: (items) => request('POST', '/api/docs/rx/plan', { items }),
  labsRead: (file) => { const f = new FormData(); f.append('file', file); return request('POST', '/api/docs/labs/read', f, true) },
  labsConfirm: (rows) => request('POST', '/api/docs/labs/confirm', { rows }),
  proStatus: () => request('GET', '/api/pro/status'),
  proRequest: (license_no) => request('POST', '/api/pro/request', { license_no }),
  verifyDoctor: (id, verified) => request('POST', '/api/admin/users/' + id + '/verify', { verified }),
  analyzeDoc: (file, conversationId) => { const f = new FormData(); f.append('file', file); if (conversationId) f.append('conversation_id', String(conversationId)); return request('POST', '/api/docs/chat', f, true) },
  memories: () => request('GET', '/api/memories'),
  deleteMemory: (id) => request('DELETE', '/api/memories/' + id),
  clearMemories: () => request('DELETE', '/api/memories'),
  setMemoryEnabled: (enabled) => request('PUT', '/api/memories/enabled', { enabled }),
}
