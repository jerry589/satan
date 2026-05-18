const backendOrigin = (typeof import.meta !== 'undefined' && import.meta.env && import.meta.env.VITE_BACKEND) ? import.meta.env.VITE_BACKEND : ''
const base = `${backendOrigin}/api/analyst`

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
}

export function getMetrics({ days = 14, q = '', data_type = '', status = '', created_by = '', start = '', end = '' } = {}, options = {}) {
    const params = new URLSearchParams()
    if (q) params.append('q', q)
    if (data_type) params.append('data_type', data_type)
    if (status) params.append('status', status)
    if (created_by) params.append('created_by', created_by)
    if (start) params.append('start', start)
    if (end) params.append('end', end)
    if (!start && !end) params.append('days', String(days))
    return request(`${base}/metrics?${params.toString()}`, { method: 'GET', ...options })
}

export function listData({ q = '', data_type = '', status = '', created_by = '', start = '', end = '', page = 1, page_size = 20 } = {}, options = {}) {
    const params = new URLSearchParams()
    if (q) params.append('q', q)
    if (data_type) params.append('data_type', data_type)
    if (status) params.append('status', status)
    if (created_by) params.append('created_by', created_by)
    if (start) params.append('start', start)
    if (end) params.append('end', end)
    params.append('page', String(page))
    params.append('page_size', String(page_size))
    return request(`${base}/data?${params.toString()}`, { method: 'GET', ...options })
}

export function reviewData(id, { status, note = '' } = {}, options = {}) {
    return request(`${base}/data/${encodeURIComponent(id)}/review`, {
        method: 'PATCH',
        body: JSON.stringify({ status, note }),
        ...options
    })
}

export function getTargets(options = {}) {
    return request(`${base}/targets`, { method: 'GET', ...options })
}

export function getTargetProfile(target, options = {}) {
    const params = new URLSearchParams()
    params.append('target', target)
    return request(`${base}/profile?${params.toString()}`, { method: 'GET', ...options })
}

export function exportData(params = {}, options = {}) {
    const p = new URLSearchParams(params).toString()
    const token = localStorage.getItem('token')
    return fetch(`${base}/data/export?${p}`, {
        method: 'GET',
        headers: {
            'Authorization': `Bearer ${token}`
        },
        ...options
    }).then(async res => {
        if (!res.ok) {
            const text = await res.text().catch(() => '')
            throw new Error(text || '导出失败')
        }
        const blob = await res.blob()
        const disposition = res.headers.get('content-disposition')
        let filename = 'export.xlsx'
        if (disposition && disposition.includes('filename=')) {
            filename = disposition.split('filename=')[1].replace(/"/g, '')
        }
        const total = res.headers.get('X-Export-Total') || ''
        const byTypeRaw = res.headers.get('X-Export-ByType') || '{}'
        let byType = {}
        try {
            byType = JSON.parse(byTypeRaw)
        } catch (_) {
            byType = {}
        }
        const exportFilename = res.headers.get('X-Export-Filename') || filename
        return { blob, filename: exportFilename, total, byType }
    })
}
