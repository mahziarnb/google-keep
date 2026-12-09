// Profile API (P4-T01 to P4-T03 on the backend; FR-009 to FR-013). Every
// call answers with the whole profile, so the page simply shows the answer.
import { apiRequest } from './api'
import type { ContactType } from './validation'

export interface PendingContact {
  value: string
  /** ISO time; a request lives 24 hours (BR-008). */
  expires_at: string
}

export interface Profile {
  name: string
  email: string | null
  phone: string | null
  /** Where to load the picture from, or null (P4-T04). */
  avatar_url: string | null
  pending_email: PendingContact | null
  pending_phone: PendingContact | null
}

/** The API path segment for a contact type. */
export function contactKind(type: ContactType): 'email' | 'phone' {
  return type === 'EMAIL' ? 'email' : 'phone'
}

export function currentContact(profile: Profile, type: ContactType): string | null {
  return type === 'EMAIL' ? profile.email : profile.phone
}

export function pendingContact(profile: Profile, type: ContactType): PendingContact | null {
  return type === 'EMAIL' ? profile.pending_email : profile.pending_phone
}

export const fetchProfile = (): Promise<Profile> => apiRequest<Profile>('/profile')

export const saveName = (name: string): Promise<Profile> =>
  apiRequest<Profile>('/profile', { method: 'PATCH', json: { name } })

/** FR-010, FR-011: starts a 24-hour request; the current contact stays until verified. */
export const requestContactChange = (
  type: ContactType,
  value: string,
  currentPassword: string,
): Promise<Profile> =>
  apiRequest<Profile>(`/profile/contacts/${contactKind(type)}`, {
    json: { value, current_password: currentPassword },
  })

export const verifyContactChange = (type: ContactType, code: string): Promise<Profile> =>
  apiRequest<Profile>(`/profile/contacts/${contactKind(type)}/verify`, { json: { code } })

/** FR-013 */
export const cancelContactChange = (type: ContactType): Promise<Profile> =>
  apiRequest<Profile>(`/profile/contacts/${contactKind(type)}/request`, { method: 'DELETE' })

/** FR-012, BR-009 */
export const removeContact = (type: ContactType, currentPassword: string): Promise<Profile> =>
  apiRequest<Profile>(`/profile/contacts/${contactKind(type)}/remove`, {
    json: { current_password: currentPassword },
  })

/**
 * "۲۳ ساعت" for the time a request has left, counted in whole hours
 * downwards like the mockup; under one hour it says so.
 */
export function hoursLeft(expiresAt: string, now: number = Date.now()): number {
  return Math.max(0, Math.floor((Date.parse(expiresAt) - now) / 3_600_000))
}

/** The field a 4xx error belongs to, from {"detail": {"field": ...}}. */
export function errorField(detail: unknown): string | null {
  if (detail && typeof detail === 'object' && 'field' in detail) {
    const field = (detail as { field: unknown }).field
    return typeof field === 'string' ? field : null
  }
  return null
}
