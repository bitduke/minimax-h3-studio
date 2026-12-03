import { computed, inject, onDeactivated, onUnmounted, reactive, watch } from 'vue'
import { api } from '../api'

export const voiceInputContext = Symbol('voiceInputContext')

const MAX_RECORDING_SECONDS = 120
const MIME_CANDIDATES = [
  { mime: 'audio/webm;codecs=opus', ext: '.webm' },
  { mime: 'audio/webm', ext: '.webm' },
  { mime: 'audio/mp4', ext: '.m4a' },
  { mime: 'audio/ogg;codecs=opus', ext: '.ogg' },
]

// Shared across all prompt fields so only one microphone capture or ASR call runs at a time.
const shared = reactive({
  owner: null,
  phase: 'idle', // 'idle' | 'checking' | 'recording' | 'transcribing'
  elapsed: 0,
  error: '',
  errorOwner: null,
})

let mediaStream = null
let recorder = null
let chunks = []
let startedAt = 0
let ticker = 0
let limitTimer = 0
let stoppedAt = 0
let activeCallback = null
let activeLanguage = 'auto'
let activeRefresh = null

function pickMime() {
  if (typeof MediaRecorder === 'undefined') return null
  if (typeof MediaRecorder.isTypeSupported !== 'function') return { mime: '', ext: '.webm' }
  return MIME_CANDIDATES.find((c) => MediaRecorder.isTypeSupported(c.mime)) || { mime: '', ext: '.webm' }
}

function extensionFor(mime, fallback) {
  const lower = (mime || '').toLowerCase()
  if (lower.includes('mp4') || lower.includes('aac') || lower.includes('m4a')) return '.m4a'
  if (lower.includes('ogg') || lower.includes('opus')) return lower.includes('webm') ? '.webm' : '.ogg'
  if (lower.includes('wav')) return '.wav'
  if (lower.includes('webm')) return '.webm'
  return fallback || '.webm'
}

function stopTracks() {
  clearInterval(ticker)
  clearTimeout(limitTimer)
  ticker = 0
  limitTimer = 0
  if (mediaStream) {
    for (const track of mediaStream.getTracks()) track.stop()
    mediaStream = null
  }
}

function resetState() {
  stopTracks()
  recorder = null
  chunks = []
  activeCallback = null
  shared.owner = null
  shared.phase = 'idle'
  shared.elapsed = 0
}

function setError(owner, message) {
  shared.errorOwner = owner
  shared.error = message
}

function clearError(owner) {
  if (!owner || shared.errorOwner === owner) {
    shared.error = ''
    shared.errorOwner = null
  }
}

function formatMicError(err, httpsAvailable) {
  const name = err?.name || ''
  if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
    return 'Microphone permission was denied.'
  }
  if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
    return 'No microphone was found on this device.'
  }
  if (name === 'NotReadableError' || name === 'TrackStartError') {
    return 'Microphone is currently in use by another app.'
  }
  if (typeof window !== 'undefined' && !window.isSecureContext) {
    return httpsAvailable
      ? 'Voice input requires HTTPS. Switch to HTTPS in the top bar.'
      : 'Voice input requires HTTPS or localhost.'
  }
  return err?.message || 'Could not start microphone recording.'
}

export const voiceInputActive = computed(() => shared.phase !== 'idle')

