<script setup>
import { ref } from 'vue'
import { exportCode, importCode } from '@/lib/caught.js'

const pasted = ref('')
const message = ref('')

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
  message.value = importCode(pasted.value) ? 'Loaded your progress.' : 'That code is not a Fish List progress code. It should start with ww1:'
  if (message.value.startsWith('Loaded')) pasted.value = ''
}

</script>

<template>
  <div class="progress-transfer">
    <p>Your catches are saved in this browser. To carry them elsewhere, copy this code and load it on the other device.</p>
    <div class="progress-transfer__row">
      <input class="fish-filters__input" :value="exportCode()" readonly aria-label="Your progress code" @focus="$event.target.select()" />
      <button type="button" class="ww-button" @click="copy">Copy code</button>
    </div>
    <div class="progress-transfer__row">
      <input v-model="pasted" class="fish-filters__input" placeholder="Paste a code starting with ww1:" aria-label="Progress code to load" />
      <button type="button" class="ww-button" :disabled="!pasted" @click="load">Load code</button>
    </div>
    <p v-if="message" class="progress-transfer__message" role="status">{{ message }}</p>
  </div>
</template>
