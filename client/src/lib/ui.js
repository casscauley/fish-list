import { ref, watch } from 'vue'
import { caught } from '@/lib/caught.js'

// UI state the map tracker keeps between visits: the sidebar mode and the filters. Progress lives in caught.js.
const KEY = 'whitewing:ui'
const DEFAULT_FILTERS = { search: '', region: '', lure: '', status: 'all' }

const saved = (() => {
  try { return JSON.parse(localStorage.getItem(KEY)) ?? {} } catch { return {} }
})()

// find: 1st click selects, a click on the selected fish marks it. complete: one click marks. filters: the filter form.
export const MODES = ['find', 'complete', 'filters']
export const mode = ref(MODES.includes(saved.mode) ? saved.mode : 'find')
export const filters = ref({ ...DEFAULT_FILTERS, ...saved.filters })

watch([mode, filters], () => localStorage.setItem(KEY, JSON.stringify({ mode: mode.value, filters: filters.value })), { deep: true })

export const filtersActive = () => Object.entries(DEFAULT_FILTERS).some(([k, v]) => filters.value[k] !== v)

// Filters dim fish rather than removing them: the board mirrors Scratch's, so every fish keeps its place.
export const matches = (f) => {
  const { search, region, lure, status } = filters.value
  const q = search.trim().toLowerCase()
  return (!q || `${f.name} ${f.region} ${f.spot}`.toLowerCase().includes(q))
    && (!region || f.region === region)
    && (!lure || f.lure === lure)
    && (status === 'all' || (status === 'caught') === caught.value.has(f.id))
}
