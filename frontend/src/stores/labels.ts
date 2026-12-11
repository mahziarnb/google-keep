// The user's labels (FR-027), shared by the side menu, the "edit labels"
// dialog, the label picker and the # suggestions. Changes go to the server
// first; the list then shows the server's answer. Renaming or deleting a
// label also updates the label chips on the board's cards.
import { defineStore } from 'pinia'
import { ref } from 'vue'

import { ApiError } from '../lib/api'
import { createLabel, deleteLabel, listLabels, renameLabel, type Label } from '../lib/labels'
import { useBoardStore } from './board'

export type LabelsStatus = 'idle' | 'loading' | 'ready' | 'error'

const codeOf = (err: unknown): string => (err instanceof ApiError ? err.code : 'NETWORK_ERROR')

export const useLabelsStore = defineStore('labels', () => {
  const labels = ref<Label[]>([])
  const status = ref<LabelsStatus>('idle')
  const errorCode = ref<string | null>(null)

  /** Load once; `force` loads again (after an error, or to refresh). */
  async function load(force = false): Promise<void> {
    if (status.value === 'loading' || (status.value === 'ready' && !force)) return
    status.value = 'loading'
    errorCode.value = null
    try {
      labels.value = await listLabels()
      status.value = 'ready'
    } catch (err) {
      errorCode.value = codeOf(err)
      status.value = 'error'
    }
  }

  /** Create a label. Returns it, or the error code. */
  async function create(name: string): Promise<{ label: Label } | { code: string }> {
    try {
      const label = await createLabel(name)
      labels.value = [...labels.value, label]
      return { label }
    } catch (err) {
      return { code: codeOf(err) }
    }
  }

  /** Rename a label. Returns null on success, else the error code. */
  async function rename(id: string, name: string): Promise<string | null> {
    try {
      const label = await renameLabel(id, name)
      labels.value = labels.value.map((l) => (l.id === id ? label : l))
      useBoardStore().relabel(id, label.name)
      return null
    } catch (err) {
      const code = codeOf(err)
      if (code === 'LABEL_NOT_FOUND') await load(true)
      return code
    }
  }

  /** Delete a label: notes keep their text, only the link goes (FR-027). */
  async function remove(id: string): Promise<string | null> {
    try {
      await deleteLabel(id)
    } catch (err) {
      const code = codeOf(err)
      if (code !== 'LABEL_NOT_FOUND') return code
    }
    labels.value = labels.value.filter((l) => l.id !== id)
    useBoardStore().relabel(id, null)
    return null
  }

  /** Forget everything: another account (or none) is signed in now. */
  function reset(): void {
    labels.value = []
    status.value = 'idle'
    errorCode.value = null
  }

  function byId(id: string): Label | undefined {
    return labels.value.find((l) => l.id === id)
  }

  return { labels, status, errorCode, load, create, rename, remove, byId, reset }
})
