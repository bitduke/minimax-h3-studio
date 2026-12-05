<script setup>
import { computed, ref } from 'vue'
import { fileFrom, useDraft, useJobSubmission } from '../../composables/useGeneration'
import FormFooter from './FormFooter.vue'
import ImageDrop from '../ImageDrop.vue'

const props = defineProps({ config: Object, ready: Boolean })
const emit = defineEmits(['created'])
const source = ref(null)
const draft = useDraft('vision', { task: '', model: '', query: '' })
const { submitting, error, send } = useJobSubmission(emit)
const task = computed(() => props.config?.tasks.find(({ id }) => id === draft.task)?.id || props.config?.default_task)
const model = computed(() => props.config?.models.find(({ id }) => id === draft.model)?.id || props.config?.default_model)
const canSubmit = computed(() => props.ready && !submitting.value && !!source.value && !!model.value && !!draft.query.trim())

function submit() {
  if (canSubmit.value) return send({
    kind: 'vision', image: source.value, vision_task: task.value, vision_model: model.value, prompt: draft.query,
  })
}

async function openSource(url, file) {
  error.value = ''
  try { source.value = await fileFrom(url, file) }
  catch (e) { error.value = e.message }
}

function reuse(job) {
  draft.task = job.preset
  draft.model = job.image_model
  draft.query = job.prompt
  return openSource(job.image_url, job.image)
}

defineExpose({ reuse, useAsVision: (job) => openSource(job.picture_url, job.picture) })
</script>

<template>
  <form class="generation-form" @submit.prevent="submit">
    <div class="field composer-attachment">
      <span class="field-label">Source image</span>
      <ImageDrop v-model="source" label="Image to analyze" placeholder="Drop an image or click to choose" />
    </div>
    <div v-if="config" class="field">
      <div class="pills" role="group" aria-label="Vision task">
        <button v-for="choice in config.tasks" :key="choice.id" type="button" class="btn"
          :class="{ selected: task === choice.id }" :aria-pressed="task === choice.id" @click="draft.task = choice.id">{{ choice.label }}</button>
      </div>
    </div>
    <div class="field composer-primary">
      <label for="vision-query" class="field-label">{{ task === 'detection' ? 'Objects to find' : 'Object to keep' }}</label>
      <textarea id="vision-query" v-model="draft.query" rows="2" maxlength="20000" class="input"
        :data-composer-prompt="task === 'detection' ? null : ''"
        :placeholder="task === 'detection' ? 'Mug\nBowl' : 'The person wearing red on the left…'" />
      <p v-if="task === 'detection'" class="help">Use one object label per line.</p>
    </div>
    <div v-if="config" class="field">
      <label for="vision-model" class="field-label">Model</label>
      <select id="vision-model" class="input" :value="model" @change="draft.model = $event.target.value">
        <option v-for="choice in config.models" :key="choice.id" :value="choice.id">{{ choice.label }}</option>
      </select>
    </div>
    <FormFooter :ready="ready" :submitting="submitting" :can-submit="canSubmit"
      :seed-visible="false" :error="error" :label="task === 'detection' ? 'Find objects' : 'Cut out object'">
      <span class="mono">{{ task === 'detection' ? 'Bounding boxes' : 'Transparent PNG' }}</span>
    </FormFooter>
  </form>
</template>
