<script setup lang="ts">
// "Label the note" (FR-028; Dialogs mockup "انتخاب برچسب از منوی
// یادداشت"): a name field that filters the user's labels, then each label
// with a check box. Ticking links the label at once, unticking unlinks it.
// A name no label has yet can be created here and is linked right away
// (FR-027: the same rules as everywhere, checked on the server).
import { computed, onMounted, ref } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import BaseDialog from '../base/BaseDialog.vue'
import { findLabel, matchLabels, MAX_LABEL_NAME } from '../../lib/labels'
import { errorMessage } from '../../lib/errors.fa'
import type { NoteLabel } from '../../lib/notes'
import { useLabelsStore } from '../../stores/labels'

const props = withDefaults(defineProps<{ selected: NoteLabel[]; busy?: boolean; error?: string | null }>(), {
  busy: false,
  error: null,
})
const emit = defineEmits<{ toggle: [labelId: string, linked: boolean]; create: [name: string]; close: [] }>()

const store = useLabelsStore()
const query = ref('')

onMounted(() => void store.load())

const shown = computed(() => matchLabels(store.labels, query.value))
const isOn = (id: string): boolean => props.selected.some((l) => l.id === id)
/** "Create label «x»": only for a name no label has yet. */
const canCreate = computed(() => query.value.trim() !== '' && !findLabel(store.labels, query.value))

function create(): void {
  if (canCreate.value && !props.busy) emit('create', query.value.trim())
}

/** Enter: create the typed name, or tick the only label that matches. */
function onEnter(): void {
  if (canCreate.value) create()
  else if (shown.value.length === 1 && shown.value[0]) emit('toggle', shown.value[0].id, !isOn(shown.value[0].id))
}

defineExpose({ clear: () => (query.value = '') })
</script>

<template>
  <BaseDialog title="برچسب‌گذاری یادداشت" :width="340" @close="emit('close')">
    <label for="label-picker-name" class="sr-only">نام برچسب</label>
    <div class="relative mb-2">
      <input
        id="label-picker-name"
        v-model="query"
        type="text"
        :maxlength="MAX_LABEL_NAME"
        autocomplete="off"
        placeholder="نام برچسب را وارد کنید"
        class="h-11 w-full rounded-control md:h-10 border border-input-border bg-surface ps-3 pe-9 text-sm focus:border-primary focus:outline-none"
        @keydown.enter.prevent="onEnter"
      />
      <AppIcon name="search" :size="18" class="pointer-events-none absolute end-3 top-1/2 -translate-y-1/2 text-text-muted" />
    </div>

    <p v-if="error" role="alert" class="mb-2 text-xs text-error">{{ errorMessage(error) }}</p>

    <p v-if="store.status === 'loading'" role="status" class="py-3 text-sm text-text-muted">در حال بارگذاری برچسب‌ها…</p>
    <p v-else-if="store.status === 'error'" role="alert" class="py-3 text-sm text-error">
      {{ errorMessage(store.errorCode) }}
      <button type="button" class="ms-1 font-bold underline" @click="store.load(true)">تلاش دوباره</button>
    </p>
    <template v-else>
      <ul class="-mx-2 max-h-64 overflow-y-auto" aria-label="برچسب‌ها">
        <li v-for="label in shown" :key="label.id">
          <label class="flex min-h-11 cursor-pointer md:min-h-10 items-center gap-3 rounded-md px-2 text-sm hover:bg-hover">
            <input
              type="checkbox"
              class="size-4 accent-primary"
              :checked="isOn(label.id)"
              :disabled="busy"
              @change="emit('toggle', label.id, ($event.target as HTMLInputElement).checked)"
            />
            <span class="min-w-0 flex-1 break-words">{{ label.name }}</span>
          </label>
        </li>
      </ul>
      <p v-if="store.labels.length === 0 && !canCreate" class="py-2 text-sm text-text-muted">هنوز برچسبی نساخته‌اید.</p>
      <button
        v-if="canCreate"
        type="button"
        class="-mx-2 flex min-h-11 w-[calc(100%+1rem)] items-center gap-3 rounded-md px-2 text-start text-sm font-bold text-primary-dark hover:bg-hover disabled:opacity-50 md:min-h-10"
        :disabled="busy"
        @click="create"
      >
        <AppIcon name="plus" :size="18" />
        <span class="min-w-0 break-words">ایجاد برچسب «{{ query.trim() }}»</span>
      </button>
    </template>

    <template #actions>
      <button
        type="button"
        class="h-11 rounded-[10px] px-4 md:h-10 text-sm font-bold text-primary hover:bg-primary-soft focus-visible:outline-2 focus-visible:outline-primary"
        @click="emit('close')"
      >
        تمام
      </button>
    </template>
  </BaseDialog>
</template>
