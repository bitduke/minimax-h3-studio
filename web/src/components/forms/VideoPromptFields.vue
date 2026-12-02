<script setup>
import { PhTextAlignLeft, PhRows } from '@phosphor-icons/vue'
import SavedPromptBar from '../SavedPromptBar.vue'
import VoiceInputButton from '../VoiceInputButton.vue'
const rawMode = defineModel('rawMode')
const raw = defineModel('raw')
const sections = defineModel('sections')
defineProps({ mode: String })
const emit = defineEmits(['toggle-raw', 'pick-prompt'])
const SECTIONS = [
  { key: 'picture', tag: 'integrated_multimodal_description', label: 'Picture', rows: 6,
    help: 'Style, subject, action, camera and light. Put dialogue inline: <d>[English] Hello.</d>',
    refTag: 'detailed_description',
    refHelp: 'Refer to the reference subjects as <Subject 1>, <Subject 2>; describe action, camera and light. Put dialogue inline: <d>[English] Hello.</d>' },
  { key: 'sound', tag: 'overall_soundscape', label: 'Sound', rows: 2,
    help: 'Dialogue, ambience and sound effects.' },
  { key: 'score', tag: 'non_diegetic_music', label: 'Music', rows: 2,
    help: 'Background score. Leave empty for none.' },
]
const PICTURE_HINT = {
  t2v: 'Live-action, cinematic. A fisherman hauls a dripping net onto a wooden boat at sunrise...',
  i2v: 'Preserve the subject and scene from <Picture 1>, then describe the motion and camera...',
  r2v: 'Live-action, bright afternoon light. <Subject 1> rides <Subject 2> down a Paris street toward the camera...',
}
</script>
<template>
    <div class="field composer-primary">
      <div class="field-head" :class="{ 'composer-detail': !rawMode }">
        <span class="field-label composer-detail">Prompt</span>
        <button type="button" class="btn quiet small composer-detail" @click="emit('toggle-raw')">
          <component :is="rawMode ? PhRows : PhTextAlignLeft" :size="14" />
          {{ rawMode ? 'Sections' : 'Raw prompt' }}
        </button>
        <VoiceInputButton
          v-if="rawMode"
          id="video-raw"
          label="Raw prompt"
          @result="(t) => { raw = t }"
        />
      </div>
      <SavedPromptBar category="video" @pick="emit('pick-prompt', $event)" />

      <textarea
        v-if="rawMode"
        v-model="raw"
        class="textarea mono raw"
        rows="12"
        data-composer-prompt
        enterkeyhint="send"
        spellcheck="false"
        aria-label="Raw prompt"
        placeholder="integrated_multimodal_description: ..."
      />
      <div v-else class="sections">
        <div v-for="s in SECTIONS" :key="s.key" class="section" :class="{ 'composer-detail': s.key !== 'picture' }">
          <div class="section-head">
            <label :for="`sec-${s.key}`" class="section-label">
              {{ s.label }}<span class="mono tag">{{ mode === 'r2v' && s.refTag ? s.refTag : s.tag }}</span>
            </label>
            <VoiceInputButton
              :id="`video-${s.key}`"
              :label="s.label"
              :compact="s.key !== 'picture'"
              @result="(t) => { sections[s.key] = t }"
            />
          </div>
          <textarea
            :id="`sec-${s.key}`"
            v-model="sections[s.key]"
            class="textarea"
            :rows="s.rows"
            :data-composer-prompt="s.key === 'picture' ? '' : undefined"
            :enterkeyhint="s.key === 'picture' ? 'send' : undefined"
            spellcheck="false"
            :placeholder="s.key === 'picture' ? PICTURE_HINT[mode] : ''"
          />
          <p class="help">{{ mode === 'r2v' && s.refHelp ? s.refHelp : s.help }}</p>
        </div>
      </div>
      <p v-if="mode === 'i2v'" class="help">The first frame is &lt;Picture 1&gt; and the last frame &lt;Picture 2&gt;; the server adds these references if the prompt lacks them.</p>
      <p v-if="mode === 'r2v' && !rawMode" class="help">Subject definitions, summary and retention notes are generated from the images; open the raw prompt to see the full text.</p>
    </div>

</template>
