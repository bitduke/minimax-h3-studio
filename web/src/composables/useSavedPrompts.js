import { computed, ref } from 'vue'

const STORAGE_KEY = 'h3.savedPrompts.v1'

export const CATEGORY_LABELS = {
  video: 'Video',
  picture: 'Picture',
  music: 'Music',
  speech: 'Speech',
}

export function promptCategoryForMode(mode) {
  if (['t2v', 'i2v', 'fl2v', 'r2v', 'upscale'].includes(mode)) return 'video'
  if (['t2i', 'i2i'].includes(mode)) return 'picture'
  if (mode === 't2m') return 'music'
  if (mode === 'tts') return 'speech'
  return null
}

export function suggestPromptName(prompt) {
  const text = (prompt || '').trim()
  const scene = text.match(/(?:integrated_multimodal_description|detailed_description):\s*([\s\S]*?)(\n\s*\n|$)/)
  const clean = (scene ? scene[1] : text)
    .replace(/^\s*\[Shot \d+\]\s*/, '')
    .replace(/\s+/g, ' ')
    .trim()
  return clean.length > 24 ? `${clean.slice(0, 24).trimEnd()}…` : clean
}

function readStore() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function writeStore(list) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list))
  } catch {
    /* ignore storage quota errors */
  }
}

// Shared reactive store across all forms and job cards.
const savedPrompts = ref(readStore())

export function useSavedPrompts() {
  function listFor(category) {
    return computed(() => savedPrompts.value.filter((item) => item.category === category))
  }

  function savePrompt({ category, name, prompt, lyrics = '' }) {
    const cleanName = name.trim()
    const cleanPrompt = prompt.trim()
    if (!category || !cleanName || !cleanPrompt) return null
    const entry = {
      id: `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`,
      category,
      name: cleanName,
      prompt: cleanPrompt,
      lyrics: lyrics ? lyrics.trim() : '',
      createdAt: Date.now(),
    }
    savedPrompts.value = [entry, ...savedPrompts.value]
    writeStore(savedPrompts.value)
    return entry
  }

  function removePrompt(id) {
    savedPrompts.value = savedPrompts.value.filter((item) => item.id !== id)
    writeStore(savedPrompts.value)
  }

  return { savedPrompts, listFor, savePrompt, removePrompt }
}
