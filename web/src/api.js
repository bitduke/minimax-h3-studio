async function request(method, url, body) {
  const res = await fetch(url, { method, body })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.error || `${res.status} ${res.statusText}`)
  return data
}

export const api = {
  health: () => request('GET', '/api/health'),
  presets: () => request('GET', '/api/presets'),
  job: (id) => request('GET', `/api/jobs/${id}`),
  // One page of jobs, newest first, plus the total from X-Total-Count.
  jobs: async (limit, offset = 0, kind = '', imageModel = '', audioModel = '', before = null) => {
    const query = new URLSearchParams({ limit, offset })
    if (kind) query.set('kind', kind)
    if (imageModel) query.set('image_model', imageModel)
    if (audioModel) query.set('audio_model', audioModel)
    if (before) query.set('before', `${before.created_at},${before.id}`)
    const res = await fetch(`/api/jobs?${query}`)
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
    const items = await res.json()
    return { items, total: Number(res.headers.get('X-Total-Count') ?? items.length) }
  },
  create: (form) => request('POST', '/api/jobs', form),
  cancel: (id) => request('POST', `/api/jobs/${id}/cancel`),
  upscale: (id, upscaler, target) => {
    const form = new FormData()
    form.append('upscaler', upscaler)
    form.append('target', target)
    return request('POST', `/api/jobs/${id}/upscale`, form)
  },
  exportVideo: async (id, fps, signal) => {
    const res = await fetch(`/api/jobs/${id}/export`, {
      method: 'POST', body: new URLSearchParams({ fps }), signal,
    })
    if (!res.ok) {
      const data = await res.json().catch(() => ({}))
      throw new Error(data.error || `${res.status} ${res.statusText}`)
    }
    return res.blob()
  },
  remove: (id) => request('DELETE', `/api/jobs/${id}`),
  dictate: (blob, filename = 'recording.webm', language = 'auto') => {
    const form = new FormData()
    form.append('audio', blob, filename)
    if (language && language !== 'auto') form.append('language', language)
    return request('POST', '/api/dictate', form)
  },
}
