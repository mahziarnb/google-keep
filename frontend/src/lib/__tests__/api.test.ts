import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, apiRequest, refreshOnce, setFetch, setOnLoginRequired } from '../api'

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

afterEach(() => {
  setFetch((...args) => fetch(...args))
  setOnLoginRequired(null)
  vi.restoreAllMocks()
})

describe('apiRequest', () => {
  it('sends JSON with cookies to /api and returns the body', async () => {
    const fetchMock = vi.fn(async () => json(200, { ok: true }))
    setFetch(fetchMock)
    await expect(apiRequest('/things', { json: { a: 1 } })).resolves.toEqual({ ok: true })
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/api/things')
    expect(init.method).toBe('POST')
    expect(init.credentials).toBe('include')
    expect((init.headers as Record<string, string>)['Content-Type']).toBe('application/json')
    expect(init.body).toBe('{"a":1}')
  })

  it('turns {code, detail} into an ApiError', async () => {
    setFetch(async () => json(429, { code: 'RATE_LIMITED', detail: { retry_after: 60 } }))
    const err = await apiRequest('/x').catch((e: unknown) => e)
    expect(err).toBeInstanceOf(ApiError)
    expect((err as ApiError).status).toBe(429)
    expect((err as ApiError).code).toBe('RATE_LIMITED')
    expect((err as ApiError).detail).toEqual({ retry_after: 60 })
  })

  it('reports a network failure as NETWORK_ERROR', async () => {
    setFetch(async () => {
      throw new TypeError('Failed to fetch')
    })
    await expect(apiRequest('/x')).rejects.toMatchObject({ code: 'NETWORK_ERROR', status: 0 })
  })

  it('maps a non-JSON 503 from the proxy to SERVICE_UNAVAILABLE', async () => {
    setFetch(async () => new Response('<html>', { status: 503 }))
    await expect(apiRequest('/x')).rejects.toMatchObject({ code: 'SERVICE_UNAVAILABLE' })
  })

  it('returns null for 204', async () => {
    setFetch(async () => new Response(null, { status: 204 }))
    await expect(apiRequest('/x', { method: 'DELETE' })).resolves.toBeNull()
  })
})

describe('single-flight refresh', () => {
  it('runs one refresh for many concurrent 401s, then retries each request', async () => {
    let refreshed = false
    const calls: string[] = []
    setFetch(async (input, init) => {
      const url = String(input)
      calls.push(`${init?.method ?? 'GET'} ${url}`)
      if (url === '/api/auth/me') return json(401, { code: 'UNAUTHORIZED', detail: null })
      if (url === '/api/auth/refresh') {
        await new Promise((r) => setTimeout(r, 10))
        refreshed = true
        return json(200, {})
      }
      return refreshed ? json(200, { url }) : json(401, { code: 'UNAUTHORIZED', detail: null })
    })

    const results = await Promise.all([apiRequest('/a'), apiRequest('/b'), apiRequest('/c')])
    expect(results).toEqual([{ url: '/api/a' }, { url: '/api/b' }, { url: '/api/c' }])
    expect(calls.filter((c) => c === 'POST /api/auth/refresh')).toHaveLength(1)
  })

  it('skips the refresh when another tab already refreshed', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) =>
      String(input) === '/api/auth/me' ? json(200, {}) : json(500, {}),
    )
    setFetch(fetchMock)
    await refreshOnce()
    expect(fetchMock.mock.calls.map((c) => String(c[0]))).toEqual(['/api/auth/me'])
  })

  it('fails with LOGIN_REQUIRED when the refresh is refused', async () => {
    setFetch(async (input) =>
      String(input).endsWith('/auth/refresh') || String(input).endsWith('/auth/me')
        ? json(401, { code: 'REFRESH_EXPIRED', detail: null })
        : json(401, { code: 'UNAUTHORIZED', detail: null }),
    )
    await expect(apiRequest('/notes')).rejects.toMatchObject({ code: 'LOGIN_REQUIRED' })
  })

  it('test_nfr002_calls the login-required handler once when the refresh fails', async () => {
    const handler = vi.fn()
    setOnLoginRequired(handler)
    setFetch(async () => json(401, { code: 'LOGIN_REQUIRED', detail: null }))
    await Promise.all([
      apiRequest('/a').catch(() => null),
      apiRequest('/b').catch(() => null),
    ])
    expect(handler).toHaveBeenCalledTimes(1)
  })

  it('never refreshes for the refresh or login calls themselves', async () => {
    const fetchMock = vi.fn(async () => json(401, { code: 'UNAUTHORIZED', detail: null }))
    setFetch(fetchMock)
    await expect(apiRequest('/auth/login', { json: {} })).rejects.toMatchObject({
      code: 'UNAUTHORIZED',
    })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('never refreshes for registration and recovery steps', async () => {
    const fetchMock = vi.fn(async () => json(401, { code: 'REGISTRATION_TOKEN_INVALID', detail: null }))
    setFetch(fetchMock)
    await expect(apiRequest('/auth/register/current')).rejects.toMatchObject({
      code: 'REGISTRATION_TOKEN_INVALID',
    })
    await expect(apiRequest('/auth/password-reset/password', { json: {} })).rejects.toMatchObject({
      code: 'REGISTRATION_TOKEN_INVALID',
    })
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })
})
