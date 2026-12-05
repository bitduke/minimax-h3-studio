const categories = ['Video', 'Upscaling', 'Image', 'Music and audio editing', 'Speech', 'Transcription', '3D']

// These bundles have different weights and share a name in Create.
const variants = {
  'video-fasth3-v2': ['fasth3', 'FastH3', 'V2 (8-step)'],
  'video-fasth3-omniref': ['fasth3', 'FastH3', 'OmniRef (8-step)'],
  'video-pika-flex-fl2va': ['pika-h3-flex', 'Pika H3 Flex', 'Text and frames'],
  'video-pika-flex-ref2va': ['pika-h3-flex', 'Pika H3 Flex', 'Reference'],
  'birefnet-v2-dis5k': ['birefnet-v2', 'BiRefNet v2', 'DIS5K'],
  'birefnet-v2-lite': ['birefnet-v2', 'BiRefNet v2', 'DIS5K Lite'],
  'birefnet-v2-cod': ['birefnet-v2', 'BiRefNet v2', 'COD'],
  'birefnet-v2-hrsod': ['birefnet-v2', 'BiRefNet v2', 'HRSOD'],
  'trellis2-int8': ['trellis2', 'TRELLIS.2', 'INT8'],
  'trellis2-bf16': ['trellis2', 'TRELLIS.2', 'BF16'],
  'wevisone-vl-2b': ['wevisone-vl', 'WeVisOne-VL', '2B INT8'],
  'wevisone-vl-4b': ['wevisone-vl', 'WeVisOne-VL', '4B INT8'],
  qwen3_tts_generate: ['qwen3-tts', 'Qwen3-TTS 1.7B', 'Generate'],
  qwen3_tts_clone: ['qwen3-tts', 'Qwen3-TTS 1.7B', 'Clone'],
  qwen3_tts_design: ['qwen3-tts', 'Qwen3-TTS 1.7B', 'Design'],
}

export const fileKey = (file) => file.location || file.download_url || file.name

function categoryFor(model) {
  if (model.id.startsWith('relayvsr-')) return 'Upscaling'
  if (model.category === 'Audio') return 'Music and audio editing'
  if (model.category === 'Speech and transcription') return model.id === 'qwen3_asr' ? 'Transcription' : 'Speech'
  return model.category
}

export function organizeModels(models) {
  const components = new Map()
  const runtimes = new Map()
  for (const model of models) {
    for (const file of model.files) {
      const key = fileKey(file)
      if (!components.has(key)) components.set(key, { file, models: new Set() })
      const entry = components.get(key)
      entry.models.add(model.id)
      // A file can finish between two bundles' inventory reads.
      if (file.ready || file.downloaded > entry.file.downloaded) entry.file = file
    }
    if (model.runtime) runtimes.set(model.runtime, (runtimes.get(model.runtime) ?? 0) + 1)
  }

  const shared = new Map([...components].filter(([, entry]) => entry.models.size > 1))
  const sharedRuntimes = [...runtimes].filter(([, uses]) => uses > 1).map(([path]) => path)

  const byId = new Map()
  const familyByVariant = new Map()
  for (const model of models) {
    const [id, title, label] = variants[model.id] ?? [model.id, model.label, model.label]
    if (!byId.has(id)) byId.set(id, { id, title, category: categoryFor(model), variants: [] })
    const ownFiles = model.files.filter((file) => !shared.has(fileKey(file)))
    byId.get(id).variants.push({
      ...model, label, ownFiles,
      sharedCount: model.files.length - ownFiles.length,
      ownRuntime: sharedRuntimes.includes(model.runtime) ? null : model.runtime,
    })
    familyByVariant.set(model.id, id)
  }

  const sections = new Map()
  for (const family of byId.values()) {
    if (!sections.has(family.category)) sections.set(family.category, [])
    sections.get(family.category).push(family)
  }

  return {
    categories: [...new Set([...categories, ...sections.keys()])]
      .filter((category) => sections.has(category)).map((category) => [category, sections.get(category)]),
    families: [...byId.values()],
    familyByVariant,
    sharedFiles: [...shared.values()].map(({ file }) => file),
    sharedRuntimes,
  }
}

export function bytes(value) {
  if (value == null) return '—'
  const scales = ['B', 'KiB', 'MiB', 'GiB', 'TiB']
  let unit = 0
  while (value >= 1024 && unit < scales.length - 1) {
    value /= 1024
    unit++
  }
  return `${value.toFixed(unit ? 1 : 0)} ${scales[unit]}`
}

export function progress(files) {
  return {
    ready: files.filter((file) => file.ready).length,
    done: files.reduce((total, file) => total + file.downloaded, 0),
    total: files.every((file) => file.size != null) ? files.reduce((total, file) => total + file.size, 0) : null,
  }
}
