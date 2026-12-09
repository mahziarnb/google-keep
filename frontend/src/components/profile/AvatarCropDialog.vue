<script setup lang="ts">
// Crop the chosen picture to a 1:1 square (FR-014 step 1; Dialogs mockup
// "برش تصویر پروفایل") with vue-advanced-cropper (ADR-011). Dragging moves
// the square, the slider (or the mouse wheel / pinch) zooms. "ذخیره تصویر"
// sends only the cropped square; the server checks it again, shrinks it to
// 512 x 512 and removes EXIF (P4-T04).
// check-orientation is off: it would fetch the blob: URL, which the
// Content-Security-Policy (connect-src 'self') blocks. Browsers already
// apply the EXIF orientation when they draw the picture.
import { ref } from 'vue'
import { Cropper } from 'vue-advanced-cropper'
import 'vue-advanced-cropper/dist/style.css'

import { ApiError } from '../../lib/api'
import { squareBlob, uploadAvatar, type AvatarType } from '../../lib/avatarImage'
import { errorMessage } from '../../lib/errors.fa'
import type { Profile } from '../../lib/profile'
import BaseButton from '../base/BaseButton.vue'
import BaseDialog from '../base/BaseDialog.vue'
import ErrorBanner from '../base/ErrorBanner.vue'

const props = defineProps<{ src: string; type: AvatarType }>()
const emit = defineEmits<{ close: []; saved: [profile: Profile] }>()

const cropper = ref<InstanceType<typeof Cropper> | null>(null)
const zoom = ref(1)
const error = ref<string | null>(null)
const saving = ref(false)

function onZoom(event: Event): void {
  const next = Number((event.target as HTMLInputElement).value)
  cropper.value?.zoom(next / zoom.value)
  zoom.value = next
}

async function save(): Promise<void> {
  if (saving.value) return
  error.value = null
  const canvas = cropper.value?.getResult().canvas
  if (!canvas) {
    error.value = errorMessage('INVALID_IMAGE')
    return
  }
  saving.value = true
  try {
    emit('saved', await uploadAvatar(await squareBlob(canvas, props.type), props.type))
  } catch (err) {
    error.value = errorMessage(err instanceof ApiError ? err.code : 'INVALID_IMAGE')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseDialog title="برش تصویر پروفایل" icon="crop" :busy="saving" @close="emit('close')">
    <div class="flex flex-col gap-3">
      <ErrorBanner v-if="error" :message="error" :retryable="false" />
      <div dir="ltr" class="overflow-hidden rounded-card bg-[#1c2024]">
        <Cropper
          ref="cropper"
          class="h-[260px]"
          :src="src"
          :stencil-props="{ aspectRatio: 1 }"
          image-restriction="stencil"
          :check-orientation="false"
        />
      </div>
      <label class="flex items-center gap-3 text-xs text-text-muted">
        <span>بزرگ‌نمایی</span>
        <input
          type="range"
          min="1"
          max="3"
          step="0.05"
          :value="zoom"
          class="flex-1 accent-primary"
          aria-label="بزرگ‌نمایی"
          @input="onZoom"
        />
      </label>
      <p class="text-xs text-text-muted">نسبت ۱:۱ | فقط JPG و PNG | حداکثر ۵ مگابایت</p>
    </div>
    <template #actions>
      <BaseButton variant="secondary" :disabled="saving" @click="emit('close')">انصراف</BaseButton>
      <BaseButton :loading="saving" @click="save">ذخیره تصویر</BaseButton>
    </template>
  </BaseDialog>
</template>
