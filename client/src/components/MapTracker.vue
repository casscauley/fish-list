<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import fish from '@/data/fish.json'
import scenes from '@/data/scenes.json'
import spots from '@/data/spots.json'
import { caught, toggle } from '@/lib/caught.js'
import { lureOptions } from '@/lib/options.js'
import { mode } from '@/lib/ui.js'
import { usePanZoom } from '@/lib/usePanZoom.js'
import FishSlot from '@/components/FishSlot.vue'
import ProgressLine from '@/components/ProgressLine.vue'
import ProgressActions from '@/components/ProgressActions.vue'

defineProps({ embed: Boolean })

const byId = Object.fromEntries(fish.map((f) => [f.id, f]))
const boardOrder = Object.fromEntries(fish.map((f, i) => [f.id, i]))
const lureLabel = (value) => lureOptions.find((o) => o.value === value).label

// The map: one image per room (rendered in unrest-game-ui, copied by tools/sync-map.sh), stacked at their boxes
const mapBase = `${import.meta.env.BASE_URL}map/`
const manifest = shallowRef(null)
fetch(`${mapBase}rooms.json`).then((r) => r.json()).then((m) => (manifest.value = m))
const rooms = computed(() => (manifest.value?.rooms ?? []).map(({ room, box }) => ({ room, box, src: `${mapBase}rooms/${encodeURIComponent(room)}.webp` })))

const selectedId = ref(null)
const selected = computed(() => byId[selectedId.value] ?? null)
const deselect = () => (selectedId.value = null)

const el = ref()
const { view, fit, showBox } = usePanZoom(el, () => manifest.value?.size, {
  // A click (not a drag) on empty map clears the selection
  onClick: deselect,
})
watch(manifest, () => nextTick(fit))

// Room edges are snapped to device pixels so neighbouring rooms meet without seams (see unrest-game-ui MapView.vue)
const snap = (v) => Math.round(v * devicePixelRatio) / devicePixelRatio
const stage = computed(() => ({ x: snap(view.x), y: snap(view.y) }))
const roomStyles = computed(() => {
  const s = view.scale
  return rooms.value.map(({ box: [x0, y0, x1, y1] }) => {
    const [l, t] = [snap(x0 * s), snap(y0 * s)]
    return { left: `${l}px`, top: `${t}px`, width: `${snap(x1 * s) - l}px`, height: `${snap(y1 * s) - t}px` }
  })
})
const toScreen = (x, y) => [stage.value.x + x * view.scale, stage.value.y + y * view.scale]

// Fish sit on the water they're caught in: spots.json has one entry per fishing water body (its surface in map
// px, from the game's scenes). Zoomed in, a spot's fish stand in a row on its surface (two at most). Zoomed
// out, each room collapses to one marker counting the fish still to catch there; a selected fish always shows.
const ZOOMED_IN = 0.45
const zoomedIn = computed(() => view.scale >= ZOOMED_IN)
const pinSize = computed(() => Math.round(Math.max(14, Math.min(28, 44 * view.scale))))
const spotFish = spots.map((s) => Object.keys(s.fish).sort((a, b) => boardOrder[a] - boardOrder[b]).map((id) => byId[id]))

const pins = computed(() => {
  const size = pinSize.value, step = size + 2
  const out = []
  spots.forEach((s, si) => {
    const here = spotFish[si].filter((f) => zoomedIn.value || f === selected.value)
    if (!here.length) return
    const [cx, cy] = toScreen(s.x, s.y)
    // As many as fit on the water, but never more than two rows: a narrow pool's row runs past its edges sideways
    // rather than stacking up into the empty space above the room
    const fits = Math.floor((s.w * view.scale) / step) || 1
    const perRow = Math.min(here.length, Math.max(fits, Math.ceil(here.length / 2)))
    here.forEach((f, i) => {
      const col = i % perRow, row = Math.floor(i / perRow)
      const rowLen = Math.min(perRow, here.length - row * perRow)
      out.push({ key: `${si}:${f.id}`, fish: f, spot: s, chance: s.fish[f.id],
        left: cx + (col - (rowLen - 1) / 2) * step, top: cy - size / 2 - 1 - row * step })
    })
  })
  return out
})

