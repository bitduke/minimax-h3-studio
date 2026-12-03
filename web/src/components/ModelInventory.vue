<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { PhArrowDown, PhPause } from '@phosphor-icons/vue'
import { api } from '../api'

const props = defineProps({ selected: String })
const sourceLabels = { 'hf-mirror': 'HF Mirror', huggingface: 'Hugging Face (official)' }
const source = ref('hf-mirror')
try {
  if (localStorage.getItem('h3.hfSource') === 'huggingface') source.value = 'huggingface'
} catch { /* storage unavailable */ }
const models = ref(null)
const storage = ref(null)
const storageTotal = computed(() => storage.value ? storage.value.installed_bytes + storage.value.partial_bytes : null)
const filter = ref('all')
const error = ref('')
const requests = ref({})
const expanded = ref({})
const copied = ref(null)
const states = {
  ready: 'Ready', missing: 'Missing', queued: 'Queued', downloading: 'Downloading',
  pausing: 'Pausing', paused: 'Paused', failed: 'Failed', unavailable: 'Unavailable',
}
const active = new Set(['queued', 'downloading', 'pausing'])
const installed = computed(() => models.value?.filter((model) => model.status === 'ready').length ?? 0)
const downloading = computed(() => models.value?.filter((model) => active.has(model.status)).length ?? 0)
const groups = computed(() => {
  const result = new Map()
  for (const model of models.value ?? []) {
    if (filter.value === 'missing' && model.status === 'ready') continue
    if (filter.value === 'downloads' && !active.has(model.status) && !['failed', 'paused'].includes(model.status)) continue
    if (!result.has(model.category)) result.set(model.category, [])
    result.get(model.category).push({ ...model, transfer: progress(model) })
  }
  return result
})

let timer
let copyTimer
let mounted = false
let refreshVersion = 0

async function refresh() {
  const version = ++refreshVersion
  try {
    const result = await api.models(source.value)
    if (version !== refreshVersion || !mounted) return
    models.value = result.models ?? result
    storage.value = result.storage ?? null
    error.value = ''
  } catch (err) {
    if (version === refreshVersion && mounted) error.value = err.message
  } finally {
    if (version === refreshVersion && mounted) timer = setTimeout(refresh, 1500)
  }
}

async function change(model, action) {
  requests.value[model.id] = { busy: true, error: '' }
  const requestedSource = source.value
  try {
    const updated = await action(model.id, requestedSource)
    if (source.value === requestedSource) {
      models.value = models.value.map((item) => item.id === model.id ? updated : item)
    }
  } catch (err) {
    requests.value[model.id].error = err.message
  } finally {
    requests.value[model.id].busy = false
    clearTimeout(timer)
    if (mounted) refresh()
  }
}

async function copyUrl(modelId, url, event) {
  const text = event.currentTarget.previousElementSibling
  let label = 'Copied'
  try {
    await navigator.clipboard.writeText(url)
  } catch {
    const selection = window.getSelection()
    const range = document.createRange()
    range.selectNodeContents(text)
    selection.removeAllRanges()
    selection.addRange(range)
    try {
      if (!document.execCommand('copy')) label = 'Selected'
    } catch {
      label = 'Selected'
    }
  }
  copied.value = { modelId, url, label }
  clearTimeout(copyTimer)
  copyTimer = setTimeout(() => { copied.value = null }, 2000)
}

watch(source, (value) => {
  try { localStorage.setItem('h3.hfSource', value) } catch { /* storage unavailable */ }
  clearTimeout(timer)
  if (mounted) refresh()
})

watch(() => [props.selected, !!models.value], async ([id, loaded]) => {
  if (!id || !loaded) return
  filter.value = 'all'
  expanded.value[id] = true
  await nextTick()
  document.getElementById(id)?.scrollIntoView({ block: 'nearest' })
}, { immediate: true })

onMounted(() => {
  mounted = true
  refresh()
})
onUnmounted(() => {
  mounted = false
  clearTimeout(timer)
  clearTimeout(copyTimer)
})

function bytes(value) {
  if (value == null) return '—'
  const scales = ['B', 'KiB', 'MiB', 'GiB', 'TiB']
  let unit = 0
  while (value >= 1024 && unit < scales.length - 1) {
    value /= 1024
    unit++
  }
  return `${value.toFixed(unit ? 1 : 0)} ${scales[unit]}`
}

function progress(model) {
  const known = model.files.every((file) => file.size != null)
  return {
    ready: model.files.filter((file) => file.ready).length,
    done: model.files.reduce((total, file) => total + file.downloaded, 0),
    total: known ? model.files.reduce((total, file) => total + file.size, 0) : null,
  }
}

