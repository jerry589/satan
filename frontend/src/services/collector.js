
const backendOrigin = (typeof import.meta !== 'undefined' && import.meta.env && import.meta.env.VITE_BACKEND) ? import.meta.env.VITE_BACKEND : ''
const base = `${backendOrigin}/api/collector`
const commonBase = `${backendOrigin}/api/common`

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
    if (token) headers.Authorization = `Bearer ${token}`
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

async function requestBlob(url, options = {}) {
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
        ...(fetchOptions.headers || {})
    }
    if (token) headers.Authorization = `Bearer ${token}`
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

    const blob = await res.blob()
    const disposition = res.headers.get('content-disposition') || ''
    const match = disposition.match(/filename="?([^"]+)"?/)
    const filename = match ? decodeURIComponent(match[1]) : 'export.csv'
    return { blob, filename }
}

async function requestForm(url, formData, options = {}) {
    const { timeout = 15000, ...fetchOptions } = options
    const token = localStorage.getItem('token') || ''
    const getCookie = (name) => {
        const value = `; ${document.cookie}`
        const parts = value.split(`; ${name}=`)
        if (parts.length === 2) return parts.pop().split(';').shift()
        return ''
    }
    const csrfToken = (typeof document !== 'undefined' && document.cookie) ? getCookie('csrftoken') : ''

    const headers = {
        ...(fetchOptions.headers || {})
    }
    if (token) headers.Authorization = `Bearer ${token}`
    if (csrfToken) headers['X-CSRFToken'] = csrfToken

    const res = await withTimeout(
        fetch(url, {
            method: 'POST',
            credentials: 'include',
            headers,
            body: formData,
            ...fetchOptions
        }),
        timeout
    )

    if (!res.ok) {
        const text = await res.text().catch(() => '')
        throw new Error(text || `请求失败(${res.status})`)
    }

    return await res.json()
}

const buildParams = (params = {}) => {
    const search = new URLSearchParams()
    Object.entries(params || {}).forEach(([key, value]) => {
        if (value === undefined || value === null || value === '') return
        if (Array.isArray(value)) {
            value.forEach((item) => search.append(key, item))
        } else {
            search.append(key, value)
        }
    })
    return search.toString()
}

const encodeTarget = (target) => encodeURIComponent(target || '')

export function startApiScan(target, authConfig = {}, { endpoints = [], ...options } = {}) {
    return request(`${base}/api-scan`, {
        method: 'POST',
        body: JSON.stringify({ target, auth_config: authConfig, endpoints }),
        timeout: 10000,
        ...options
    })
}

export function getApiScanStatus(taskId, options = {}) {
    return request(`${base}/api-scan/task/${taskId}`, {
        method: 'GET',
        timeout: 5000,
        ...options
    })
}

export function cancelApiScan(taskId, options = {}) {
    return request(`${base}/api-scan/task/${taskId}/cancel`, {
        method: 'POST',
        timeout: 5000,
        ...options
    })
}

export function nslookup(target, options = {}) {
    return request(`${base}/nslookup`, {
        method: 'POST',
        body: JSON.stringify({ target }),
        ...options
    })
}

export function whoisQuery(target, options = {}) {
    return request(`${base}/whois`, {
        method: 'POST',
        body: JSON.stringify({ target }),
        ...options
    })
}

export function subdomainScan(target, options = {}) {
    return request(`${base}/subdomains`, {
        method: 'POST',
        body: JSON.stringify({ target }),
        ...options
    })
}

export function generateWebshell(type, password, variant = '', options = {}) {
    return request(`${base}/webshell`, {
        method: 'POST',
        body: JSON.stringify({ type, password, variant }),
        ...options
    })
}

