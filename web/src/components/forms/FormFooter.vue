<script setup>
import { inject } from 'vue'
import { modelRequirement, navigateToModels } from '../../api'
import { PhArrowUp, PhShuffle } from '@phosphor-icons/vue'
import { voiceInputActive } from '../../composables/useVoiceInput'
const openModels = inject(navigateToModels)
const seed = defineModel('seed', { default: '' })
defineProps({ ready: Boolean, submitting: Boolean, canSubmit: Boolean, error: String, label: String, seedVisible: { type: Boolean, default: true } })
</script>
<template>
  <div v-if="seedVisible" class="field">
    <label for="seed" class="field-label">Seed<span class="aside">Empty for random</span></label>
    <div class="seed">
      <input id="seed" v-model="seed" class="input mono" type="text" inputmode="numeric" placeholder="Random" />
      <button type="button" class="btn icon" aria-label="Pick a random seed" @click="seed = String(Math.floor(Math.random() * 2 ** 40))"><PhShuffle :size="16" /></button>
    </div>
  </div>
  <div class="submit">
    <span class="estimate"><slot /></span>
    <button type="submit" class="btn primary go" :disabled="!canSubmit || voiceInputActive" :aria-label="submitting ? 'Submitting' : label">
      <span>{{ submitting ? 'Submitting' : label }}</span>
      <PhArrowUp class="send-icon" :size="18" weight="bold" />
    </button>
  </div>
  <p v-if="!ready" class="help">The server is still loading models; you can submit once it is ready.</p>
  <p v-if="error" class="error" role="alert">
    {{ error }}
    <a v-if="error === modelRequirement?.message" :href="modelRequirement.url" @click="openModels">Open Models</a>
  </p>
</template>
