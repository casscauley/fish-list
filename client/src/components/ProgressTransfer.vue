<script setup>
import { ref } from 'vue'
import { exportCode, importCode, reset } from '@/lib/caught.js'

const pasted = ref('')
const message = ref('')
const confirmingReset = ref(false)

// navigator.clipboard is often blocked inside third-party iframes, so the code is also shown for manual copying.
const copy = async () => {
  try {
    await navigator.clipboard.writeText(exportCode())
    message.value = 'Copied your progress code.'
  } catch {
    message.value = 'Copy the code above by hand.'
  }
}

const load = () => {
  message.value = importCode(pasted.value) ? 'Loaded your progress.' : 'That code is not a Whitewing progress code. It should start with ww1:'
  if (message.value.startsWith('Loaded')) pasted.value = ''
}

// Two clicks instead of confirm(): sandboxed iframes can block modal dialogs, which would make reset impossible.
const clear = () => {
  if (!confirmingReset.value) return (confirmingReset.value = true)
  reset()
  confirmingReset.value = false
  message.value = 'Cleared every catch.'
}
</script>

<template>
  <details class="progress-transfer">
    <summary class="progress-transfer__summary">Move progress to another device</summary>
    <div class="progress-transfer__body">
      <p>Your catches are saved in this browser. To carry them elsewhere, copy this code and load it on the other device.</p>
      <div class="progress-transfer__row">
        <input class="fish-filters__input" :value="exportCode()" readonly aria-label="Your progress code" @focus="$event.target.select()" />
        <button type="button" class="ww-button" @click="copy">Copy code</button>
      </div>
      <div class="progress-transfer__row">
        <input v-model="pasted" class="fish-filters__input" placeholder="Paste a code starting with ww1:" aria-label="Progress code to load" />
        <button type="button" class="ww-button" :disabled="!pasted" @click="load">Load code</button>
      </div>
      <div class="progress-transfer__row">
        <button type="button" class="ww-button -danger" @click="clear">{{ confirmingReset ? 'Click again to clear every catch' : 'Clear every catch' }}</button>
      </div>
      <p v-if="message" class="progress-transfer__message" role="status">{{ message }}</p>
    </div>
  </details>
</template>
