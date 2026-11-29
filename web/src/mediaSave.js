// Mobile Web Share helpers for saving images and videos directly to the device photo library.
// iOS Safari exposes navigator.share({ files }) only in secure contexts (HTTPS / localhost).

export function isTouchDevice() {
  if (typeof window === 'undefined') return false
  return window.matchMedia?.('(pointer: coarse)').matches || (navigator.maxTouchPoints || 0) > 0
}

export function canShareFile(mime, sampleName = 'media.bin') {
  if (!isTouchDevice()) return false
  if (typeof navigator === 'undefined' || typeof navigator.share !== 'function' || typeof navigator.canShare !== 'function') {
    return false
  }
  try {
    const sample = new File([new Uint8Array(1)], sampleName, { type: mime })
    return navigator.canShare({ files: [sample] })
  } catch {
    return false
  }
}

export async function fetchMediaFile(url, filename, mime, signal) {
  const res = await fetch(url, { signal })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  const blob = await res.blob()
  return new File([blob], filename, { type: mime || blob.type || 'application/octet-stream' })
}

export async function shareMediaFile(file) {
  try {
    await navigator.share({ files: [file] })
    return 'shared'
  } catch (err) {
    if (err?.name === 'AbortError') return 'canceled'
    if (err?.name === 'NotAllowedError') return 'gesture-expired'
    throw err
  }
}
