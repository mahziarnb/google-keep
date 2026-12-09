<script setup lang="ts">
// Version history (Dialogs mockup; FR-022, UC-006 step 4).
//
// The note's current text first, marked "current version", then up to 30
// earlier text snapshots, newest first, each downloadable as a .txt file.
// Snapshots are text only (no formatting, no images). Restoring a version
// is outside the MVP (FR-022), so there is no restore button; downloading
// does not change the note.
import { nextTick, onMounted, ref } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import { formatDateTime } from '../../lib/date'
import { errorMessage } from '../../lib/errors.fa'
import { ApiError } from '../../lib/api'
import { downloadVersion, listVersions, type Note, type NoteVersion } from '../../lib/notes'

const props = defineProps<{ note: Note }>()
const emit = defineEmits<{ close: [] }>()

const state = ref<'loading' | 'ready' | 'error'>('loading')
const versions = ref<NoteVersion[]>([])
const loadError = ref('')
const downloading = ref<string | null>(null)
const downloadError = ref('')
const panel = ref<HTMLElement | null>(null)

function code(err: unknown): string {
  return err instanceof ApiError ? err.code : 'NETWORK_ERROR'
}

async function load(): Promise<void> {
  state.value = 'loading'
  try {
    versions.value = await listVersions(props.note.id)
    state.value = 'ready'
  } catch (err) {
    loadError.value = errorMessage(code(err))
    state.value = 'error'
  }
}

async function download(version: NoteVersion): Promise<void> {
  if (downloading.value) return
  downloading.value = version.id
  downloadError.value = ''
  try {
    const { blob, filename } = await downloadVersion(props.note.id, version.id)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.append(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 0)
  } catch (err) {
    downloadError.value = `دانلود انجام نشد. ${errorMessage(code(err))}`
  } finally {
    downloading.value = null
  }
}

/** Escape and Tab stay inside this dialog; Escape closes only the dialog. */
function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()
    event.stopPropagation()
    emit('close')
    return
  }
  if (event.key !== 'Tab' || !panel.value) return
  event.stopPropagation()
  const items = [...panel.value.querySelectorAll<HTMLElement>('button:not([disabled])')]
  const first = items[0]
  const last = items[items.length - 1]
  if (!first || !last) return
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

onMounted(async () => {
  await nextTick()
  panel.value?.querySelector<HTMLElement>('[data-close]')?.focus()
  await load()
})
</script>

<template>
  <div
    class="fixed inset-0 z-[60] flex items-center justify-center bg-[rgba(28,32,36,.45)] p-4"
    @click.self="emit('close')"
    @keydown="onKeydown"
  >
    <div
      ref="panel"
      role="dialog"
      aria-modal="true"
      aria-labelledby="history-title"
      class="flex max-h-full w-[480px] max-w-full flex-col rounded-2xl bg-surface p-6 shadow-[0_16px_48px_rgba(28,32,36,.22)]"
    >
      <div class="mb-3 flex items-center gap-2.5">
        <AppIcon name="history" :size="24" class="shrink-0 text-text-secondary" />
        <h3 id="history-title" class="text-lg font-bold text-text">تاریخچه نسخه‌ها</h3>
      </div>
      <p class="mb-2 text-xs text-text-muted">فقط متن عنوان و بدنه یا موارد چک‌لیست ذخیره می‌شود | حداکثر ۳۰ نسخه</p>

      <div class="min-h-0 overflow-y-auto">
        <ul aria-label="نسخه‌ها">
          <li class="flex items-center gap-3 border-b border-border py-2.5">
            <AppIcon name="history" :size="18" class="shrink-0 text-text-muted" />
            <span class="flex-1 text-sm text-text">
              {{ formatDateTime(note.updated_at) }}
              <span class="ms-1 inline-flex items-center rounded-full bg-primary-soft px-2.5 py-[5px] text-xs leading-none text-primary-dark">
                نسخه فعلی
              </span>
            </span>
          </li>
          <template v-if="state === 'ready'">
            <li v-for="version in versions" :key="version.id" class="flex items-center gap-3 border-b border-border py-2.5">
              <AppIcon name="history" :size="18" class="shrink-0 text-text-muted" />
              <span class="flex-1 text-sm text-text">{{ formatDateTime(version.created_at) }}</span>
              <button
                type="button"
                :aria-label="`دانلود نسخه ${formatDateTime(version.created_at)} (.txt)`"
                class="inline-flex h-9 shrink-0 items-center gap-1.5 rounded-lg border border-border bg-surface px-3 text-[13px] font-bold text-text hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
                :disabled="downloading !== null"
                @click="download(version)"
              >
                <AppIcon name="download" :size="16" />
                <template v-if="downloading === version.id">در حال دانلود…</template>
                <template v-else>دانلود <bdi dir="ltr">.txt</bdi></template>
              </button>
            </li>
          </template>
        </ul>

        <div v-if="state === 'loading'" class="flex flex-col gap-2 py-3" aria-busy="true">
          <span class="sr-only" role="status">در حال بارگذاری نسخه‌ها</span>
          <span v-for="i in 3" :key="i" class="h-9 animate-pulse rounded-lg bg-hover" />
        </div>
        <p v-else-if="state === 'ready' && versions.length === 0" class="py-4 text-center text-sm text-text-muted">
          هنوز نسخه قبلی‌ای ذخیره نشده است.
        </p>
        <div
          v-else-if="state === 'error'"
          role="alert"
          class="mt-3 flex items-center gap-3 rounded-card bg-error-bg px-4 py-2.5 text-sm text-error"
        >
          <AppIcon name="alert" :size="20" class="shrink-0" />
          <span class="flex-1">{{ loadError }}</span>
          <button type="button" class="inline-flex shrink-0 items-center gap-1.5 p-2 font-bold" @click="load">
            <AppIcon name="refresh" :size="16" />
            تلاش دوباره
          </button>
        </div>
        <p v-if="downloadError" role="alert" class="mt-3 text-sm text-error">{{ downloadError }}</p>
      </div>

      <div class="mt-5 flex justify-end">
        <button
          type="button"
          data-close
          class="h-11 rounded-[10px] border border-border bg-surface px-[18px] text-sm font-bold text-text hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary"
          @click="emit('close')"
        >
          بستن
        </button>
      </div>
    </div>
  </div>
</template>
