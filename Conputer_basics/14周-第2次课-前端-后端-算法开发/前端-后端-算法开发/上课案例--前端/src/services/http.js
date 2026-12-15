// Lightweight HTTP wrapper to decouple components from concrete endpoints
// Usage: request('/api/example_info/full_query', { method: 'POST', json: {} })

export const API_BASE = (import.meta?.env?.VITE_API_BASE ?? 'http://127.0.0.1:5000').replace(/\/$/, '')

export async function request(path, options = {}) {
  const { method = 'GET', headers = {}, json, body, signal, timeout = 15000 } = options

  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort('timeout'), timeout)

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      method,
      headers: {
        ...(json !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...headers
      },
      body: json !== undefined ? JSON.stringify(json) : body,
      signal: signal || ctrl.signal,
      credentials: 'same-origin'
    })

    const text = await res.text()
    let data
    try { data = text ? JSON.parse(text) : {} } catch { data = { raw: text } }
    if (!res.ok) {
      const msg = data?.message || `${res.status} ${res.statusText}`
      const err = new Error(msg)
      err.status = res.status
      err.data = data
      throw err
    }
    return data
  } finally {
    clearTimeout(timer)
  }
}

