const backendOrigin = (typeof import.meta !== 'undefined' && import.meta.env && import.meta.env.VITE_BACKEND) ? import.meta.env.VITE_BACKEND : ''
const base = `${backendOrigin}/api/dashboard`

function withTimeout(promise, ms = 15000) {
    return new Promise((resolve, reject) => {
        const id = setTimeout(() => reject(new Error('请求超时')), ms)
        promise
            .then((res) => {
                clearTimeout(id)
                resolve(res)
            })
            .catch((err) => {
                clearTimeout(id)
                reject(err)
            })
    })
}

async function request(url, options = {}) {
    try {
        const { timeout = 15000, ...fetchOptions } = options

        const token = localStorage.getItem('token') || ''
        const method = (fetchOptions.method || 'GET').toUpperCase()

        const getCookie = (name) => {
            const value = `; ${document.cookie}`
            const parts = value.split(`; ${name}=`)
            if (parts.length === 2) return parts.pop().split(';').shift()
            return ''
        }

        const csrfToken = (typeof document !== 'undefined' && document.cookie) ? getCookie('csrftoken') : ''
        const headers = {
            'Content-Type': 'application/json',
            ...(fetchOptions.headers || {})
        }
        if (token) {
            headers.Authorization = `Bearer ${token}`
        }
        if (csrfToken && ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
            headers['X-CSRFToken'] = csrfToken
        }

        const res = await withTimeout(
            fetch(url, {
                credentials: 'include',
                headers,
                ...fetchOptions
            }),
            timeout
        )
        if (!res.ok) {
            const text = await res.text().catch(() => '')
            throw new Error(text || `请求失败(${res.status})`)
        }
        const payload = await res.json()
        if (
            payload &&
            typeof payload === 'object' &&
            Object.prototype.hasOwnProperty.call(payload, 'code') &&
            payload.code !== 0
        ) {
            throw new Error(payload.message || '请求失败')
        }
        return payload
    } catch (err) {
        throw err
    }
}

export function getDashboardStats(options = {}) {
    return request(`${base}/stats`, { method: 'GET', ...options })
}
