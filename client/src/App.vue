<script setup>
import { onBeforeUnmount, ref } from 'vue'
import fish from '@/data/fish.json'
import { caught, toggle } from '@/lib/caught.js'
import { filters, matches } from '@/lib/ui.js'
import FishFilters from '@/components/FishFilters.vue'
import FishSlot from '@/components/FishSlot.vue'
import MapTracker from '@/components/MapTracker.vue'
import ProgressLine from '@/components/ProgressLine.vue'
import ProgressActions from '@/components/ProgressActions.vue'

// ?embed drops the page header and credits for sites that frame the tracker inside their own article.
const embed = new URLSearchParams(location.search).has('embed')

// Wide screens get the map tracker; narrow ones keep the board page until the mobile pass.
const wideQuery = matchMedia('(min-width: 900px)')
const wide = ref(wideQuery.matches)
const onWide = (e) => (wide.value = e.matches)
wideQuery.addEventListener('change', onWide)
onBeforeUnmount(() => wideQuery.removeEventListener('change', onWide))

const regions = [...new Set(fish.map((f) => f.region))]
</script>

<template>
  <MapTracker v-if="wide" :embed />
  <div v-else class="ww-page" :class="{ '-embed': embed }">
    <header class="ww-header">
      <div class="ww-header__row">
        <h1 v-if="!embed" class="ww-header__title">Fish List</h1>
        <ProgressActions :embed />
      </div>
      <p v-if="!embed" class="ww-header__lede">A fish tracker for Hollow Knight: Silksong's Sea of Sorrow, laid out like Scratch's board. Click a fish when you catch it; hover for where it bites.</p>
    </header>

    <ProgressLine :count="caught.size" :total="fish.length" />

    <div class="ww-layout">
      <main class="fish-grid" aria-label="Fish">
        <FishSlot v-for="f in fish" :key="f.id" :fish="f" :caught="caught.has(f.id)" :dim="!matches(f)" @toggle="toggle(f.id)" />
      </main>
      <aside class="ww-layout__side">
        <FishFilters v-model="filters" :regions />
      </aside>
    </div>

    <footer class="ww-footer">
      <p>Catch spots come from the <a href="https://cixgaming.com/articles/silksong-sea-of-sorrow-fishing/">cixgaming fishing guide</a>. Some are still unconfirmed and say so in their tooltip.</p>
      <p v-if="!embed">Fan-made and not affiliated with Team Cherry. <a href="https://github.com/casscauley/fish-list">Source on GitHub</a>.</p>
    </footer>
  </div>
</template>
