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
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const route = `${init?.method ?? 'GET'} ${String(input)}`
    const body = init?.body ? (JSON.parse(String(init.body)) as unknown) : undefined
    calls.push({ route, body })
    const handler = routes[route]
    if (!handler) throw new Error(`unexpected request ${route}`)
    return handler(body)
  })
  setFetch(fetchMock)
  return { calls, fetchMock }
}
