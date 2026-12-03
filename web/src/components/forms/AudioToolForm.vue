<script setup>
import { computed, ref } from 'vue'
import { PhMicrophoneStage, PhWaveform } from '@phosphor-icons/vue'
import { fileFrom, useDraft, useJobSubmission } from '../../composables/useGeneration'
import AudioUpload from '../AudioUpload.vue'
import TargetVoiceRecorder from '../TargetVoiceRecorder.vue'
import FormFooter from './FormFooter.vue'

const props = defineProps({ tool: String, config: Object, ready: Boolean })
const emit = defineEmits(['created'])
const isCover = computed(() => props.tool === 'cover')
const draft = useDraft(props.tool, { sourceType: 'mix', vocalGainDb: null, task: 'lyrics', original: '', replacement: '', instruction: '', timbre: '' })
const media = ref(null)
const reference = ref(null)
const { seed, submitting, error, send } = useJobSubmission(emit)
const tasks = computed(() => props.config?.tasks || {})
const task = computed(() => tasks.value[draft.task] || tasks.value.lyrics)
const instructionKey = computed(() => draft.task === 'timbre' ? 'timbre' : 'instruction')
const fieldsReady = computed(() => task.value?.fields.every((key) => (
  key === 'instruction' ? draft[instructionKey.value] : draft[key]
).trim()))
const canSubmit = computed(() => !!(props.ready && (props.config?.available || props.config?.on_demand) && !submitting.value && media.value
  && (isCover.value ? reference.value : fieldsReady.value)))
const limit = computed(() => props.config?.max_seconds || (isCover.value ? 300 : 15))
const refLimit = computed(() => props.config?.reference_max_seconds || 15)
const gainSettings = computed(() => props.config?.vocal_gain_db)
const vocalGainDb = computed({
  get: () => draft.vocalGainDb ?? gainSettings.value?.default,
  set: (value) => { draft.vocalGainDb = value },
})
const gainLabel = computed(() => `${vocalGainDb.value > 0 ? '+' : ''}${vocalGainDb.value} dB`)

function submit() {
  if (!canSubmit.value) return
  if (isCover.value) {
    const vocal_gain_db = draft.sourceType === 'mix' ? vocalGainDb.value : null
    return send({ kind: 'cover', media: media.value, voice_audio: reference.value, source_type: draft.sourceType, vocal_gain_db })
  }
  const fields = Object.fromEntries(task.value.fields.map((key) => [key, draft[key === 'instruction' ? instructionKey.value : key].trim()]))
  return send({ kind: 'audio_edit', media: media.value, edit_task: draft.task, ...fields })
}

async function reuse(job, { withSeed = true } = {}) {
  error.value = ''
  media.value = reference.value = null
  seed.value = withSeed ? String(job.seed) : ''
  const options = job.audio_options || {}
  if (isCover.value) {
    draft.sourceType = options.source_type || 'mix'
    draft.vocalGainDb = draft.sourceType === 'mix' ? (options.vocal_gain_db ?? 0) : null
  }
  else {
    draft.task = options.edit_task || 'lyrics'
    draft.original = options.original || ''
    draft.replacement = options.replacement || ''
    draft[instructionKey.value] = options.instruction || ''
  }
  try {
    const [source, voice] = await Promise.all([
      fileFrom(job.input_media_url, options.source_name || job.input_media),
      job.reference_audio_url ? fileFrom(job.reference_audio_url, options.reference_name || 'reference.wav') : null,
    ])
    media.value = source
    reference.value = voice
  } catch (e) { error.value = e.message }
}
defineExpose({ reuse })
</script>

