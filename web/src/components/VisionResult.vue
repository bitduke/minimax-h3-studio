<script setup>
import { computed, ref } from 'vue'
import { PhCube, PhDownloadSimple, PhUserFocus } from '@phosphor-icons/vue'

const props = defineProps({ job: { type: Object, required: true } })
const emit = defineEmits(['use-3d', 'use-ref'])
const preview = ref('overlay')
const selected = ref(0)
const objects = computed(() => props.job.vision.objects)
const current = computed(() => objects.value.find((object) => object.id === selected.value))
const picture = computed(() => current.value ? current.value.picture_url : props.job.picture_url)
const mask = computed(() => current.value ? current.value.mask_url : props.job.vision.mask_url)
const mode = computed(() => preview.value === 'cutout' && !picture.value ? 'overlay' : preview.value)
const tabs = computed(() => [
  ['original', 'Original'], ['overlay', 'Overlay'], ...(picture.value ? [['cutout', 'Transparent']] : []),
])

function boxStyle(object) {
  const { width, height } = props.job
  return {
    left: `${100 * object.x / width}%`, top: `${100 * object.y / height}%`,
    width: `${100 * object.width / width}%`, height: `${100 * object.height / height}%`,
  }
}

function sendCutout(action) {
  emit(action, { ...props.job, picture_url: picture.value, picture: `cutout-${selected.value || 'all'}.png` })
}
</script>

<template>
  <section class="vision-result" aria-label="Object results">
    <div v-if="objects.length" class="vision-toolbar">
      <div class="pills" role="group" aria-label="Preview">
        <button v-for="[key, label] in tabs" :key="key" type="button" class="btn small"
          :class="{ selected: mode === key }" :aria-pressed="mode === key" @click="preview = key">{{ label }}</button>
      </div>
      <span class="mono">{{ objects.length }} {{ objects.length === 1 ? 'match' : 'matches' }}</span>
    </div>
    <div class="vision-stage">
      <div class="vision-canvas" :class="{ checkerboard: mode === 'cutout' }"
        :style="{ aspectRatio: `${job.width} / ${job.height}`, maxWidth: `${500 * job.width / job.height}px` }">
        <img :src="mode === 'cutout' ? picture : job.image_url" :alt="mode === 'cutout' ? 'Transparent cutout' : 'Source image'" loading="lazy" />
        <template v-if="mode === 'overlay'">
          <div v-if="picture" class="mask-tint" :style="{ maskImage: `url(${picture})` }" aria-hidden="true" />
          <button v-for="object in objects" :key="object.id" type="button" class="object-box"
            :class="{ focused: selected === object.id, dimmed: selected && selected !== object.id }"
            :style="boxStyle(object)" :aria-pressed="selected === object.id"
            :aria-label="`Select object ${object.id}: ${object.label}`" @click="selected = object.id">
            <span>{{ object.id }}</span>
          </button>
        </template>
      </div>
    </div>
    <div class="vision-details">
      <p v-if="!objects.length" class="empty-result" role="status">No matching objects found.</p>
      <div v-else-if="objects.length > 1" class="pills matches" role="group" aria-label="Matching objects">
        <button type="button" class="btn small" :class="{ selected: !selected }" :aria-pressed="!selected" @click="selected = 0">All matches</button>
        <button v-for="object in objects" :key="object.id" type="button" class="btn small"
          :class="{ selected: selected === object.id }" :aria-pressed="selected === object.id" @click="selected = object.id">{{ object.id }} · {{ object.label }}</button>
      </div>
      <div class="pills" aria-label="Export or reuse result">
        <a v-if="picture" :href="picture" :download="`cutout_${job.id}_${selected || 'all'}.png`" class="btn small"><PhDownloadSimple :size="14" /> PNG</a>
        <a v-if="mask" :href="mask" :download="`mask_${job.id}_${selected || 'all'}.png`" class="btn small">Mask PNG</a>
        <a :href="job.vision.json_url" :download="`objects_${job.id}.json`" class="btn small">Objects JSON</a>
        <button v-if="picture" type="button" class="btn small" @click="sendCutout('use-3d')"><PhCube :size="14" /> Use in 3D</button>
        <button v-if="picture" type="button" class="btn small" @click="sendCutout('use-ref')"><PhUserFocus :size="14" /> Use as reference</button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.vision-result { background: var(--surface); }
.vision-toolbar, .vision-details { padding: 12px 16px; }
.vision-toolbar { display: flex; gap: 8px 16px; align-items: center; justify-content: space-between; flex-wrap: wrap; }
.vision-toolbar > span { color: var(--muted); font-size: 11px; }
.vision-stage { background: var(--screen); display: flex; justify-content: center; }
.vision-canvas { position: relative; width: 100%; isolation: isolate; }
.vision-canvas img { display: block; width: 100%; height: 100%; object-fit: fill; }
.checkerboard { background: repeating-conic-gradient(#d2d4d7 0% 25%, #f5f6f7 0% 50%) 0 0 / 20px 20px; }
.mask-tint { position: absolute; inset: 0; background: #2de2bb66; mask-size: 100% 100%; pointer-events: none; }
.object-box { position: absolute; background: transparent; cursor: pointer; padding: 0; border: 1.5px solid #49f3cd; box-shadow: 0 0 0 1px #072b25a6; }
.object-box span { position: absolute; left: 0; top: 0; background: #49f3cd; color: #082820; font: 600 11px var(--font-mono); padding: 1px 4px; }
.object-box.focused { border-width: 2.5px; z-index: 1; }
.object-box.dimmed { opacity: .45; }
.vision-details { display: grid; gap: 10px; }
.matches { max-height: 116px; overflow: auto; padding: 2px; }
.empty-result { margin: 0; color: var(--muted); font-size: 13px; }
</style>
