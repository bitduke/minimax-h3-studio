<script setup>
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { PhExport } from '@phosphor-icons/vue'
import { canShareFile, fetchMediaFile, shareMediaFile } from '../mediaSave'

const props = defineProps({
  url: { type: String, required: true },
  filename: { type: String, required: true },
  mime: { type: String, required: true },
  label: { type: String, default: 'Save' },
})

const supported = computed(() => canShareFile(props.mime, props.filename))
const busy = ref(false)
const needsTap = ref(false)
const error = ref('')
const cached = shallowRef(null)
let controller = null

function resetCache() {
  controller?.abort()
  controller = null
  cached.value = null
  needsTap.value = false
  error.value = ''
}

watch(() => props.url, resetCache)
onBeforeUnmount(resetCache)

async function share() {
  if (busy.value) return
  error.value = ''

  // Second tap after a slow download: invoke share synchronously inside the gesture.
  if (cached.value) {
    const file = cached.value
    try {
      const outcome = await shareMediaFile(file)
      if (outcome === 'shared') {
        cached.value = null
        needsTap.value = false
      } else if (outcome === 'canceled') {
        needsTap.value = false
      }
    } catch (err) {
      error.value = err?.message || 'Save failed'
    }
    return
  }

  const req = new AbortController()
  controller = req
  busy.value = true
  try {
    const file = await fetchMediaFile(props.url, props.filename, props.mime, req.signal)
    if (req.signal.aborted) return
    const outcome = await shareMediaFile(file)
    if (outcome === 'gesture-expired') {
      cached.value = file
      needsTap.value = true
    } else if (outcome === 'canceled') {
      cached.value = file
    }
  } catch (err) {
    if (!req.signal.aborted) error.value = err?.message || 'Save failed'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <button
    v-if="supported"
    type="button"
    class="btn small"
    :class="{ primary: needsTap }"
    :disabled="busy"
    :title="error || 'Open the device share sheet to save to Photos'"
    @click="share"
  >
    <PhExport :size="14" />
    <span>{{ busy ? 'Preparing…' : needsTap ? 'Tap to save' : label }}</span>
  </button>
</template>

<style scoped>
.small { padding: 4px 11px; font-size: 12px; }
</style>