export function useVoiceInput(ownerId, {
  onResult, onRecording, language, minSeconds = .25, maxSeconds = MAX_RECORDING_SECONDS,
} = {}) {
  const ctx = inject(voiceInputContext, null)
  const localRecording = Boolean(onRecording)
  let pendingPermission = null

  const queueBusy = computed(() => {
    if (!ctx) return false
    return !!ctx.queueBusy.value
  })
  const remoteDictating = computed(() => !!ctx?.health?.value?.dictating)
  const serverUnavailable = computed(() => {
    if (!ctx) return false
    return !!ctx.offline.value || !ctx.ready.value
  })
  const isOwner = computed(() => shared.owner === ownerId)
  const phase = computed(() => (isOwner.value ? shared.phase : 'idle'))
  const anotherActive = computed(() => shared.phase !== 'idle' && !isOwner.value)
  const elapsed = computed(() => (isOwner.value ? shared.elapsed : 0))
  const error = computed(() => (shared.errorOwner === ownerId ? shared.error : ''))

  const disabled = computed(() => {
    if (isOwner.value) return false
    if (localRecording) return anotherActive.value
    return serverUnavailable.value || queueBusy.value || remoteDictating.value || anotherActive.value
  })

  const unavailableReason = computed(() => {
    if (ctx?.offline?.value) return 'Server is unreachable'
    if (ctx && !ctx.ready.value) {
      const state = ctx.health?.value?.state
      return state === 'error' ? 'Server models failed to load' : 'Server is loading models'
    }
    if (queueBusy.value) return 'Voice input is unavailable while the queue is busy'
    if (remoteDictating.value || anotherActive.value) return 'Voice input is already in progress'
    return ''
  })

  // If a job enters the queue while recording, abort immediately to respect the idle-only rule.
  watch(queueBusy, (busy) => {
    if (!localRecording && busy && isOwner.value && (shared.phase === 'recording' || shared.phase === 'checking')) {
      cancel('Queue became busy — voice input stopped.')
    }
  })

  async function start() {
    if (disabled.value || shared.phase !== 'idle') return
    clearError()
    const httpsAvailable = !!ctx?.health?.value?.transport?.https_port

    if (typeof window !== 'undefined' && !window.isSecureContext) {
      setError(
        ownerId,
        httpsAvailable
          ? 'Voice input requires HTTPS. Switch to HTTPS in the top bar.'
          : 'Voice input requires HTTPS or localhost.',
      )
      return
    }
    if (
      typeof navigator === 'undefined' ||
      !navigator.mediaDevices?.getUserMedia ||
      typeof MediaRecorder === 'undefined'
    ) {
      setError(ownerId, 'Microphone recording is not supported in this browser.')
      return
    }

    shared.owner = ownerId
    shared.phase = 'checking'
    shared.elapsed = 0
    activeCallback = onResult
    activeLanguage = typeof language === 'function' ? language() : language || 'auto'
    activeRefresh = ctx?.refresh || null
    const permission = Symbol()
    pendingPermission = permission

    // Fresh server check before opening the mic, since background polling pauses up to 8 s when idle.
    if (!localRecording) {
      try {
        const latest = await api.health()
        if (pendingPermission !== permission) return
        if (latest.state !== 'ready') {
          resetState()
          setError(ownerId, `Server is ${latest.state}; voice input is unavailable.`)
          activeRefresh?.()
          return
        }
        if (latest.running || latest.queued > 0 || latest.dictating) {
          resetState()
          setError(
            ownerId,
            latest.dictating
              ? 'Voice input is already in progress.'
              : 'Voice input is unavailable while jobs are running or queued.',
          )
          activeRefresh?.()
          return
        }
        if (latest.model_downloads) {
          const model = await api.model('qwen3_asr')
          if (pendingPermission !== permission) return
          if (model.status !== 'ready') {
            resetState()
            setError(ownerId, model.message || 'Download Qwen3-ASR in Models, then try voice input again.')
            return
          }
        }
      } catch (err) {
        if (pendingPermission !== permission) return
        resetState()
        setError(ownerId, err?.message || 'Server is unreachable.')
        return
      }
    }

    let stream
    try {
      const audio = localRecording
        ? { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false }
        : true
      stream = await navigator.mediaDevices.getUserMedia({ audio })
    } catch (err) {
      if (pendingPermission !== permission) return
      pendingPermission = null
      resetState()
      setError(ownerId, formatMicError(err, httpsAvailable))
      return
    }

    if (pendingPermission !== permission) {
      for (const track of stream.getTracks()) track.stop()
      return
    }
    pendingPermission = null
    if (shared.owner !== ownerId || shared.phase !== 'checking' || (!localRecording && queueBusy.value)) {
      for (const track of stream.getTracks()) track.stop()
      if (shared.owner === ownerId) resetState()
      return
    }

    const picked = pickMime()
    try {
      mediaStream = stream
      chunks = []
      recorder = picked?.mime
        ? new MediaRecorder(stream, { mimeType: picked.mime })
        : new MediaRecorder(stream)
    } catch (err) {
      for (const track of stream.getTracks()) track.stop()
      resetState()
      setError(ownerId, formatMicError(err, httpsAvailable))
      return
    }

    const capture = recorder
    capture.ondataavailable = (event) => {
      if (recorder !== capture) return
      if (event.data && event.data.size > 0) chunks.push(event.data)
    }

    capture.onerror = () => {
      if (recorder !== capture) return
      const owner = shared.owner
      resetState()
      setError(owner, 'Recording failed unexpectedly.')
    }

    capture.onstop = async () => {
      if (recorder !== capture) return
      const cb = activeCallback
      const lang = activeLanguage
      const refresh = activeRefresh
      const durationMs = (stoppedAt || performance.now()) - startedAt
      const recordedChunks = chunks.slice()
      const mimeType = capture.mimeType || picked?.mime || 'audio/webm'

      stopTracks()
      recorder = null
      chunks = []

      const blob = new Blob(recordedChunks, { type: mimeType })
      if (durationMs < minSeconds * 1000 || blob.size === 0) {
        resetState()
        setError(ownerId, localRecording
          ? `Record at least ${minSeconds} seconds for the target voice.`
          : 'Recording was too short. Please speak a little longer.')
        return
      }

      if (localRecording) {
        resetState()
        onRecording(new File([blob], `target-voice${extensionFor(blob.type, picked?.ext)}`, { type: blob.type }))
        return
      }

      shared.phase = 'transcribing'
      try {
        const filename = `dictation${extensionFor(blob.type, picked?.ext)}`
        const result = await api.dictate(blob, filename, lang)
        const text = (result?.text || '').trim()
        resetState()
        if (!text) {
          setError(ownerId, 'No speech was detected.')
        } else {
          cb?.(text)
        }
      } catch (err) {
        resetState()
        setError(ownerId, err?.message || 'Speech recognition failed.')
      } finally {
        refresh?.()
      }
    }

    try {
      capture.start(250)
    } catch (err) {
      resetState()
      setError(ownerId, formatMicError(err, httpsAvailable))
      return
    }
    startedAt = performance.now()
    stoppedAt = 0
    shared.phase = 'recording'
    ticker = setInterval(() => {
      shared.elapsed = Math.floor((performance.now() - startedAt) / 1000)
    }, 250)
    const limit = typeof maxSeconds === 'function' ? maxSeconds() : maxSeconds
    // Leave room for the encoder's last packet at the upload duration limit.
    limitTimer = setTimeout(stop, limit * 1000 - (localRecording ? 250 : 0))
  }

  function stop() {
    if (!isOwner.value || shared.phase !== 'recording') return
    if (recorder && recorder.state !== 'inactive') {
      stoppedAt = performance.now()
      recorder.stop()
    }
  }

  function cancel(reason = '') {
    if (!isOwner.value) return
    pendingPermission = null
    if (recorder && recorder.state !== 'inactive') {
      recorder.stop()
    }
    resetState()
    if (reason) setError(ownerId, reason)
  }

  function stopIfLive() {
    if (isOwner.value && (shared.phase === 'recording' || shared.phase === 'checking')) {
      cancel()
    }
  }
  if (ctx?.workspaceHidden) watch(ctx.workspaceHidden, (visible) => { if (visible) stopIfLive() })
  onDeactivated(stopIfLive)
  onUnmounted(stopIfLive)

  return {
    phase,
    elapsed,
    error,
    disabled,
    queueBusy,
    unavailableReason,
    start,
    stop,
    cancel,
    clearError: () => clearError(ownerId),
  }
}
