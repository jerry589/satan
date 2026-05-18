const backendOrigin = (typeof import.meta !== 'undefined' && import.meta.env && import.meta.env.VITE_BACKEND) ? import.meta.env.VITE_BACKEND : ''
const base = `${backendOrigin}/api/auth`

function getCookie(name) {
  const value = `; ${document.cookie}`
  const parts = value.split(`; ${name}=`)
  if (parts.length === 2) return parts.pop().split(';').shift()
  return ''
}

async function request(url, options = {}) {
  const token = localStorage.getItem('token') || ''
  const method = (options.method || 'GET').toUpperCase()
  const csrfToken = (typeof document !== 'undefined' && document.cookie) ? getCookie('csrftoken') : ''

  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {})
  }
  if (token) headers.Authorization = `Bearer ${token}`
  if (csrfToken && ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) headers['X-CSRFToken'] = csrfToken

  const res = await fetch(url, { credentials: 'include', ...options, headers })
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(text || `请求失败(${res.status})`)
  }
  return await res.json()
}

export function csrf() {
  return request(`${base}/csrf`, { method: 'GET' })
}

export function register({ username, email, password, role }) {
  return request(`${base}/register`, {
    method: 'POST',
    body: JSON.stringify({ username, email, password, role })
  })
}

export function verifyEmail(token) {
  const params = new URLSearchParams({ token })
  return request(`${base}/verify-email?${params.toString()}`, { method: 'GET' })
}

export function login({ username, password, role, rememberMe }) {
  return request(`${base}/login`, {
    method: 'POST',
    body: JSON.stringify({ username, password, role, rememberMe })
  })
}

export function me() {
  return request(`${base}/me`, { method: 'GET' })
}

export function refresh(refreshToken) {
  return request(`${base}/refresh`, {
    method: 'POST',
    body: JSON.stringify({ refreshToken })
  })
}

export function logout(refreshToken) {
  return request(`${base}/logout`, {
    method: 'POST',
    body: JSON.stringify({ refreshToken })
  })
}

export default { csrf, register, verifyEmail, login, me, refresh, logout }

