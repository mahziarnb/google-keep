// API client (skeleton). Every call goes to /api on the same origin with
// cookies; errors arrive as {"code", "detail"} (ADR-013).
//
// Token refresh is single-flight (design document 3.1): within a tab only
// one refresh runs and every request that got 401 waits for it; across tabs
// the refresh runs inside navigator.locks 'auth-refresh', and the tab that
// gets the lock first re-checks /api/auth/me in case another tab already
// refreshed. Never send a refresh token twice: reuse revokes the session.
// When the refresh itself fails, the session is over: the handler set with
// setOnLoginRequired (main.ts) sends the user to the login page.

export interface ApiErrorBody {
  code: string
  detail: unknown
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly detail: unknown = null,
    readonly headers: Headers = new Headers(),
  ) {
    super(code)
    this.name = 'ApiError'
  }
}

export const API_BASE = '/api'
const NO_REFRESH_PATHS = ['/auth/refresh', '/auth/login']
// Guest flows (registration and password recovery) use their own cookies;
// their 401s mean "start that step again", never "refresh the session".
const NO_REFRESH_PREFIXES = ['/auth/register', '/auth/password-reset']

function mayRefresh(path: string): boolean {
  if (NO_REFRESH_PATHS.includes(path)) return false
  return !NO_REFRESH_PREFIXES.some((p) => path === p || path.startsWith(`${p}/`))
}

type FetchFn = typeof fetch

let fetchImpl: FetchFn = (...args) => fetch(...args)
let inflight: Promise<void> | null = null
let onLoginRequired: (() => void) | null = null

/** Called once whenever a refresh fails and the user must log in again. */
export function setOnLoginRequired(handler: (() => void) | null): void {
  onLoginRequired = handler
}

/** For tests: replace fetch. */
export function setFetch(fn: FetchFn): void {
  fetchImpl = fn
}

async function withLock(task: () => Promise<void>): Promise<void> {
  const locks = typeof navigator !== 'undefined' ? navigator.locks : undefined
  if (locks) {
    await locks.request('auth-refresh', task)
  } else {
    await task()
  }
}

/** Refresh the session once, shared by every waiting request. */
export function refreshOnce(): Promise<void> {
  inflight ??= withLock(async () => {
    const probe = await fetchImpl(`${API_BASE}/auth/me`, { credentials: 'include' })
    if (probe.ok) return // another tab already refreshed
    const r = await fetchImpl(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
    })
    if (!r.ok) {
      onLoginRequired?.()
      throw new ApiError(401, 'LOGIN_REQUIRED')
    }
  }).finally(() => {
    inflight = null
  })
  return inflight
}

async function toApiError(response: Response): Promise<ApiError> {
  let code = 'INTERNAL_ERROR'
  let detail: unknown = null
  try {
    const body = (await response.json()) as Partial<ApiErrorBody>
    if (typeof body.code === 'string') code = body.code
    detail = body.detail ?? null
  } catch {
    if (response.status === 502 || response.status === 503 || response.status === 504) {
      code = 'SERVICE_UNAVAILABLE'
    }
  }
  return new ApiError(response.status, code, detail, response.headers)
}

export interface RequestOptions {
  method?: string
  /** Sent as JSON. Use `form` for multipart uploads. */
  json?: unknown
  form?: FormData
  headers?: Record<string, string>
  signal?: AbortSignal
  /** Let the request finish after the page is closed (pagehide). */
  keepalive?: boolean
  /** Return the Response itself (a file download), not its JSON body. */
  raw?: boolean
}

/** Call the API and return the parsed JSON body (or null for 204). */
export async function apiRequest<T = unknown>(path: string, options: RequestOptions = {}): Promise<T> {
  const send = (): Promise<Response> => {
    const headers: Record<string, string> = { Accept: 'application/json', ...options.headers }
    let body: BodyInit | undefined
    if (options.form) {
      body = options.form
    } else if (options.json !== undefined) {
      headers['Content-Type'] = 'application/json'
      body = JSON.stringify(options.json)
    }
    return fetchImpl(`${API_BASE}${path}`, {
      method: options.method ?? (body ? 'POST' : 'GET'),
      headers,
      body,
      credentials: 'include',
      signal: options.signal,
      keepalive: options.keepalive,
    })
  }

  let response: Response
  try {
    response = await send()
    if (response.status === 401 && mayRefresh(path)) {
      await refreshOnce()
      response = await send()
    }
  } catch (err) {
    if (err instanceof ApiError) throw err
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new ApiError(0, 'NETWORK_ERROR')
  }

  if (!response.ok) throw await toApiError(response)
  if (options.raw) return response as T
  if (response.status === 204) return null as T
  return (await response.json()) as T
}