<template>
  <form class="generation-form audio-tool" @submit.prevent="submit">
    <template v-if="isCover">
      <div class="cover-tracks composer-attachment">
        <div class="track-input">
          <span class="track-title"><PhWaveform :size="17" />Source song</span>
          <AudioUpload v-model="media" label="Source song" picker-text="Drop a song here" />
          <p class="help">Up to {{ limit / 60 }} minutes</p>
        </div>
        <div class="track-input">
          <span class="track-title"><PhMicrophoneStage :size="17" />Target voice</span>
          <AudioUpload v-model="reference" label="Target voice recording" picker-text="Drop a voice sample here" />
          <p class="help">2–{{ refLimit }} seconds of clean speech or solo singing</p>
          <TargetVoiceRecorder v-model="reference" :max-seconds="refLimit" />
        </div>
      </div>
      <div class="field audio-choice composer-attachment">
        <span class="field-label" id="cover-source-type">Source type</span>
        <div class="pills" role="group" aria-labelledby="cover-source-type">
          <button v-for="[id, label] in [['mix', 'Full song'], ['vocals', 'Isolated vocals']]" :key="id" type="button"
            class="btn small" :class="{ selected: draft.sourceType === id }" :aria-pressed="draft.sourceType === id"
            @click="draft.sourceType = id">{{ label }}</button>
        </div>
      </div>
      <div v-if="draft.sourceType === 'mix' && gainSettings" class="field composer-attachment">
        <label for="cover-vocal-gain" class="field-label">Vocal gain <span class="mono gain-value">{{ gainLabel }}</span></label>
        <input id="cover-vocal-gain" v-model.number="vocalGainDb" class="range" type="range"
          :min="gainSettings.min" :max="gainSettings.max" step="0.5" :aria-valuetext="gainLabel" />
      </div>
    </template>
    <template v-else>
      <div class="field audio-choice composer-attachment">
        <label class="field-label" for="auk-task">Edit</label>
        <select id="auk-task" v-model="draft.task" class="input">
          <option v-for="(item, id) in tasks" :key="id" :value="id">{{ item.label }}</option>
        </select>
      </div>
      <div class="field composer-attachment">
        <span class="track-title"><PhWaveform :size="17" />{{ task?.input || 'Source audio' }}</span>
        <AudioUpload v-model="media" label="AuK source audio" picker-text="Drop an audio clip here" />
        <p class="help">Up to {{ limit }} seconds. {{ draft.task === 'lyrics' ? 'Use solo singing with no backing track.' : 'Output follows the source length.' }}</p>
      </div>
      <div v-if="task?.fields.includes('original')" class="lyric-edit composer-attachment">
        <label class="field">Original lyrics<input v-model="draft.original" class="input" maxlength="1000" placeholder="Words to replace" /></label>
        <label class="field">New lyrics<input v-model="draft.replacement" class="input" maxlength="1000" placeholder="Replacement words" /></label>
      </div>
      <label v-else-if="task?.fields.includes('instruction')" class="field composer-attachment">
        {{ draft.task === 'timbre' ? 'Target timbre' : 'Instruction' }}
        <textarea v-model="draft[instructionKey]" rows="3" class="textarea" maxlength="1000"
          :placeholder="draft.task === 'timbre' ? 'A deep, calm voice' : 'Describe what to change in the clip'" />
      </label>
    </template>
    <FormFooter v-model:seed="seed" :seed-visible="false" :ready="ready" :submitting="submitting"
      :can-submit="canSubmit" :error="error" :label="isCover ? 'Create cover' : 'Apply edit'">
      <span v-if="isCover">{{ draft.sourceType === 'mix' ? 'Stereo mix' : 'Converted vocal' }} · WAV</span>
      <span v-else>Edited audio · WAV</span>
    </FormFooter>
    <p v-if="config && !config.available && !config.on_demand" class="help composer-attachment" role="status">This model still needs to be installed on the Studio server.</p>
  </form>
</template>

<style scoped>
.cover-tracks, .lyric-edit { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.track-input { min-width: 0; display: grid; align-content: start; gap: 8px; }
.track-title { display: inline-flex; align-items: center; gap: 7px; font-weight: 600; font-size: 13px; }
.track-title svg { color: var(--accent); flex-shrink: 0; }
.audio-choice { align-items: start; }
.audio-choice select { width: 100%; }
.gain-value { color: var(--accent); }
.cover-tracks .help { margin: 0; }
.lyric-edit > label { min-width: 0; font-size: 13px; }
@media (max-width: 400px) {
  .cover-tracks, .lyric-edit { grid-template-columns: minmax(0, 1fr); }
}
</style>
