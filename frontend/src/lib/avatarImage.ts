// Profile picture on the client (P4-T07: FR-014, BR-010). The server is the
// authority and checks everything again (P4-T04); these checks only give
// an early, clear message before the crop dialog opens.
import { apiRequest } from './api'
import type { Profile } from './profile'

export const AVATAR_MAX_BYTES = 5 * 1024 * 1024
export type AvatarType = 'image/jpeg' | 'image/png'
/** Longest side the client sends; the server shrinks to 512 anyway. */
export const UPLOAD_SIDE = 1024

/**
 * The picture's real type from its first bytes (the server does the same,
 * design document 4.10), or an error code for errors.fa.ts.
 */
export async function checkAvatarFile(file: File): Promise<{ ok: true; type: AvatarType } | { ok: false; code: string }> {
  if (file.size === 0) return { ok: false, code: 'INVALID_IMAGE' }
  if (file.size > AVATAR_MAX_BYTES) return { ok: false, code: 'FILE_TOO_LARGE' }
  const head = new Uint8Array(await file.slice(0, 8).arrayBuffer())
  if (head[0] === 0xff && head[1] === 0xd8 && head[2] === 0xff) return { ok: true, type: 'image/jpeg' }
  const png = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]
  if (png.every((byte, i) => head[i] === byte)) return { ok: true, type: 'image/png' }
  return { ok: false, code: 'UNSUPPORTED_IMAGE_TYPE' }
}

/**
 * The cropped area as an exactly square picture of at most UPLOAD_SIDE
 * pixels, in the input's format. The crop is square already, but its size
 * can be off by a pixel after rounding; the server refuses anything that
 * is not exactly square (IMAGE_NOT_SQUARE).
 */
export function squareBlob(source: HTMLCanvasElement, type: AvatarType): Promise<Blob> {
  const side = Math.max(1, Math.min(UPLOAD_SIDE, Math.round(Math.max(source.width, source.height))))
  const canvas = document.createElement('canvas')
  canvas.width = side
  canvas.height = side
  const context = canvas.getContext('2d')
  if (!context) return Promise.reject(new Error('no canvas'))
  if (type === 'image/jpeg') {
    // JPEG has no transparency: fill white rather than black.
    context.fillStyle = '#ffffff'
    context.fillRect(0, 0, side, side)
  }
  context.imageSmoothingQuality = 'high'
  context.drawImage(source, 0, 0, side, side)
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('no blob'))), type, 0.92)
  })
}

export function uploadAvatar(blob: Blob, type: AvatarType): Promise<Profile> {
  const form = new FormData()
  form.append('file', blob, type === 'image/png' ? 'avatar.png' : 'avatar.jpg')
  return apiRequest<Profile>('/profile/avatar', { form })
}

export const deleteAvatar = (): Promise<null> => apiRequest<null>('/profile/avatar', { method: 'DELETE' })