function buttonText(model) {
  if (model.status === 'paused') return 'Resume'
  if (model.status === 'failed') return 'Retry'
  return model.status === 'missing' && model.files.some((file) => !file.ready && file.downloaded > 0) ? 'Resume' : 'Download'
}
</script>

<template>
  <section class="model-inventory" aria-labelledby="models-title">
    <header class="inventory-heading">
      <h1 id="models-title">Models</h1>
      <p>Download the models you want to use. Ready models stay available while downloads run.</p>
      <div v-if="storageTotal != null" class="storage-summary" aria-label="Model storage on disk">
        <span>Model storage on disk</span>
        <strong class="mono">{{ bytes(storageTotal) }}</strong>
        <span v-if="storage.partial_bytes" class="storage-detail">Includes {{ bytes(storage.partial_bytes) }} in partial downloads</span>
      </div>
      <label class="source-picker">
        <span>Hugging Face source</span>
        <select v-model="source" class="input">
          <option v-for="(label, id) in sourceLabels" :key="id" :value="id">{{ label }}</option>
        </select>
      </label>
      <div v-if="models?.length" class="inventory-tools">
        <div class="filters" aria-label="Filter models">
          <button v-for="[id, label] in [['all', 'All models'], ['missing', 'Not ready'], ['downloads', 'Downloads']]"
            :key="id" type="button" class="btn small" :aria-pressed="filter === id" @click="filter = id">{{ label }}</button>
        </div>
        <span class="counts mono">{{ installed }} / {{ models.length }} ready<span v-if="downloading"> · {{ downloading }} active</span></span>
      </div>
    </header>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else-if="models === null" class="muted">Loading models…</p>
    <p v-else-if="!models.length" class="muted">Model management is unavailable on this server.</p>
    <p v-else-if="!groups.size" class="muted">{{ filter === 'downloads' ? 'No downloads to show.' : 'All models are ready.' }}</p>

    <section v-for="[category, items] in groups" :key="category" class="model-group">
      <h2>{{ category }}</h2>
      <article v-for="model in items" :id="model.id" :key="model.id" class="model" :class="{ selected: selected === model.id }">
        <div class="model-body">
          <div class="model-overview">
            <div>
              <h3>{{ model.label }}</h3>
              <div class="model-status">
                <span class="state" :class="model.status">{{ states[model.status] }}</span>
                <span class="mono">{{ model.transfer.ready }}/{{ model.files.length }} files<span v-if="model.transfer.total"> · {{ bytes(model.transfer.total) }}</span></span>
              </div>
            </div>
            <button v-if="model.status === 'queued' || model.status === 'downloading'" type="button" class="btn small"
              :aria-label="`Pause ${model.label}`" :disabled="requests[model.id]?.busy" @click="change(model, api.pauseModel)">
              <PhPause :size="15" /> Pause
            </button>
            <button v-else-if="['missing', 'paused', 'failed'].includes(model.status)" type="button" class="btn small download"
              :aria-label="`${buttonText(model)} ${model.label}`" :disabled="requests[model.id]?.busy" @click="change(model, api.prepareModel)">
              <PhArrowDown :size="15" /> {{ buttonText(model) }}
            </button>
          </div>
          <div v-if="active.has(model.status) || (model.status !== 'ready' && model.transfer.done)" class="transfer">
            <progress v-if="model.status === 'downloading' || model.status === 'pausing' || model.transfer.total" :value="model.transfer.total ? Math.min(model.transfer.done, model.transfer.total) : undefined"
              :max="model.transfer.total || 1" :aria-label="`${model.label} download progress`" />
            <div class="transfer-details mono">
              <span v-if="model.phase || model.source">{{ [model.phase, sourceLabels[model.source]].filter(Boolean).join(' · ') }}</span>
              <span>{{ bytes(model.transfer.done) }}<template v-if="model.transfer.total"> / {{ bytes(model.transfer.total) }}</template></span>
            </div>
          </div>
          <p v-if="model.message || requests[model.id]?.error" class="error" role="alert">{{ requests[model.id]?.error || model.message }}</p>
        </div>

        <details :open="expanded[model.id] || undefined" @toggle="expanded[model.id] = $event.target.open">
          <summary>Model files</summary>
          <div v-for="file in model.files" :key="file.location || file.name" class="model-file">
            <div class="file-heading">
              <span>{{ file.name }}</span>
              <span class="mono file-size">
                <template v-if="!file.ready && file.downloaded">{{ bytes(file.downloaded) }} / </template>{{ bytes(file.size) }}
              </span>
            </div>
            <dl class="file-locations">
              <div v-if="file.location">
                <dt>Server path</dt>
                <dd><code class="mono">{{ file.location }}</code></dd>
              </div>
              <div v-if="file.download_url">
                <dt>Download URL</dt>
                <dd class="download-url">
                  <code class="mono">{{ file.download_url }}</code>
                  <button type="button" class="btn small" :aria-label="`Copy download URL for ${file.name}`"
                    @click="copyUrl(model.id, file.download_url, $event)">
                    <span aria-live="polite">{{ copied?.modelId === model.id && copied.url === file.download_url ? copied.label : 'Copy' }}</span>
                  </button>
                </dd>
              </div>
            </dl>
          </div>
          <div v-if="model.runtime" class="model-file">
            <span>Runtime location</span>
            <code class="mono">{{ model.runtime }}</code>
          </div>
        </details>
      </article>
    </section>
  </section>
