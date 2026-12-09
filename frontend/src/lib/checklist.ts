// Checklist items in the editor (P6-T08: FR-023, FR-019, BR-017, A-33).
//
// The editor keeps the whole list in sort order ("logical order"), ticked
// items included where they belong. It shows two sections: the unticked
// items, then "N done" with the ticked ones (FR-023 step 2). Unticking an
// item puts it back at its old place among the unticked ones, because its
// place in the list never changed (design document 4.3).
//
// Every item has a local `key` for Vue and for matching it with the
// server's id after the first save of a new item. Empty items stay in the
// editor but are never sent (BR-011).
import type { ItemContent, NoteItem } from './notes'

export const ITEMS_MAX = 200 // BR-017: valid (non-empty) items
export const ITEM_MAX = 500 // BR-017: characters per item, after trimming
export const ITEMS_TEXT_MAX = 20_000 // BR-017: all items together

export interface LocalItem {
  key: string
  /** The server's id; null until a new item was saved. */
  id: string | null
  text: string
  checked: boolean
}

let seq = 0
export function newKey(): string {
  seq += 1
  return `i${seq}`
}

export function newItem(text = ''): LocalItem {
  return { key: newKey(), id: null, text, checked: false }
}

/** The server's items in logical order (they arrive in display order). */
export function fromServer(items: NoteItem[]): LocalItem[] {
  return [...items]
    .sort((a, b) => a.sort_order - b.sort_order)
    .map((i) => ({ key: newKey(), id: i.id, text: i.text, checked: i.is_checked }))
}

export function isValid(item: Pick<LocalItem, 'text'>): boolean {
  return item.text.trim() !== ''
}

/** What a save sends: the non-empty items, trimmed, in logical order. */
export function toContent(items: LocalItem[]): ItemContent[] {
  return items.filter(isValid).map((i) => ({ id: i.id, text: i.text.trim(), is_checked: i.checked }))
}

/** The same list for the server's purposes (ids, trimmed text, ticks, order). */
export function sameItems(a: LocalItem[], b: LocalItem[]): boolean {
  const x = toContent(a)
  const y = toContent(b)
  return (
    x.length === y.length &&
    x.every((item, n) => item.id === y[n]!.id && item.text === y[n]!.text && item.is_checked === y[n]!.is_checked)
  )
}

/**
 * After a save, give new items the server's ids. The server stores the
 * sent (non-empty) items with sort_order 0, 1, 2, ... in the order sent,
 * so the n-th sent item is the n-th server item by sort_order.
 */
export function idsAfterSave(sent: LocalItem[], server: NoteItem[]): Map<string, string> {
  const valid = sent.filter(isValid)
  const stored = [...server].sort((a, b) => a.sort_order - b.sort_order)
  const ids = new Map<string, string>()
  if (valid.length !== stored.length) return ids
  valid.forEach((item, n) => ids.set(item.key, stored[n]!.id))
  return ids
}

/** Items take the server id saved for their key (a new item, or one sent again as new). */
export function withIds(items: LocalItem[], ids: Map<string, string>): LocalItem[] {
  return items.map((i) => {
    const id = ids.get(i.key)
    return id !== undefined && id !== i.id ? { ...i, id } : i
  })
}

/** The display order of the server and of the card: unticked, then ticked. */
export function displayOrder(items: LocalItem[]): LocalItem[] {
  return [...items.filter((i) => !i.checked), ...items.filter((i) => i.checked)]
}

/** The same text and ticks in the same logical order (ids ignored). */
export function sameText(items: LocalItem[], server: NoteItem[]): boolean {
  const x = toContent(items)
  const y = [...server].sort((a, b) => a.sort_order - b.sort_order)
  return x.length === y.length && x.every((i, n) => i.text === y[n]!.text && i.is_checked === y[n]!.is_checked)
}

/**
 * Move one item inside its section (unticked or ticked) from position
 * `from` to position `to` of that section; the other section keeps its
 * places in the whole list.
 */
export function moveInSection(items: LocalItem[], checked: boolean, from: number, to: number): LocalItem[] {
  const section = items.filter((i) => i.checked === checked)
  const moving = section[from]
  if (!moving || from === to) return items
  const rest = items.filter((i) => i !== moving)
  const others = section.filter((i) => i !== moving)
  // Put it right before the section item that will follow it, or right
  // after the section's last item when it goes to the end.
  const next = others[to]
  if (next) {
    const at = rest.indexOf(next)
    return [...rest.slice(0, at), moving, ...rest.slice(at)]
  }
  const last = others[others.length - 1]
  const at = last ? rest.indexOf(last) + 1 : rest.length
  return [...rest.slice(0, at), moving, ...rest.slice(at)]
}

/** BR-017 as the client sees it; null when the list can be saved. */
export function limitError(items: LocalItem[]): 'CHECKLIST_TOO_MANY_ITEMS' | 'CONTENT_TOO_LONG' | null {
  const valid = toContent(items)
  if (valid.length > ITEMS_MAX) return 'CHECKLIST_TOO_MANY_ITEMS'
  if (valid.reduce((sum, i) => sum + i.text.length, 0) > ITEMS_TEXT_MAX) return 'CONTENT_TOO_LONG'
  return null
}

/**
 * Undo and redo for the checklist (FR-019): whole-list snapshots for this
 * editing session only. Typing in one item is one step until another item
 * or another kind of change comes.
 */
export class ItemHistory {
  private past: LocalItem[][] = []
  private future: LocalItem[][] = []
  private lastTyping: string | null = null

  /** Call before a change, with the list as it was. `typingKey` groups typing in one item. */
  record(before: LocalItem[], typingKey: string | null = null): void {
    if (typingKey !== null && typingKey === this.lastTyping) return
    this.past.push(before.map((i) => ({ ...i })))
    if (this.past.length > 100) this.past.shift()
    this.future = []
    this.lastTyping = typingKey
  }

  get canUndo(): boolean {
    return this.past.length > 0
  }

  get canRedo(): boolean {
    return this.future.length > 0
  }

  undo(current: LocalItem[]): LocalItem[] | null {
    const previous = this.past.pop()
    if (!previous) return null
    this.future.push(current.map((i) => ({ ...i })))
    this.lastTyping = null
    return previous
  }

  redo(current: LocalItem[]): LocalItem[] | null {
    const next = this.future.pop()
    if (!next) return null
    this.past.push(current.map((i) => ({ ...i })))
    this.lastTyping = null
    return next
  }

  /** A new start (the note was reloaded or converted). */
  clear(): void {
    this.past = []
    this.future = []
    this.lastTyping = null
  }
}
