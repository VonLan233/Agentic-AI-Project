const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'
const WS_BASE = API_BASE.replace('http', 'ws')

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/health`)
  return res.json()
}

export async function analyzeText(text) {
  const res = await fetch(`${API_BASE}/api/v1/analyze/text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Unknown error' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export async function analyzeDocument(file) {
  const formData = new FormData()
  formData.append('file', file)
  const res = await fetch(`${API_BASE}/api/v1/analyze/document`, {
    method: 'POST',
    body: formData,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Unknown error' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export async function analyzeAudio(file) {
  const formData = new FormData()
  formData.append('file', file)
  const res = await fetch(`${API_BASE}/api/v1/analyze/audio`, {
    method: 'POST',
    body: formData,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Unknown error' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

// --- Session & Editing APIs ---

export async function getSession(sessionId) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}`)
  if (!res.ok) throw new Error(`Failed to get session: ${res.status}`)
  return res.json()
}

export async function updateRequirement(sessionId, reqId, updates) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}/requirements/${reqId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(updates),
  })
  if (!res.ok) throw new Error(`Failed to update requirement: ${res.status}`)
  return res.json()
}

export async function addRequirement(sessionId, requirement) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}/requirements`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(requirement),
  })
  if (!res.ok) throw new Error(`Failed to add requirement: ${res.status}`)
  return res.json()
}

export async function deleteRequirement(sessionId, reqId) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}/requirements/${reqId}`, {
    method: 'DELETE',
  })
  if (!res.ok) throw new Error(`Failed to delete requirement: ${res.status}`)
  return res.json()
}

export async function reorderRequirements(sessionId, reqIds) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}/requirements/reorder`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ req_ids: reqIds }),
  })
  if (!res.ok) throw new Error(`Failed to reorder: ${res.status}`)
  return res.json()
}

export async function updateQuestionStatus(sessionId, reqId, idx, status) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}/questions/${reqId}/${idx}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
  })
  if (!res.ok) throw new Error(`Failed to update question: ${res.status}`)
  return res.json()
}

export async function addComment(sessionId, reqId, text) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}/requirements/${reqId}/comments`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
  if (!res.ok) throw new Error(`Failed to add comment: ${res.status}`)
  return res.json()
}

// --- Translation API ---

export async function translateSession(sessionId, targetLanguage) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}/translate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ target_language: targetLanguage }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Translation failed' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

// --- Export API ---

export async function exportDocument(sessionId, options) {
  const res = await fetch(`${API_BASE}/api/v1/sessions/${sessionId}/export`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(options),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Export failed' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }

  // Download the file
  const blob = await res.blob()
  const contentDisposition = res.headers.get('content-disposition') || ''
  const filenameMatch = contentDisposition.match(/filename=([^;]+)/)
  const filename = filenameMatch ? filenameMatch[1] : `export.${options.format === 'word' ? 'docx' : options.format}`

  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

export function createWsAnalyzer(text, { onProgress, onComplete, onError }) {
  const ws = new WebSocket(`${WS_BASE}/api/v1/ws/analyze`)

  ws.onopen = () => {
    ws.send(JSON.stringify({ text }))
  }

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    if (data.status === 'complete') {
      onComplete?.(data)
    } else if (data.status === 'error') {
      onError?.(new Error(data.detail))
    } else if (data.node) {
      onProgress?.(data)
    }
  }

  ws.onerror = () => onError?.(new Error('WebSocket connection failed'))
  ws.onclose = () => {}

  return () => ws.close()
}

export function createWsDocumentAnalyzer(file, { onProgress, onComplete, onError }) {
  const ws = new WebSocket(`${WS_BASE}/api/v1/ws/analyze/document`)

  ws.onopen = () => {
    ws.send(JSON.stringify({ filename: file.name, size: file.size }))
    file.arrayBuffer().then(buf => ws.send(buf))
  }

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    if (data.status === 'complete') {
      onComplete?.(data)
    } else if (data.status === 'error') {
      onError?.(new Error(data.detail))
    } else if (data.node) {
      onProgress?.(data)
    }
  }

  ws.onerror = () => onError?.(new Error('WebSocket connection failed'))
  ws.onclose = () => {}

  return () => ws.close()
}

export function createWsAudioAnalyzer(file, { onProgress, onComplete, onError }) {
  const ws = new WebSocket(`${WS_BASE}/api/v1/ws/analyze/audio`)

  ws.onopen = () => {
    ws.send(JSON.stringify({ filename: file.name, size: file.size }))
    file.arrayBuffer().then(buf => ws.send(buf))
  }

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    if (data.status === 'complete') {
      onComplete?.(data)
    } else if (data.status === 'error') {
      onError?.(new Error(data.detail))
    } else if (data.node) {
      onProgress?.(data)
    }
  }

  ws.onerror = () => onError?.(new Error('WebSocket connection failed'))
  ws.onclose = () => {}

  return () => ws.close()
}
