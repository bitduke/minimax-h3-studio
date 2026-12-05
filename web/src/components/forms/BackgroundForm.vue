<script setup>
import { computed, ref } from 'vue'
import { fileFrom, useDraft, useJobSubmission } from '../../composables/useGeneration'
import FormFooter from './FormFooter.vue'
import ImageDrop from '../ImageDrop.vue'

const props = defineProps({ config: Object, ready: Boolean })
const emit = defineEmits(['created'])
const source = ref(null)
const draft = useDraft('background', { model: '' })
const { submitting, error, send } = useJobSubmission(emit)
const selected = computed(() => props.config?.choices.find(({ id }) => id === draft.model)
  ?? props.config?.choices.find(({ id }) => id === props.config.default_model))
const canSubmit = computed(() => props.ready && !submitting.value && !!source.value && !!selected.value)

function submit() {
  if (canSubmit.value) return send({ kind: 'remove_background', image: source.value, image_model: selected.value.id })
}

async function loadSource(url, filename) {
  error.value = ''
  try { source.value = await fileFrom(url, filename) }
  catch (e) { error.value = e.message }
}

function reuse(job) {
  draft.model = job.image_model
  return loadSource(job.image_url, job.image)
}

defineExpose({ reuse, useAsCutout: (job) => loadSource(job.picture_url, job.picture) })
</script>

<template>
  <form class="generation-form" @submit.prevent="submit">
    <div class="field composer-attachment">
      <span class="field-label">Source image</span>
      <ImageDrop v-model="source" label="Source image" placeholder="Drop an image or click to choose" />
    </div>
    <div v-if="config" class="field">
      <label for="background-model" class="field-label">Model variant</label>
      <select id="background-model" class="input" :value="selected?.id" aria-describedby="background-description" @change="draft.model = $event.target.value">
        <option v-for="choice in config.choices" :key="choice.id" :value="choice.id">{{ choice.label }}</option>
      </select>
      <p id="background-description" class="help">{{ selected?.description }}</p>
    </div>
    <FormFooter :ready="ready" :submitting="submitting" :can-submit="canSubmit" :error="error" :seed-visible="false" label="Remove background">
      <span class="mono">Transparent PNG</span>
    </FormFooter>
  </form>
</template>
