<script setup>
import { nextTick, ref } from 'vue'
import { reset } from '@/lib/caught.js'
import ProgressTransfer from '@/components/ProgressTransfer.vue'

// Save (move progress to another device) and trash (clear every catch), each opening an in-page dialog.
// Not confirm()/prompt(): sandboxed iframes can block those, which would make clearing impossible under ?embed.
const open = ref(null) // 'save' | 'clear' | null
const dialog = ref()

const show = async (which) => {
  open.value = which
  await nextTick()
  dialog.value?.querySelector('input, button:not(.progress-actions__close)')?.focus()
}
const close = () => (open.value = null)
const clear = () => {
  reset()
  close()
}
// Esc closes the dialog without also reaching the map (where it would deselect the fish)
const onKey = (e) => {
  if (e.key === 'Escape') {
    e.stopPropagation()
    close()
  }
}
</script>

<template>
  <div class="progress-actions">
    <button type="button" class="progress-actions__button" title="Move progress to another device" aria-label="Move progress to another device" @click="show('save')">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4h11l3 3v13H5z" /><path d="M8 4v5h7V4" /><path d="M8 20v-6h8v6" /></svg>
    </button>
    <button type="button" class="progress-actions__button -danger" title="Clear all catch data" aria-label="Clear all catch data" @click="show('clear')">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16" /><path d="M10 4h4" /><path d="M6 7l1 13h10l1-13" /><path d="M10 11v5M14 11v5" /></svg>
    </button>

    <Teleport to="body">
      <div v-if="open" class="progress-actions__backdrop" @click.self="close" @keydown="onKey">
        <div ref="dialog" class="progress-actions__dialog" role="dialog" aria-modal="true" :aria-labelledby="`progress-actions-${open}`">
          <button type="button" class="progress-actions__close" aria-label="Close" @click="close">✕</button>
          <template v-if="open === 'save'">
            <h2 :id="`progress-actions-${open}`" class="progress-actions__title">Move progress to another device</h2>
            <ProgressTransfer />
          </template>
          <template v-else>
            <h2 :id="`progress-actions-${open}`" class="progress-actions__title">Clear catches</h2>
            <p class="progress-actions__text">Are you sure you want to clear all catch data?</p>
            <div class="progress-actions__row">
              <button type="button" class="ww-button" @click="close">Cancel</button>
              <button type="button" class="ww-button -danger" @click="clear">Clear all catches</button>
            </div>
          </template>
        </div>
      </div>
    </Teleport>
  </div>
</template>
