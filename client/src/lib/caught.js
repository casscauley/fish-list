import { ref } from 'vue'
import fish from '@/data/fish.json'

const KEY = 'whitewing:caught'
const known = new Set(fish.map((f) => f.id))
const CODE_PREFIX = 'ww1:'

// Unknown ids are dropped on read so a renamed fish can't inflate the count.
const parse = (ids) => new Set((Array.isArray(ids) ? ids : []).filter((id) => known.has(id)))

const load = () => {
  try { return parse(JSON.parse(localStorage.getItem(KEY))) } catch { return new Set() }
}

export const caught = ref(load())

const save = () => localStorage.setItem(KEY, JSON.stringify([...caught.value]))

export const toggle = (id) => {
  caught.value.has(id) ? caught.value.delete(id) : caught.value.add(id)
  save()
}

export const reset = () => {
  caught.value.clear()
  save()
}

export const exportCode = () => CODE_PREFIX + [...caught.value].join('.')

export const importCode = (code) => {
  const text = code.trim()
  if (!text.startsWith(CODE_PREFIX)) return false
  caught.value = parse(text.slice(CODE_PREFIX.length).split('.'))
  save()
  return true
}

// Keeps an embedded copy and a full-page copy of the tracker in step.
addEventListener('storage', (e) => { if (e.key === KEY) caught.value = load() })
