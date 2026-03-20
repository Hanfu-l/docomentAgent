import { reactive } from 'vue'

import { apiFetch, clearToken, getToken, setToken } from '../lib/api'

export const authState = reactive({
  user: null,
  loading: false,
})

export async function restoreSession() {
  const token = getToken()
  if (!token) {
    authState.user = null
    return
  }
  authState.loading = true
  try {
    const me = await apiFetch('/auth/me')
    authState.user = me
  } catch {
    clearToken()
    authState.user = null
  } finally {
    authState.loading = false
  }
}

export async function login({ username, password }) {
  authState.loading = true
  try {
    const data = await apiFetch('/auth/login', { method: 'POST', body: { username, password } })
    setToken(data.access_token)
    authState.user = data.user
    return data.user
  } finally {
    authState.loading = false
  }
}

export function logout() {
  clearToken()
  authState.user = null
}
