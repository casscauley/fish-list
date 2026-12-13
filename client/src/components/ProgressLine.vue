<script setup>
import { computed } from 'vue'
import { rewards } from '@/lib/options.js'

const props = defineProps({ count: Number, total: Number })

const pct = (n) => `${(n / props.total) * 100}%`
const next = computed(() => rewards.find((r) => r.count > props.count))
</script>

<template>
  <section class="progress-line" aria-label="Progress toward Scratch's rewards">
    <p class="progress-line__count"><strong>{{ count }}</strong> of {{ total }} kinds caught</p>
    <div class="progress-line__track" role="progressbar" :aria-valuenow="count" aria-valuemin="0" :aria-valuemax="total">
      <div class="progress-line__fill" :style="{ width: pct(count) }" />
      <div v-for="r in rewards" :key="r.count" class="progress-line__knot" :class="{ '-reached': count >= r.count }" :style="{ left: pct(r.count) }" :title="`${r.count}: ${r.name}`" />
    </div>
    <ol class="progress-line__rewards">
      <li v-for="r in rewards" :key="r.count" class="progress-line__reward" :class="{ '-reached': count >= r.count }" :style="{ left: pct(r.count) }">
        <span class="progress-line__reward-count">{{ r.count }}</span>
        <span class="progress-line__reward-name">{{ r.name }}</span>
      </li>
    </ol>
    <p class="progress-line__next">
      <template v-if="next">{{ next.count - count }} more for the {{ next.name }}. {{ next.detail }}</template>
      <template v-else>Every kind caught. The boards hang full.</template>
    </p>
  </section>
</template>
