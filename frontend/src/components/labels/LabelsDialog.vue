<script setup lang="ts">
// "Edit labels" (FR-027; Dialogs mockup): a field to create a label, then
// each label with delete and rename. Rename turns the name into a field;
// Enter or the check button saves it, Escape cancels. Deleting a label only
// unlinks it from its notes; the notes and their text stay (FR-027).
// Errors come from the server (BR-020 limit, BR-021 same name) and show
// under the field they belong to.
import { nextTick, onMounted, ref } from 'vue'

import AppIcon from '../base/AppIcon.vue'
import BaseDialog from '../base/BaseDialog.vue'
import { MAX_LABEL_NAME, type Label } from '../../lib/labels'
import { errorMessage } from '../../lib/errors.fa'
import { useLabelsStore } from '../../stores/labels'

const emit = defineEmits<{ close: [] }>()
const store = useLabelsStore()

const newName = ref('')
const createError = ref<string | null>(null)
const busy = ref(false)
/** The label being renamed, with its field's text and error. */
const editing = ref<{ id: string; name: string; error: string | null } | null>(null)
const listError = ref<string | null>(null)

onMounted(() => void store.load())

async function create(): Promise<void> {
  const name = newName.value.trim()
  if (name === '' || busy.value) return
  busy.value = true
  const result = await store.create(name)
  busy.value = false
  if ('code' in result) createError.value = result.code
  else {
    newName.value = ''
    createError.value = null
  }
}

function cancelNew(): void {
  newName.value = ''
  createError.value = null
}

async function startRename(label: Label): Promise<void> {
  editing.value = { id: label.id, name: label.name, error: null }
  await nextTick()
  const field = document.getElementById(`rename-${label.id}`) as HTMLInputElement | null
  field?.focus()
  field?.select()
}

async function saveRename(): Promise<void> {
  const current = editing.value
  if (!current || busy.value) return
  const name = current.name.trim()
  if (name === store.byId(current.id)?.name) {
    editing.value = null
    return
  }
  busy.value = true
  const code = await store.rename(current.id, name)
  busy.value = false
  if (code) current.error = code
  else editing.value = null
}

function onRenameKey(event: KeyboardEvent): void {
  if (event.key === 'Enter') {
    event.preventDefault()
    void saveRename()
  } else if (event.key === 'Escape') {
    // Cancel the rename only; the dialog stays open.
    event.stopPropagation()
    editing.value = null
  }
}

async function remove(label: Label): Promise<void> {
  if (busy.value) return
  busy.value = true
  listError.value = await store.remove(label.id)
  busy.value = false
  if (editing.value?.id === label.id) editing.value = null
}
</script>

<template>
  <BaseDialog title="ویرایش برچسب‌ها" :width="380" @close="emit('close')">
    <!-- New label. -->
    <div class="flex items-center gap-1">
      <button
        type="button"
        aria-label="انصراف"
        title="انصراف"
        class="inline-flex size-11 shrink-0 md:size-10 items-center justify-center rounded-full text-text-secondary hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary"
        @click="cancelNew"
      >
        <AppIcon name="close" :size="20" />
      </button>
      <label for="new-label" class="sr-only">برچسب جدید</label>
      <input
        id="new-label"
        v-model="newName"
        type="text"
        :maxlength="MAX_LABEL_NAME"
        autocomplete="off"
        placeholder="ایجاد برچسب جدید"
        :aria-invalid="createError ? 'true' : undefined"
        :aria-describedby="createError ? 'new-label-error' : undefined"
        class="h-11 min-w-0 flex-1 md:h-10 border-b border-input-border bg-transparent px-1 text-sm focus:border-primary focus:outline-none"
        @keydown.enter.prevent="create"
      />
      <button
        type="button"
        aria-label="ذخیره"
        title="ذخیره"
        :disabled="busy || newName.trim() === ''"
        class="inline-flex size-11 shrink-0 md:size-10 items-center justify-center rounded-full text-primary hover:bg-primary-soft focus-visible:outline-2 focus-visible:outline-primary disabled:text-text-muted disabled:hover:bg-transparent"
        @click="create"
      >
        <AppIcon name="check" :size="20" />
      </button>
    </div>
    <p v-if="createError" id="new-label-error" role="alert" class="ms-11 mt-1 text-xs text-error">
      {{ errorMessage(createError) }}
    </p>

    <p v-if="store.status === 'loading'" role="status" class="py-3 text-sm text-text-muted">در حال بارگذاری برچسب‌ها…</p>
    <p v-else-if="store.status === 'error'" role="alert" class="py-3 text-sm text-error">
      {{ errorMessage(store.errorCode) }}
      <button type="button" class="ms-1 font-bold underline" @click="store.load(true)">تلاش دوباره</button>
    </p>
    <ul v-else class="mt-2 max-h-[50vh] overflow-y-auto" aria-label="برچسب‌ها">
      <li v-for="label in store.labels" :key="label.id">
        <div class="flex min-h-11 items-center gap-1">
          <button
            type="button"
            :aria-label="`حذف برچسب ${label.name}`"
            :title="`حذف برچسب ${label.name}`"
            :disabled="busy"
            class="inline-flex size-11 shrink-0 md:size-10 items-center justify-center rounded-full text-text-secondary hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50"
            @click="remove(label)"
          >
            <AppIcon name="trash" :size="18" />
          </button>
          <template v-if="editing?.id === label.id">
            <label :for="`rename-${label.id}`" class="sr-only">نام تازه برچسب {{ label.name }}</label>
            <input
              :id="`rename-${label.id}`"
              v-model="editing.name"
              type="text"
              :maxlength="MAX_LABEL_NAME"
              autocomplete="off"
              :aria-invalid="editing.error ? 'true' : undefined"
              class="h-11 min-w-0 flex-1 md:h-10 border-b border-primary bg-transparent px-1 text-sm focus:outline-none"
              @keydown="onRenameKey"
            />
            <button
              type="button"
              aria-label="ذخیره نام"
              title="ذخیره نام"
              :disabled="busy"
              class="inline-flex size-11 shrink-0 md:size-10 items-center justify-center rounded-full text-primary hover:bg-primary-soft focus-visible:outline-2 focus-visible:outline-primary"
              @click="saveRename"
            >
              <AppIcon name="check" :size="18" />
            </button>
          </template>
          <template v-else>
            <span class="min-w-0 flex-1 px-1 text-sm break-words">{{ label.name }}</span>
            <button
              type="button"
              :aria-label="`تغییر نام ${label.name}`"
              :title="`تغییر نام ${label.name}`"
              :disabled="busy"
              class="inline-flex size-11 shrink-0 md:size-10 items-center justify-center rounded-full text-text-secondary hover:bg-hover focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50"
              @click="startRename(label)"
            >
              <AppIcon name="pencil" :size="18" />
            </button>
          </template>
        </div>
        <p v-if="editing?.id === label.id && editing.error" role="alert" class="ms-11 mb-1 text-xs text-error">
          {{ errorMessage(editing.error) }}
        </p>
      </li>
    </ul>
    <p v-if="listError" role="alert" class="mt-2 text-xs text-error">{{ errorMessage(listError) }}</p>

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
