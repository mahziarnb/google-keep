import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { setFetch } from '../../lib/api'
import { memoryDraftStorage, setDraftStorage } from '../../lib/drafts'
import { useAuthStore } from '../auth'
import { useBoardStore } from '../board'
import { useLabelsStore } from '../labels'

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

const USER = { id: 'u1', name: 'سارا', email: 'sara@example.com', phone: null }

beforeEach(() => {
  setActivePinia(createPinia())
  localStorage.clear()
  sessionStorage.clear()
})

afterEach(() => {
  setFetch((...args) => fetch(...args))
})

describe('auth store', () => {
  it('test_fr004_asks the server once and keeps the signed-in user', async () => {
    const fetchMock = vi.fn(async () => json(200, { user: USER }))
    setFetch(fetchMock)
    const auth = useAuthStore()
    const [a, b] = await Promise.all([auth.ensureChecked(), auth.ensureChecked()])
    expect([a, b]).toEqual(['authenticated', 'authenticated'])
    expect(auth.user).toEqual(USER)
    await auth.ensureChecked()
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('test_fr004_treats a browser without a session as a guest', async () => {
    setFetch(async () => json(401, { code: 'UNAUTHORIZED', detail: null }))
    const auth = useAuthStore()
    expect(await auth.ensureChecked()).toBe('anonymous')
    expect(auth.user).toBeNull()
  })

  it('test_fr004_logs in with Persian digits converted and stores nothing in web storage', async () => {
    const fetchMock = vi.fn(async (_url: RequestInfo | URL, _init?: RequestInit) => json(200, { user: USER }))
    setFetch(fetchMock)
    const auth = useAuthStore()
    await auth.login(' ۰۹۱۲۳۴۵۶۷۸۹ ', 'secret123')
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/auth/login')
    expect(JSON.parse(String(init.body))).toEqual({ contact: '09123456789', password: 'secret123' })
    expect(auth.status).toBe('authenticated')
    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(0)
  })

  it('test_fr004_passes INVALID_CREDENTIALS to the form', async () => {
    setFetch(async () => json(401, { code: 'INVALID_CREDENTIALS', detail: null }))
    const auth = useAuthStore()
    await expect(auth.login('a@b.co', 'x')).rejects.toMatchObject({ code: 'INVALID_CREDENTIALS' })
    expect(auth.status).toBe('unknown')
  })

  it('test_fr006_logout forgets the user', async () => {
    const fetchMock = vi.fn(async (_url: RequestInfo | URL) => new Response(null, { status: 204 }))
    setFetch(fetchMock)
    const auth = useAuthStore()
    auth.status = 'authenticated'
    auth.user = USER
    await auth.logout()
    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/auth/logout')
    expect(auth.status).toBe('anonymous')
    expect(auth.user).toBeNull()
  })

  it('test_fr016_logout_removes_this_users_drafts', async () => {
    const store = memoryDraftStorage()
    setDraftStorage(store)
    const d = { noteId: 'n1', localId: 'l', noteType: 'TEXT', baseVersion: 1, title: 't', html: null, savedAt: '' } as const
    await store.set('u1:n1', d)
    await store.set('u2:n1', d)
    setFetch(async () => new Response(null, { status: 204 }))
    const auth = useAuthStore()
    auth.status = 'authenticated'
    auth.user = USER
    await auth.logout()
    expect([...store.data.keys()]).toEqual(['u2:n1'])
  })

  it('test_fr006_logout of an already ended session still signs out', async () => {
    setFetch(async () => json(401, { code: 'LOGIN_REQUIRED', detail: null }))
    const auth = useAuthStore()
    auth.status = 'authenticated'
    await auth.logout()
    expect(auth.status).toBe('anonymous')
  })

  it('test_fr006_logout reports a network failure and stays signed in', async () => {
    setFetch(async () => {
      throw new TypeError('Failed to fetch')
    })
    const auth = useAuthStore()
    auth.status = 'authenticated'
    await expect(auth.logout()).rejects.toMatchObject({ code: 'NETWORK_ERROR' })
    expect(auth.status).toBe('authenticated')
  })

  it('test_fr027_labels_and_board_of_the_previous_account_are_not_shown_after_switching', async () => {
    const OTHER = { id: 'u2', name: 'علی', email: null, phone: '09120000001' }
    const LABEL = { id: 'l1', name: 'کار', created_at: '', updated_at: '' }
    const responses: Record<string, unknown> = {
      '/api/auth/login': { user: USER },
      '/api/labels': [LABEL],
    }
    setFetch(async (url) => {
      const key = String(url)
      if (key === '/api/auth/logout') return new Response(null, { status: 204 })
      return json(200, responses[key])
    })
    const auth = useAuthStore()
    const labels = useLabelsStore()
    const board = useBoardStore()
    await auth.login('sara@example.com', 'secret123')
    labels.labels = [LABEL]
    labels.status = 'ready'
    board.others = [{ id: 'n1' } as never]
    board.status = 'ready'

    await auth.logout()
    expect(labels.labels).toEqual([])
    expect(labels.status).toBe('idle')
    expect(board.others).toEqual([])
    expect(board.status).toBe('idle')

    // A second account signs in on the same page: its own list is loaded.
    responses['/api/auth/login'] = { user: OTHER }
    responses['/api/labels'] = []
    await auth.login('09120000001', 'secret123')
    await labels.load()
    expect(labels.labels).toEqual([])
  })

  it('test_fr027_session_ending_elsewhere_also_forgets_the_labels', () => {
    const auth = useAuthStore()
    auth.status = 'authenticated'
    auth.user = USER
    const labels = useLabelsStore()
    labels.labels = [{ id: 'l1', name: 'کار', created_at: '', updated_at: '' }]
    labels.status = 'ready'
    auth.markSignedOut()
    expect(labels.labels).toEqual([])
    expect(labels.status).toBe('idle')
  })

  it('test_fr027_checking_the_same_account_again_keeps_the_labels', async () => {
    setFetch(async () => json(200, { user: USER }))
    const auth = useAuthStore()
    auth.status = 'authenticated'
    auth.user = USER
    const labels = useLabelsStore()
    labels.labels = [{ id: 'l1', name: 'کار', created_at: '', updated_at: '' }]
    labels.status = 'ready'
    await auth.check()
    expect(labels.labels).toHaveLength(1)
    expect(labels.status).toBe('ready')
  })
})