</template>

<style scoped>
.model-inventory { max-width: 1080px; width: 100%; }
.inventory-heading { margin: 4px 0 24px; }
h1 { font-size: clamp(24px, 4vw, 34px); letter-spacing: -.045em; margin: 0 0 7px; }
.inventory-heading p { margin: 0 0 18px; color: var(--muted); font-size: 13px; }
.inventory-tools, .model-overview, .model-status, .file-heading, .transfer-details {
  display: flex; justify-content: space-between; align-items: center; gap: 10px;
}
.inventory-tools { flex-wrap: wrap; }
.storage-summary { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; padding: 10px 12px; margin-bottom: 16px; border: 1px solid var(--line); border-radius: 8px; background: var(--surface); font-size: 12px; }
.storage-summary strong { font-size: 16px; }
.storage-detail { font-size: 11px; color: var(--muted); }
.source-picker { display: flex; flex-wrap: wrap; align-items: center; gap: 7px 10px; margin-bottom: 16px; font-size: 12px; }
.source-picker .input { width: auto; max-width: 100%; }
.filters { display: flex; gap: 5px; flex-wrap: wrap; }
.filters [aria-pressed="true"], .download { color: var(--accent); background: var(--accent-soft); border-color: var(--accent); }
.counts, .model-status, .file-size, .transfer-details { font-size: 11px; color: var(--muted); }
.model-group { margin: 0 0 24px; }
h2 { font-size: 14px; margin: 0 0 8px; }
.model { border: 1px solid var(--line); border-radius: 12px; background: var(--surface); margin: 0 0 8px; scroll-margin-top: calc(var(--header-height) + 16px); }
.model.selected { border-color: var(--accent); }
.model-body { padding: 12px 14px 8px; }
h3 { margin: 0 0 5px; font-size: 14px; }
.model-status { justify-content: flex-start; flex-wrap: wrap; }
.state { font-weight: 650; color: var(--text-2); }
.state.ready { color: var(--text); }
.state.downloading, .state.queued { color: var(--accent); }
.state.failed { color: var(--live); }
.model-overview .btn { flex-shrink: 0; }
.transfer { margin-top: 9px; }
.transfer-details { flex-wrap: wrap; overflow-wrap: anywhere; margin-top: 3px; }
progress { width: 100%; height: 5px; display: block; accent-color: var(--accent); }
details { margin: 0 14px; padding: 0 0 9px; font-size: 12px; }
summary { cursor: pointer; color: var(--text-2); width: fit-content; }
details[open] summary { margin-bottom: 8px; }
.model-file { padding: 7px 0; border-top: 1px solid var(--line); }
.file-heading span:first-child, code { overflow-wrap: anywhere; }
.file-heading { align-items: baseline; }
.file-size { flex-shrink: 0; text-align: right; }
code { display: block; color: var(--muted); font-size: 11px; margin-top: 4px; }
.file-locations { display: grid; gap: 5px; margin: 5px 0 0; font-size: 11px; }
.file-locations div { display: grid; grid-template-columns: 77px minmax(0, 1fr); gap: 6px; }
.file-locations dt { color: var(--muted); }
.file-locations dd { margin: 0; overflow-wrap: anywhere; }
.file-locations code { margin: 0; }
.download-url { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: start; gap: 8px; }
.download-url code { user-select: text; }
.download-url .btn { min-width: 60px; justify-content: center; }
.error { margin: 6px 0; }
@media (max-width: 700px) {
  .model-body { padding-inline: 10px; }
  details { margin-inline: 10px; }
  .model-overview { align-items: flex-start; }
  .model { scroll-margin-top: 8px; }
}
</style>
