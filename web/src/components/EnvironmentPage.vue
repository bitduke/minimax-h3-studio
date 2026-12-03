<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { PhArrowClockwise, PhArrowRight } from '@phosphor-icons/vue'
import { api } from '../api'

const emit = defineEmits(['ready', 'navigate'])
const environment = ref(null)
const draft = reactive({})
const setupKey = ref('')
const adminKey = ref('')
const keyError = ref('')
const error = ref('')
const saving = ref(false)
const waiting = ref(false)
const reconnect = ref('')
const action = ref('')
let epoch = 0
let timer
let mounted = false
const checks = computed(() => environment.value?.checks || [])
const installing = computed(() => environment.value?.installation?.status === 'installing')
const unlocked = computed(() => !!environment.value?.admin && !saving.value && !waiting.value && !installing.value)
const canInstall = computed(() => unlocked.value && environment.value?.can_install && !action.value)
const grouped = computed(() => [
  { label: 'Host', checks: checks.value.filter((check) => check.action === 'host') },
  { label: 'Core runtime', checks: checks.value.filter((check) => check.action === 'core'), action: 'core', button: 'Install core runtime' },
  { label: 'Extras', checks: checks.value.filter((check) => ['turbo', 'kitchen'].includes(check.action)) },
])
const states = {
  unknown: 'Pending check', ready: 'Ready', missing: 'Missing', disabled: 'Disabled',
  unavailable: 'Unavailable', installing: 'Installing', downloading: 'Downloading',
  queued: 'Queued', paused: 'Paused', pausing: 'Pausing', failed: 'Failed',
}
const mainFields = [
  ['data', 'Studio data directory'],
  ['comfyui', 'ComfyUI directory'],
]
const advancedFields = [
  ['python', 'Python executable'],
  ['audio_cpp_dir', 'audio.cpp directory'],
  ['audio_tools_dir', 'SoulX and AuK directory'],
  ['pip_index', 'PyPI mirror'],
  ['strata_dir', 'Strata directory'],
  ['strata_config', 'Strata configuration file'],
]

async function refresh({ check = false, unlock = false } = {}) {
  clearTimeout(timer)
  const version = ++epoch
  try {
    const info = await api.environment(adminKey.value, check)
    if (!mounted || version !== epoch) return
    if (unlock) {
      keyError.value = info.admin ? '' : 'The setup key was not accepted. Use the HTTPS address.'
      if (info.admin) setupKey.value = ''
    }
    if (!environment.value || (waiting.value && !info.restarting)) Object.assign(draft, info.configuration)
    if (waiting.value && !info.restarting) {
      waiting.value = false
      emit('ready')
    }
    if (environment.value?.setup_required && !info.setup_required) emit('ready')
    environment.value = info
  } catch (err) {
    if (!environment.value && !waiting.value) error.value = err.message
  } finally {
    if (version === epoch && mounted) timer = setTimeout(refresh, waiting.value ? 900 : 1800)
  }
}

function unlock() {
  adminKey.value = setupKey.value.trim()
  refresh({ unlock: true })
}

function useManagedPaths() {
  Object.assign(draft, environment.value.managed_paths)
}

function advancedPlaceholder(key) {
  const { configuration, default_paths, managed_paths } = environment.value
  if (key === 'audio_cpp_dir' && draft.comfyui !== configuration.comfyui) {
    return draft.comfyui ? 'Next to the selected ComfyUI directory' : 'Inside the Studio data directory'
  }
  if ((key === 'audio_tools_dir' || (key === 'audio_cpp_dir' && !draft.comfyui)) && draft.data !== configuration.data) {
    return 'Inside the selected Studio data directory'
  }
  return default_paths?.[key] ?? managed_paths[key]
}

async function save() {
  saving.value = true
  error.value = ''
  try {
    const reply = await api.saveEnvironment(adminKey.value, draft)
    reconnect.value = reply.reconnect_url || ''
    waiting.value = true
    if (reconnect.value) clearTimeout(timer)
    else refresh()
  } catch (err) {
    error.value = err.message
  } finally {
    saving.value = false
  }
}

