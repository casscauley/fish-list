<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import fish from '@/data/fish.json'
import scenes from '@/data/scenes.json'
import { caught, toggle } from '@/lib/caught.js'
import { lureOptions } from '@/lib/options.js'
import { filters, filtersActive, matches, mode } from '@/lib/ui.js'
import { usePanZoom } from '@/lib/usePanZoom.js'
import FishFilters from '@/components/FishFilters.vue'
import FishSlot from '@/components/FishSlot.vue'
import ProgressLine from '@/components/ProgressLine.vue'
import ProgressTransfer from '@/components/ProgressTransfer.vue'

defineProps({ embed: Boolean })

const regions = [...new Set(fish.map((f) => f.region))]
const byId = Object.fromEntries(fish.map((f) => [f.id, f]))
const lureLabel = (value) => lureOptions.find((o) => o.value === value).label

// The map: one image per room (rendered in unrest-game-ui, copied by tools/sync-map.sh), stacked at their boxes
const mapBase = `${import.meta.env.BASE_URL}map/`
const manifest = shallowRef(null)
fetch(`${mapBase}rooms.json`).then((r) => r.json()).then((m) => (manifest.value = m))
const rooms = computed(() => (manifest.value?.rooms ?? []).map(({ room, box }) => ({ room, box, src: `${mapBase}rooms/${encodeURIComponent(room)}.webp` })))

const selectedId = ref(null)
const selected = computed(() => byId[selectedId.value] ?? null)