// Zoomed out: one marker per room, at its busiest spot (spots sit on the room's drawing, unlike a box centre)
const roomMarkers = (() => {
  const best = {}
  spots.forEach((s, si) => {
    const n = spotFish[si].length
    if (!best[s.room] || n > best[s.room].n) best[s.room] = { spot: s, n }
  })
  return Object.entries(best).map(([room, { spot }]) => ({
    room, spot, fish: fish.filter((f) => f.rooms?.[room]),
  }))
})()
const markerLeft = (m) => m.fish.filter((f) => !caught.value.has(f.id)).length
const markerStyle = (m) => { const [x, y] = toScreen(m.spot.x, m.spot.y); return { left: `${x}px`, top: `${y}px` } }
const zoomToRoom = (room) => showBox(scenes[room].box, { zoom: 4, pad: 120 })

// What a click does in the current mode (shared by the board and the map icons)
// Only selecting moves the map; marking a fish caught (in either mode) leaves the view where it is
const act = (f) => {
  if (mode.value === 'complete') {
    selectedId.value = f.id
    toggle(f.id)
  } else if (selectedId.value === f.id) {
    toggle(f.id)
  } else {
    selectedId.value = f.id
    const box = boxOf(f)
    if (box) showBox(box)
  }
}
const actionHint = (f) => {
  const verb = caught.value.has(f.id) ? 'unmark' : 'mark caught'
  if (mode.value === 'complete') return `Click to ${verb}.`
  return selectedId.value === f.id ? `Click again to ${verb}.` : 'Click to show on the map.'
}

// Selecting a fish brings its spots into view (only if some are off-screen)
function boxOf(f) {
  const pts = spots.filter((s) => s.fish[f.id])
  if (!pts.length) return null
  return [Math.min(...pts.map((s) => s.x - s.w / 2)), Math.min(...pts.map((s) => s.y - 40)), Math.max(...pts.map((s) => s.x + s.w / 2)), Math.max(...pts.map((s) => s.y + 10))]
}

// Rooms for the popper, best odds first, with the game's zone names; rooms off the map say so
const roomList = (f) => Object.entries(f.rooms ?? {}).map(([room, chance]) => ({ room, chance, zone: scenes[room]?.zone, onMap: !!scenes[room]?.box }))
const pct = (c) => `${Math.round(c * 100)}%`

// Hover details: from the board, a popper against the sidebar's right edge at the pointer's height; from the
// map, a tooltip above the icon or room marker
const sidebar = ref()
const hover = ref(null)
const boardHover = (f, event) => (hover.value = { fish: f, top: event.clientY - sidebar.value.getBoundingClientRect().top })

const onKey = (e) => { if (e.key === 'Escape') deselect() }
onMounted(() => addEventListener('keydown', onKey))
onBeforeUnmount(() => removeEventListener('keydown', onKey))

const tabs = [
  { mode: 'find', label: 'Find', title: 'Find: click a fish to see where it bites, click it again to mark it caught' },
  { mode: 'complete', label: 'Complete', title: 'Complete: one click marks a fish caught' },
]
</script>

