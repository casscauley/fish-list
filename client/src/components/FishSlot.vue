<script setup>
import { lureOptions } from '@/lib/options.js'

// selected: the map tracker's chosen fish (game-style corner brackets). tip: the in-slot tooltip, which the map
// tracker replaces with a popper beside its sidebar.
defineProps({ fish: Object, caught: Boolean, dim: Boolean, selected: Boolean, tip: { type: Boolean, default: true } })
defineEmits(['toggle'])

const lureLabel = (value) => lureOptions.find((o) => o.value === value).label
</script>

<template>
  <button type="button" class="fish-slot" :class="{ '-caught': caught, '-dim': dim, '-selected': selected }" :style="{ '--region': fish.color }" :aria-pressed="caught" @click="$emit('toggle')">
    <template v-if="caught">
      <img v-if="fish.icon" class="fish-slot__icon" :src="fish.icon" alt="" />
      <span v-else class="fish-slot__icon -placeholder" aria-hidden="true">{{ fish.name[0] }}</span>
    </template>
    <span v-else class="fish-slot__ring" aria-hidden="true" />
    <span v-if="tip" class="fish-slot__tip">
      <span class="fish-slot__name">{{ fish.name }}</span>
      <span class="fish-slot__region">{{ fish.region }}</span>
      <span class="fish-slot__spot">{{ fish.spot }}</span>
      <!-- The game's own journal text: the region hint until the fish is caught, then its description. -->
      <span class="fish-slot__lore">{{ caught ? fish.description : fish.hint }}</span>
      <span v-if="fish.lure !== 'linecaster'" class="fish-slot__lure" :class="`-${fish.lure}`">Needs the {{ lureLabel(fish.lure) }}</span>
      <span v-if="fish.note" class="fish-slot__note">{{ fish.note }}</span>
      <span class="fish-slot__state">{{ caught ? 'Caught. Click to unmark.' : 'Click to mark caught.' }}</span>
    </span>
  </button>
</template>
