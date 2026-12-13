<script setup>
import { lureOptions, regionColors, statusOptions } from '@/lib/options.js'

defineProps({ regions: Array })
const filters = defineModel()

const pickRegion = (r) => (filters.value.region = filters.value.region === r ? '' : r)
</script>

<template>
  <form class="fish-filters" role="search" @submit.prevent>
    <label class="fish-filters__field">
      <span class="fish-filters__label">Search</span>
      <input v-model="filters.search" type="search" class="fish-filters__input" placeholder="Fish or place" />
    </label>
    <label class="fish-filters__field">
      <span class="fish-filters__label">Lure</span>
      <select v-model="filters.lure" class="fish-filters__input">
        <option value="">Any lure</option>
        <option v-for="o in lureOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
      </select>
    </label>
    <fieldset class="fish-filters__status">
      <legend class="sr-only">Show</legend>
      <label v-for="o in statusOptions" :key="o.value" class="fish-filters__chip">
        <input v-model="filters.status" type="radio" name="status" :value="o.value" class="sr-only" />
        <span>{{ o.label }}</span>
      </label>
    </fieldset>
    <fieldset class="fish-filters__regions">
      <legend class="fish-filters__label">Regions</legend>
      <button v-for="r in regions" :key="r" type="button" class="fish-filters__region" :class="{ '-active': filters.region === r }" :aria-pressed="filters.region === r" :style="{ '--region': regionColors[r] }" @click="pickRegion(r)">
        <span class="fish-filters__swatch" aria-hidden="true" />{{ r }}
      </button>
    </fieldset>
  </form>
</template>