export function vulnScan({ target, targetFile, templatePath, templateFiles, templatePayload } = {}, options = {}) {
    const formData = new FormData()
    if (target) formData.append('target', target)
    if (targetFile) formData.append('targetFile', targetFile)
    if (templatePath) formData.append('templatePath', templatePath)
    if (Array.isArray(templateFiles)) {
        templateFiles.forEach((file) => {
            if (file) formData.append('templateFiles', file)
        })
    }
    if (templatePayload) formData.append('templatePayload', templatePayload)
    return requestForm(`${base}/vuln-scan`, formData, options)
}

export function getVulnTemplateCount(path = '', options = {}) {
    const query = buildParams({ path })
    const url = query ? `${base}/vuln-scan/template-count?${query}` : `${base}/vuln-scan/template-count`
    return request(url, { method: 'GET', ...options })
}

export function getVulnTaskStatus(taskId, options = {}) {
    return request(`${base}/vuln-scan/task/${taskId}/status`, { method: 'GET', ...options })
}

export function pauseResumeVulnTask(taskId, options = {}) {
    return request(`${base}/vuln-scan/task/${taskId}/pause`, { method: 'POST', ...options })
}

export function cancelVulnTask(taskId, options = {}) {
    return request(`${base}/vuln-scan/task/${taskId}/cancel`, { method: 'POST', ...options })
}

export function listDirectories(params = {}, options = {}) {
    const query = buildParams(params)
    const url = query ? `${commonBase}/fs/list?${query}` : `${commonBase}/fs/list`
    return request(url, { method: 'GET', ...options })
}

export function getTargetPorts(target, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/ports`, { method: 'GET', ...options })
}

export function getTargetTechStack(target, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/techstack`, { method: 'GET', ...options })
}

export function getCollectedData(params = {}, options = {}) {
    const query = buildParams(params)
    const url = query ? `${base}/data?${query}` : `${base}/data`
    return request(url, { method: 'GET', ...options })
}

export function exportCollectorVulns(params = {}, options = {}) {
    const query = buildParams(params)
    const url = query ? `${base}/vulns/export?${query}` : `${base}/vulns/export`
    return requestBlob(url, { method: 'GET', ...options })
}

export function listCollectorTasks(params = {}, options = {}) {
    const query = buildParams(params)
    const url = query ? `${base}/tasks?${query}` : `${base}/tasks`
    return request(url, { method: 'GET', ...options })
}

export function createCollectorTask(payload, options = {}) {
    return request(`${base}/tasks`, {
        method: 'POST',
        body: JSON.stringify(payload || {}),
        ...options
    })
}

export function updateCollectorTask(taskId, payload, options = {}) {
    return request(`${base}/tasks/${encodeURIComponent(taskId)}`, {
        method: 'PUT',
        body: JSON.stringify(payload || {}),
        ...options
    })
}

export function deleteCollectorTask(taskId, options = {}) {
    return request(`${base}/tasks/${encodeURIComponent(taskId)}`, {
        method: 'DELETE',
        ...options
    })
}

export function deleteTaskAttachment(taskId, url, options = {}) {
    return request(`${base}/tasks/${encodeURIComponent(taskId)}/attachments`, {
        method: 'DELETE',
        body: JSON.stringify({ url }),
        ...options
    })
}

export function detectWafAsync(target, { timeout = 30, bypass = 'none' } = {}, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/waf`, {
        method: 'POST',
        body: JSON.stringify({ timeout, bypass }),
        ...options
    })
}

export function pollWafTask(target, taskId, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/waf/task/${encodeURIComponent(taskId)}`, { method: 'GET', ...options })
}

