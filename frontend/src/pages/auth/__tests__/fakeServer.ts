// A tiny fake API for page tests: "METHOD /api/path" → response.
import { vi } from 'vitest'

import { setFetch } from '../../../lib/api'

export type Handler = (body: unknown) => Response

export function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

export function fail(status: number, code: string): Response {
  return json(status, { code, detail: null })
}

export function fakeServer(routes: Record<string, Handler>) {
  const calls: { route: string; body: unknown }[] = []
  // Request headers, one entry per call, in the same order as `calls`.
  const headers: Record<string, string>[] = []
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const route = `${init?.method ?? 'GET'} ${String(input)}`
    // JSON bodies are parsed; an upload (FormData) is passed as it is.
    const raw = init?.body
    const body = raw instanceof FormData ? raw : raw ? (JSON.parse(String(raw)) as unknown) : undefined
    calls.push({ route, body })
    headers.push({ ...((init?.headers as Record<string, string> | undefined) ?? {}) })
    const handler = routes[route]
    if (!handler) throw new Error(`unexpected request ${route}`)
    return handler(body)
  })
  setFetch(fetchMock)
  return { calls, headers, fetchMock }
}