async function install(target) {
  action.value = target
  error.value = ''
  let source = 'hf-mirror'
  try { if (localStorage.getItem('h3.hfSource') === 'huggingface') source = 'huggingface' } catch { /* storage */ }
  try {
    await api.installEnvironment(adminKey.value, target, source)
    refresh()
  } catch (err) {
    error.value = err.message
  } finally {
    action.value = ''
  }
}

function gib(value) {
  return value == null ? '—' : `${(value / 1024 ** 3).toFixed(1)} GiB free`
}

function runtimeProgress(runtime) {
  const total = runtime.files.reduce((sum, file) => sum + (file.size ?? 0), 0)
  const downloaded = runtime.files.reduce((sum, file) => sum + file.downloaded, 0)
  return runtime.files.every((file) => file.size != null) && total ? Math.min(100, downloaded / total * 100) : undefined
}

onMounted(() => { mounted = true; refresh() })
onUnmounted(() => { mounted = false; clearTimeout(timer) })
</script>

<template>
  <section class="environment" aria-labelledby="environment-title">
    <header class="heading">
      <div>
        <h1 id="environment-title">Environment</h1>
        <p>Configure this server, check dependencies, and install the runtimes you need.</p>
      </div>
      <button v-if="environment" type="button" class="btn small" :disabled="environment.checking" @click="refresh({ check: true })">
        <PhArrowClockwise :size="15" /> {{ environment.checking ? 'Checking…' : 'Check again' }}
      </button>
    </header>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="!environment" class="muted" role="status">Reading the server configuration…</p>
    <template v-else>
      <div v-if="waiting || environment.restarting" class="notice" role="status">
        <span>Applying configuration. Studio is restarting…</span>
        <a v-if="reconnect" :href="reconnect">Open Studio at its new address</a>
      </div>
      <div v-else-if="environment.setup_required" class="notice" role="status">
        <strong>Setup required</strong>
        <span>{{ environment.issue }}</span>
      </div>
      <div v-if="environment.tls_error" class="notice" role="status">
        <strong>HTTPS</strong><span>{{ environment.tls_error }}</span>
      </div>

      <div class="environment-layout">
        <div class="settings-column">
          <section class="panel" aria-labelledby="configuration-title">
            <h2 id="configuration-title">Configuration</h2>
            <form v-if="!environment.admin" class="unlock" @submit.prevent="unlock">
              <label class="field-label" for="setup-key">Setup key</label>
              <div class="inline-field">
                <input id="setup-key" v-model="setupKey" class="input" type="password" autocomplete="off" />
                <button type="submit" class="btn small" :disabled="!setupKey.trim()">Unlock</button>
              </div>
              <p class="muted">To make changes remotely, use HTTPS and get the key on the GPU host.</p>
              <code class="mono key-command">python3 server/environment_config.py --setup-key</code>
              <p v-if="keyError" class="error" role="alert">{{ keyError }}</p>
            </form>
            <form class="configuration" @submit.prevent="save">
              <fieldset :disabled="!unlocked">
                <label v-for="[key, label] in mainFields" :key="key">
                  <span class="field-label">{{ label }}</span>
                  <input v-model.trim="draft[key]" class="input mono" type="text" :placeholder="environment.managed_paths[key]" required />
                </label>
                <button type="button" class="btn small" @click="useManagedPaths">Use managed ComfyUI and Python</button>
                <details>
                  <summary>Advanced settings</summary>
                  <div class="advanced">
                    <label v-for="[key, label] in advancedFields" :key="key">
                      <span class="field-label">{{ label }}</span>
                      <input v-model.trim="draft[key]" class="input mono" type="text" :placeholder="advancedPlaceholder(key)"
                        :aria-label="label" :aria-describedby="['audio_cpp_dir', 'audio_tools_dir'].includes(key) ? `hint-${key}` : undefined" />
                      <small v-if="key === 'audio_cpp_dir'" id="hint-audio_cpp_dir" class="muted">
                        Leave blank to use the audio.cpp folder {{ draft.comfyui ? 'next to ComfyUI' : 'under Studio data' }}.
                      </small>
                      <small v-if="key === 'audio_tools_dir'" id="hint-audio_tools_dir" class="muted">
                        Leave blank to use the audio_tools folder under Studio data.
                      </small>
                    </label>
                    <label class="checkbox"><input v-model="draft.https_enabled" type="checkbox" /> Enable HTTPS</label>
                    <label v-if="draft.https_enabled">
                      <span class="field-label">HTTPS port</span>
                      <input v-model.number="draft.https_port" class="input mono" type="number" min="1" max="65535" required />
                    </label>
                    <p class="muted">HTTP port {{ environment.http_port }} is managed by the launcher.</p>
                  </div>
                </details>
                <button type="submit" class="btn primary">{{ saving ? 'Saving…' : 'Save and restart' }}</button>
              </fieldset>
            </form>
          </section>

          <section class="panel" aria-labelledby="storage-title">
            <h2 id="storage-title">Storage</h2>
            <dl class="storage">
              <div v-for="disk in environment.storage" :key="disk.id" class="check-row">
                <dt>{{ disk.label }}</dt>
                <dd class="muted">{{ disk.writable ? gib(disk.free) : disk.path ? 'Write access required' : 'Not configured' }}</dd>
                <dd v-if="disk.path" class="detail mono">{{ disk.path }}</dd>
              </div>
            </dl>
          </section>
        </div>

        <div class="diagnostics-column">
          <section v-for="group in grouped" :key="group.label" class="panel">
            <h2>{{ group.label }}</h2>
            <p v-for="gpu in group.label === 'Host' ? environment.gpu : []" :key="gpu" class="gpu mono">{{ gpu }}</p>
            <div v-for="check in group.checks" :key="check.id" class="check-row">
              <span>{{ check.label }}</span>
              <span class="state" :class="check.status">{{ states[check.status] || check.status }}</span>
              <span v-if="check.detail" class="detail">{{ check.detail }}</span>
              <button v-if="check.action === 'turbo' && check.status === 'missing'" type="button" class="btn small"
                :disabled="!canInstall" @click="install('turbo')">Install node</button>
              <button v-if="check.action === 'kitchen' && check.status === 'missing'" type="button" class="btn small"
                :disabled="!canInstall || environment.setup_required" @click="install('kitchen')">Build CUDA backend</button>
            </div>
            <p v-if="group.label === 'Host' && group.checks.some(check => check.status === 'missing')" class="muted">
              System packages and NVIDIA drivers are installed on the GPU host.
            </p>
            <button v-if="group.action && (environment.setup_required || group.checks.some(check => check.status === 'missing'))"
              type="button" class="btn primary small" :disabled="!canInstall || !environment.configuration.comfyui" @click="install(group.action)">
              {{ action === group.action ? 'Starting…' : group.button }}
            </button>
            <p v-if="group.action && environment.diagnostics_error" class="error">{{ environment.diagnostics_error }}</p>
            <p v-if="group.action && !environment.can_install" class="muted">Automatic installation requires the Linux x86-64 GPU host.</p>
          </section>

          <section class="panel" aria-labelledby="runtimes-title">
            <h2 id="runtimes-title">Feature runtimes</h2>
            <div v-for="runtime in environment.runtimes" :key="runtime.id" class="check-row">
              <span>{{ runtime.label }}</span>
              <span class="state" :class="runtime.status">
                {{ runtime.id === 'audio-cpp-runtime' && runtime.status === 'ready'
                  ? environment.audio_runtime_running ? 'Running' : 'Installed · Idle'
                  : states[runtime.status] || runtime.status }}
              </span>
              <code v-if="runtime.path" class="detail mono">{{ runtime.path }}</code>
              <span v-if="runtime.message" class="detail">{{ runtime.message }}</span>
              <progress v-if="['downloading', 'queued'].includes(runtime.status)" class="detail"
                :value="runtimeProgress(runtime)" max="100" :aria-label="`${runtime.label} installation progress`" />
              <button v-if="['missing', 'failed', 'paused'].includes(runtime.status)" type="button" class="btn small"
                :disabled="!canInstall" @click="install(runtime.id)">{{ runtime.status === 'failed' ? 'Retry' : 'Install' }}</button>
            </div>
            <div class="check-row"><span>FFmpeg</span><span class="state">{{ environment.ffmpeg ? 'Ready' : 'Missing' }}</span></div>
            <div class="check-row"><span>Strata</span><span class="state">{{ states[environment.strata] }}</span></div>
            <a v-if="!environment.setup_required" class="model-link" href="/models" @click="emit('navigate', $event)">
              Manage model downloads <PhArrowRight :size="14" />
            </a>
          </section>
        </div>
      </div>
      <section v-if="environment.installation" class="panel install-log" aria-labelledby="installation-title">
        <h2 id="installation-title">Installation</h2>
        <p role="status">{{ states[environment.installation.status] }}<template v-if="environment.installation.message"> · {{ environment.installation.message }}</template></p>
        <details v-if="environment.log?.length" open>
          <summary>Installer log</summary>
          <pre class="mono">{{ environment.log.join('\n') }}</pre>
        </details>
      </section>
    </template>
  </section>
