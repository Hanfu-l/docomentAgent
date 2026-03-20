const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export function getToken() {
  return localStorage.getItem('access_token') || ''
}

export function setToken(token) {
  localStorage.setItem('access_token', token)
}

export function clearToken() {
  localStorage.removeItem('access_token')
}

export async function apiFetch(path, { method = 'GET', headers = {}, body } = {}) {
  const token = getToken()
  const reqHeaders = {
    ...headers,
  }
  if (token) reqHeaders.Authorization = `Bearer ${token}`

  let reqBody = body
  if (body !== undefined && body !== null && !(body instanceof FormData) && typeof body !== 'string') {
    reqHeaders['Content-Type'] = 'application/json'
    reqBody = JSON.stringify(body)
  }

  const resp = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers: reqHeaders,
    body: reqBody,
  })

  const contentType = resp.headers.get('content-type') || ''
  const isJson = contentType.includes('application/json')
  const data = isJson ? await resp.json().catch(() => null) : await resp.text().catch(() => '')

  if (!resp.ok) {
    const msg = (data && data.detail) || (typeof data === 'string' ? data : '') || `HTTP ${resp.status}`
    const err = new Error(msg)
    err.status = resp.status
    err.data = data
    throw err
  }
  return data
}
