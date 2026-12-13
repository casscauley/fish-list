<script setup>
import { ref } from 'vue'
import fish from '@/data/fish.json'
import { caught, toggle } from '@/lib/caught.js'
import FishFilters from '@/components/FishFilters.vue'
import FishSlot from '@/components/FishSlot.vue'
import ProgressLine from '@/components/ProgressLine.vue'
import ProgressTransfer from '@/components/ProgressTransfer.vue'

// ?embed drops the page header and credits for sites that frame the tracker inside their own article.
const embed = new URLSearchParams(location.search).has('embed')

const regions = [...new Set(fish.map((f) => f.region))]
const filters = ref({ search: '', region: '', lure: '', status: 'all' })

// Filters dim slots rather than removing them: the grid mirrors Scratch's board, so every fish keeps its place.
const matches = (f) => {
  const { search, region, lure, status } = filters.value
  const q = search.trim().toLowerCase()
  return (!q || `${f.name} ${f.region} ${f.spot}`.toLowerCase().includes(q))
    && (!region || f.region === region)
    && (!lure || f.lure === lure)
    && (status === 'all' || (status === 'caught') === caught.value.has(f.id))
}
</script>

<template>
  <div class="ww-page" :class="{ '-embed': embed }">
    <header v-if="!embed" class="ww-header">
      <h1 class="ww-header__title">Whitewing</h1>
      <p class="ww-header__lede">A fish tracker for Hollow Knight: Silksong's Sea of Sorrow, laid out like Scratch's board. Click a fish when you catch it; hover for where it bites.</p>
    </header>

    <ProgressLine :count="caught.size" :total="fish.length" />

    <div class="ww-layout">
      <main class="fish-grid" aria-label="Fish">
        <FishSlot v-for="f in fish" :key="f.id" :fish="f" :caught="caught.has(f.id)" :dim="!matches(f)" @toggle="toggle(f.id)" />
      </main>
      <aside class="ww-layout__side">
        <FishFilters v-model="filters" :regions />
        <ProgressTransfer />
      </aside>
    </div>

    <footer class="ww-footer">
      <p>Catch spots come from the <a href="https://cixgaming.com/articles/silksong-sea-of-sorrow-fishing/">cixgaming fishing guide</a>. Some are still unconfirmed and say so in their tooltip.</p>
      <p v-if="!embed">Fan-made and not affiliated with Team Cherry. <a href="https://github.com/casscauley/whitewing">Source on GitHub</a>.</p>
    </footer>
  </div>
</template>