</template>

<style scoped>
.environment { max-width: 1150px; width: 100%; }
.heading { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin: 4px 0 18px; }
h1 { margin: 0 0 7px; font-size: clamp(24px, 4vw, 34px); letter-spacing: -.045em; }
.heading p, .muted { color: var(--muted); font-size: 12px; margin: 4px 0; }
.heading button { flex-shrink: 0; }
.notice { display: grid; gap: 5px; margin-bottom: 15px; padding: 11px 14px; background: var(--accent-soft); border-radius: 10px; font-size: 13px; overflow-wrap: anywhere; }
.environment-layout { display: grid; grid-template-columns: minmax(0, .95fr) minmax(0, 1.05fr); gap: 15px; align-items: start; }
.panel { margin: 0 0 12px; padding: 13px 15px; background: var(--surface); border: 1px solid var(--line); border-radius: 12px; }
h2 { margin: 0 0 12px; font-size: 14px; }
fieldset { display: grid; gap: 12px; padding: 0; border: none; min-width: 0; margin: 0; }
fieldset button, .check-row button { justify-self: start; }
input:not([type=checkbox]) { width: 100%; font-size: 12px; }
.advanced { display: grid; gap: 10px; margin-top: 10px; }
.checkbox { display: flex; align-items: center; gap: 8px; font-size: 12px; }
summary { cursor: pointer; font-size: 12px; }
.inline-field { display: flex; align-items: center; gap: 8px; }
.unlock { padding-bottom: 12px; margin-bottom: 13px; border-bottom: 1px solid var(--line); }
.key-command { font-size: 10px; overflow-wrap: anywhere; }
.storage { margin: 0; }
.storage dd { margin: 0; }
.check-row { border-top: 1px solid var(--line); padding: 8px 0; display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 8px; font-size: 12px; }
.state { color: var(--muted); text-align: right; font-size: 11px; }
.state.ready { color: var(--text); font-weight: 600; }
.state.missing, .state.failed { color: var(--live); }
.detail { grid-column: 1 / -1; font-size: 11px; color: var(--muted); min-width: 0; overflow-wrap: anywhere; white-space: pre-wrap; }
.gpu { font-size: 11px; overflow-wrap: anywhere; }
progress { width: 100%; accent-color: var(--accent); }
pre { max-height: 240px; overflow: auto; font-size: 11px; white-space: pre-wrap; overflow-wrap: anywhere; }
.install-log { margin-top: 2px; }
.install-log p { margin: 0 0 9px; font-size: 12px; }
.model-link { display: inline-flex; align-items: center; gap: 6px; color: var(--accent); font-size: 12px; }
@media (max-width: 1050px) { .environment-layout { grid-template-columns: 1fr; gap: 0; } }
@media (max-width: 700px) {
  .panel { padding-inline: 10px; }
  .heading { flex-wrap: wrap; }
}
</style>
