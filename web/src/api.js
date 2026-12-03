import { shallowRef } from 'vue'

export const modelRequirement = shallowRef(null)
export const navigateToModels = Symbol('navigateToModels')

async function request(method, url, body, headers) {
  const res = await fetch(url, { method, body, headers })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const error = new Error(data.error || `${res.status} ${res.statusText}`)
    if (data.model_id) {
      error.modelsUrl = data.models_url
      modelRequirement.value = { message: error.message, url: error.modelsUrl }
    }
    throw error
  }
  return data
}

function environmentHeaders(key, json = false) {
  return {
    ...(key && { 'X-Studio-Setup-Key': key }),
    ...(json && { 'Content-Type': 'application/json' }),
  }
}

export const api = {
  health: () => request('GET', '/api/health'),
  presets: () => request('GET', '/api/presets'),
  environment: (key, check = false) => request('GET', check ? '/api/environment?check=1' : '/api/environment',
    undefined, environmentHeaders(key)),
  saveEnvironment: (key, settings) => request('POST', '/api/environment/configuration',
    JSON.stringify(settings), environmentHeaders(key, true)),
  installEnvironment: (key, target, source) => request('POST', `/api/environment/install/${encodeURIComponent(target)}`,
    JSON.stringify({ source }), environmentHeaders(key, true)),
  models: (source) => request('GET', `/api/models?source=${encodeURIComponent(source)}&storage=1`),
  model: (id) => request('GET', `/api/models/${encodeURIComponent(id)}`),
  pauseModel: (id, source) => request('POST', `/api/models/${encodeURIComponent(id)}/pause?source=${encodeURIComponent(source)}`),
  prepareModel: (id, source) => request('POST', `/api/models/${encodeURIComponent(id)}/prepare?source=${encodeURIComponent(source)}`),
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