const el = ref()
const { view, fit, showBox } = usePanZoom(el, () => manifest.value?.size, {
  // A click (not a drag) on empty map clears the selection
  onClick: () => (selectedId.value = null),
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

// Fish icons: one per (fish, room) at the room's centre. Fish sharing a room sit in a small grid around it, in
// board order. Icons shrink when zoomed out (12 to 28 screen px) so neighbouring rooms' clusters stay apart.
const pinSize = computed(() => Math.round(Math.max(12, Math.min(28, 40 * view.scale))))
const pins = (() => {
  const out = []
  for (const [room, { box }] of Object.entries(scenes)) {
    if (!box) continue
    const here = fish.filter((f) => f.rooms?.[room])
    const cols = Math.ceil(Math.sqrt(here.length))
    const rows = Math.ceil(here.length / cols)
    here.forEach((f, i) => {
      const [c, r] = [i % cols, Math.floor(i / cols)]
      out.push({ key: `${room}:${f.id}`, fish: f, room, chance: f.rooms[room],
        x: (box[0] + box[2]) / 2, y: (box[1] + box[3]) / 2, dx: c - (cols - 1) / 2, dy: r - (rows - 1) / 2 })
    })
  }
  return out
})()
const pinStyle = (p) => {
  const step = pinSize.value + 2
  return { left: `${stage.value.x + p.x * view.scale + p.dx * step}px`, top: `${stage.value.y + p.y * view.scale + p.dy * step}px` }
}
const pinDim = (p) => !matches(p.fish) || (selected.value && p.fish !== selected.value)

// What a click does in the current mode (shared by the board and the map icons)
const act = (f) => {
  if (mode.value === 'complete') {
    selectedId.value = f.id
    toggle(f.id)
  } else if (selectedId.value === f.id) {
    toggle(f.id)
  } else {
    selectedId.value = f.id
  }
}
const actionHint = (f) => {
  const verb = caught.value.has(f.id) ? 'unmark' : 'mark caught'
  if (mode.value === 'complete') return `Click to ${verb}.`
  return selectedId.value === f.id ? `Click again to ${verb}.` : 'Click to show on the map.'
}

// Selecting a fish brings its rooms into view (only if some are off-screen)
const boxOf = (f) => {
  const boxes = Object.keys(f.rooms ?? {}).map((r) => scenes[r]?.box).filter(Boolean)
  if (!boxes.length) return null
  return [Math.min(...boxes.map((b) => b[0])), Math.min(...boxes.map((b) => b[1])), Math.max(...boxes.map((b) => b[2])), Math.max(...boxes.map((b) => b[3]))]
}
watch(selected, (f) => {
  const box = f && boxOf(f)
  if (box) showBox(box)
})

// Rooms for the popper, best odds first, with the game's zone names; rooms off the map say so
const roomList = (f) => Object.entries(f.rooms ?? {}).map(([room, chance]) => ({ room, chance, zone: scenes[room]?.zone, onMap: !!scenes[room]?.box }))
const pct = (c) => `${Math.round(c * 100)}%`

// Hover details: from the board, a popper against the sidebar's right edge at the pointer's height; from a map
// icon, a tooltip above the icon
const sidebar = ref()
const hover = ref(null)
const boardHover = (f, event) => (hover.value = { fish: f, top: event.clientY - sidebar.value.getBoundingClientRect().top })
const pinHover = (p) => (hover.value = { fish: p.fish, room: p.room, chance: p.chance, pin: p })

const onKey = (e) => { if (e.key === 'Escape') selectedId.value = null }
onMounted(() => addEventListener('keydown', onKey))
onBeforeUnmount(() => removeEventListener('keydown', onKey))

const tabs = [
  { mode: 'find', label: 'Find', title: 'Find: click a fish to see where it bites, click it again to mark it caught' },
  { mode: 'complete', label: 'Complete', title: 'Complete: one click marks a fish caught' },
  { mode: 'filters', label: 'Filters', title: 'Filters and progress codes' },
]
</script>

<template>
  <div class="map-tracker" :class="{ '-embed': embed }">
    <aside ref="sidebar" class="map-tracker__sidebar" @mouseleave="hover = null">
      <h1 v-if="!embed" class="map-tracker__title">Whitewing</h1>
      <nav class="map-tracker__tabs" role="tablist" aria-label="Mode">
        <button v-for="t in tabs" :key="t.mode" type="button" role="tab" class="map-tracker__tab" :class="{ '-active': mode === t.mode }" :aria-selected="mode === t.mode" :aria-label="t.label" :title="t.title" @click="mode = t.mode">
          <svg v-if="t.mode === 'find'" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="M15.5 15.5 21 21" /></svg>
          <svg v-else-if="t.mode === 'complete'" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12.5 9.5 18 20 6.5" /></svg>
          <svg v-else viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h4M12 17h8" /><circle cx="16" cy="7" r="2" /><circle cx="10" cy="17" r="2" /></svg>
          <span v-if="t.mode === 'filters' && filtersActive()" class="map-tracker__tab-dot" aria-label="filters on" />
        </button>
      </nav>

      <ProgressLine class="map-tracker__progress" :count="caught.size" :total="fish.length" />

      <template v-if="mode === 'filters'">
        <FishFilters v-model="filters" :regions />
        <ProgressTransfer />
      </template>
      <div v-else class="fish-grid map-tracker__board" aria-label="Fish">
        <FishSlot v-for="f in fish" :key="f.id" :fish="f" :caught="caught.has(f.id)" :dim="!matches(f)" :selected="selectedId === f.id" :tip="false"
          :aria-current="selectedId === f.id || undefined" @toggle="act(f)" @mousemove="boardHover(f, $event)" @mouseleave="hover = null" />
      </div>

      <footer class="map-tracker__credits">
        <p>Map, fish and text from Hollow Knight: Silksong, © Team Cherry. Fan-made and not affiliated with Team Cherry.</p>
        <p v-if="!embed"><a href="https://github.com/casscauley/whitewing">Source on GitHub</a></p>
      </footer>
    </aside>

    <div v-if="hover && !hover.pin" class="map-tracker__popper" :style="{ top: `${hover.top}px` }">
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
      <button v-for="p in pins" :key="p.key" type="button" class="map-tracker__pin" :class="{ '-caught': caught.has(p.fish.id), '-dim': pinDim(p), '-selected': selected === p.fish }"
        :style="[pinStyle(p), { '--region': p.fish.color, '--pin': `${pinSize}px` }]" :aria-label="`${p.fish.name}, ${scenes[p.room].zone}`" @click="act(p.fish)" @mouseenter="pinHover(p)" @mouseleave="hover = null">
        <img v-if="caught.has(p.fish.id)" :src="p.fish.icon" alt="" draggable="false" />
        <span v-else class="map-tracker__pin-ring" />
      </button>
      <div v-if="hover?.pin" class="map-tracker__tooltip" :style="pinStyle(hover.pin)">
        <h3 class="map-tracker__popper-name">{{ hover.fish.name }}</h3>
        <p class="map-tracker__where">{{ scenes[hover.room].zone }} <span class="map-tracker__room-id">{{ hover.room }}</span>: {{ pct(hover.chance) }}</p>
        <p class="map-tracker__action">{{ actionHint(hover.fish) }}</p>
      </div>
      <p v-if="selected && !boxOf(selected)" class="map-tracker__notice">{{ selected.name }} isn't in any room on the map.</p>
    </div>
  </div>
</template>