export function cancelWafTask(target, taskId, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/waf/task/${encodeURIComponent(taskId)}/cancel`, { method: 'POST', ...options })
}

export async function exportWafReport(target, { format = 'json', timeout = 30 } = {}, options = {}) {
    const encoded = encodeTarget(target)
    const query = buildParams({ format, timeout })
    const url = query ? `${base}/targets/${encoded}/waf/report?${query}` : `${base}/targets/${encoded}/waf/report`
    const token = localStorage.getItem('token') || ''
    const headers = { ...(options.headers || {}) }
    if (token) headers.Authorization = `Bearer ${token}`
    const res = await fetch(url, { method: 'GET', credentials: 'include', headers, ...options })
    if (!res.ok) {
        const text = await res.text().catch(() => '')
        throw new Error(text || `请求失败(${res.status})`)
    }
    const contentType = res.headers.get('content-type') || ''
    if (contentType.includes('application/json')) {
        const payload = await res.json()
        if (payload && typeof payload === 'object' && Object.prototype.hasOwnProperty.call(payload, 'code') && payload.code !== 0) {
            const error = new Error(payload.message || '请求失败')
            error.code = payload.code
            throw error
        }
        return payload.data ?? payload
    }
    return await res.text()
}

export function detectCmsAsync(target, { timeout = 30 } = {}, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/cms`, {
        method: 'POST',
        body: JSON.stringify({ timeout }),
        ...options
    })
}

export function pollCmsTask(target, taskId, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/cms/task/${encodeURIComponent(taskId)}`, { method: 'GET', ...options })
}

export function cancelCmsTask(target, taskId, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/cms/task/${encodeURIComponent(taskId)}/cancel`, { method: 'POST', ...options })
}

export function discoverHostsAsync(network, { timeout = 1000, max_workers = 100 } = {}, options = {}) {
    const encoded = encodeTarget(network)
    return request(`${base}/networks/${encoded}/hosts`, {
        method: 'POST',
        body: JSON.stringify({ timeout, max_workers }),
        ...options
    })
}

export function pollHostsTask(network, taskId, options = {}) {
    const encoded = encodeTarget(network)
    return request(`${base}/networks/${encoded}/hosts/task/${encodeURIComponent(taskId)}`, { method: 'GET', ...options })
}

export function cancelHostsTask(network, taskId, options = {}) {
    const encoded = encodeTarget(network)
    return request(`${base}/networks/${encoded}/hosts/task/${encodeURIComponent(taskId)}/cancel`, { method: 'POST', ...options })
}

export function scanPortsAsync(target, { ports = '', timeout = 1000, max_workers = 100 } = {}, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/ports`, {
        method: 'POST',
        body: JSON.stringify({ ports, timeout, max_workers }),
        ...options
    })
}

export function pollPortTask(target, taskId, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/ports/task/${encodeURIComponent(taskId)}`, { method: 'GET', ...options })
}

export function cancelPortTask(target, taskId, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/ports/task/${encodeURIComponent(taskId)}/cancel`, { method: 'POST', ...options })
}

export function scanDirectories(target, { timeout = 30, threads = 10, tech_stack = '' } = {}, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/directories`, {
        method: 'POST',
        body: JSON.stringify({ timeout, threads, tech_stack }),
        ...options
    })
}

export function scanDirectoriesAsync(target, { timeout = 30, threads = 10, tech_stack = '' } = {}, options = {}) {
    return scanDirectories(target, { timeout, threads, tech_stack }, options)
}

export function pollDirectoryTask(target, taskId, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/directories/task/${encodeURIComponent(taskId)}`, { method: 'GET', ...options })
}

export function cancelDirectoryTask(target, taskId, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/directories/task/${encodeURIComponent(taskId)}/cancel`, { method: 'POST', ...options })
}

export function getAnalysisRules(options = {}) {
    return request(`${base}/analysis/rules`, { method: 'GET', ...options })
}

export function uploadAnalysisRules(rules, options = {}) {
    return request(`${base}/analysis/rules`, {
        method: 'POST',
        body: JSON.stringify({ rules }),
        ...options
    })
}

export function clearAnalysisRules(options = {}) {
    return request(`${base}/analysis/rules`, { method: 'DELETE', ...options })
}

export function analyzeTargetByRules(target, options = {}) {
    const encoded = encodeTarget(target)
    return request(`${base}/targets/${encoded}/analysis`, { method: 'POST', ...options })
}