<template>
  <div class="map-tracker" :class="{ '-embed': embed }">
    <aside ref="sidebar" class="map-tracker__sidebar" @mouseleave="hover = null">
      <div class="map-tracker__head">
        <h1 v-if="!embed" class="map-tracker__title">Whitewing</h1>
        <ProgressActions />
      </div>
      <nav class="map-tracker__tabs" role="tablist" aria-label="Mode">
        <button v-for="t in tabs" :key="t.mode" type="button" role="tab" class="map-tracker__tab" :class="{ '-active': mode === t.mode }" :aria-selected="mode === t.mode" :title="t.title" @click="mode = t.mode">
          <svg v-if="t.mode === 'find'" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="M15.5 15.5 21 21" /></svg>
          <svg v-else viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12.5 9.5 18 20 6.5" /></svg>
          <span>{{ t.label }}</span>
        </button>
      </nav>

      <ProgressLine class="map-tracker__progress" :count="caught.size" :total="fish.length" />

      <div class="fish-grid map-tracker__board" aria-label="Fish">
        <FishSlot v-for="f in fish" :key="f.id" :fish="f" :caught="caught.has(f.id)" :selected="selectedId === f.id" :tip="false"
          :aria-current="selectedId === f.id || undefined" @toggle="act(f)" @mousemove="boardHover(f, $event)" @mouseleave="hover = null" />
      </div>

      <footer class="map-tracker__credits">
        <p>Map, fish and text from Hollow Knight: Silksong, © Team Cherry. Fan-made and not affiliated with Team Cherry.</p>
        <p v-if="!embed"><a href="https://github.com/casscauley/whitewing">Source on GitHub</a></p>
      </footer>
    </aside>

    <div v-if="hover?.top !== undefined" class="map-tracker__popper" :style="{ top: `${hover.top}px` }">
      <h3 class="map-tracker__popper-name">{{ hover.fish.name }}</h3>
      <p class="map-tracker__lore">{{ caught.has(hover.fish.id) ? hover.fish.description : hover.fish.hint }}</p>
      <p class="map-tracker__where">Bites in {{ roomList(hover.fish).length }} {{ roomList(hover.fish).length === 1 ? 'room' : 'rooms' }}:</p>
      <ul class="map-tracker__rooms">
        <li v-for="r in roomList(hover.fish)" :key="r.room">{{ r.zone }} <span class="map-tracker__room-id">{{ r.room }}</span> {{ pct(r.chance) }}<template v-if="!r.onMap"> (not on the map)</template></li>
      </ul>
      <p class="map-tracker__spot">Guide: {{ hover.fish.spot }}</p>
      <p v-if="hover.fish.lure !== 'linecaster'" class="map-tracker__lure" :class="`-${hover.fish.lure}`">Needs the {{ lureLabel(hover.fish.lure) }}</p>
      <p v-if="hover.fish.note" class="map-tracker__note">{{ hover.fish.note }}</p>
      <p class="map-tracker__action">{{ actionHint(hover.fish) }}</p>
    </div>

    <div ref="el" class="map-tracker__map">
      <div class="map-tracker__stage" :style="{ transform: `translate(${stage.x}px, ${stage.y}px)` }">
        <img v-for="(r, i) in rooms" :key="r.room" :src="r.src" :style="roomStyles[i]" class="map-tracker__room" alt="" draggable="false" decoding="async" />
      </div>

      <template v-if="!zoomedIn && !selected">
        <button v-for="m in roomMarkers" :key="m.room" type="button" class="map-tracker__marker" :class="{ '-done': !markerLeft(m) }" :style="markerStyle(m)"
          :aria-label="`${scenes[m.room].zone}: ${markerLeft(m)} of ${m.fish.length} fish to catch`" @click="zoomToRoom(m.room)" @mouseenter="hover = { marker: m }" @mouseleave="hover = null">
          {{ markerLeft(m) || '✓' }}
        </button>
      </template>

      <button v-for="p in pins" :key="p.key" type="button" class="map-tracker__pin" :class="{ '-caught': caught.has(p.fish.id), '-dim': selected && p.fish !== selected, '-selected': selected === p.fish }"
        :style="{ left: `${p.left}px`, top: `${p.top}px`, '--region': p.fish.color, '--pin': `${pinSize}px` }"
        :aria-label="`${p.fish.name}, ${scenes[p.spot.room].zone}`" @click="act(p.fish)" @mouseenter="hover = { pin: p }" @mouseleave="hover = null">
        <img v-if="caught.has(p.fish.id)" :src="p.fish.icon" alt="" draggable="false" />
        <span v-else class="map-tracker__pin-ring" />
      </button>

      <div v-if="hover?.pin" class="map-tracker__tooltip" :style="{ left: `${hover.pin.left}px`, top: `${hover.pin.top - pinSize / 2}px` }">
        <h3 class="map-tracker__popper-name">{{ hover.pin.fish.name }}</h3>
        <p class="map-tracker__where">{{ scenes[hover.pin.spot.room].zone }} <span class="map-tracker__room-id">{{ hover.pin.spot.room }}</span>: {{ pct(hover.pin.chance) }}</p>
        <p v-if="hover.pin.spot.approx" class="map-tracker__note">Somewhere in this room; the exact water isn't known.</p>
        <p class="map-tracker__action">{{ actionHint(hover.pin.fish) }}</p>
      </div>
      <div v-else-if="hover?.marker" class="map-tracker__tooltip" :style="markerStyle(hover.marker)">
        <h3 class="map-tracker__popper-name">{{ scenes[hover.marker.room].zone }}</h3>
        <ul class="map-tracker__rooms">
          <li v-for="f in hover.marker.fish" :key="f.id" :class="{ '-caught': caught.has(f.id) }">{{ f.name }} {{ pct(f.rooms[hover.marker.room]) }}</li>
        </ul>
        <p class="map-tracker__action">Click to zoom in.</p>
      </div>

      <p v-if="selected && !boxOf(selected)" class="map-tracker__notice">{{ selected.name }} isn't in any room on the map.</p>
      <button v-if="selected" type="button" class="ww-button map-tracker__deselect" @click="deselect">✕ Deselect {{ selected.name }}</button>
    </div>
  </div>
</template>
