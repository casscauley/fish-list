import fish from '@/data/fish.json'

export const lureOptions = [
  { value: 'linecaster', label: 'Linecaster Lure' },
  { value: 'lava', label: 'Lava Lure' },
  { value: 'lifeblood', label: 'Lifeblood Lure' },
]

export const statusOptions = [
  { value: 'all', label: 'All' },
  { value: 'missing', label: 'Not caught' },
  { value: 'caught', label: 'Caught' },
]

// Rewards from Saltservant Scratch for distinct kinds turned in.
export const rewards = [
  { count: 12, name: "Reeler's Rite", detail: 'Scratch starts showing which fish you are missing.' },
  { count: 22, name: 'Lava Lure', detail: 'Opens up the lava pools.' },
  { count: 36, name: 'Bedchamber Key', detail: 'Opens the room with the Lifeblood Lure.' },
  { count: 60, name: "Reeler's Memento", detail: 'The boards hang full.' },
]

// Ring color per guide region, for the filter swatches: the game colors each fish by its own hint region
// (fish.color, from the game files), so a guide region takes the color of its first fish.
export const regionColors = Object.fromEntries(fish.toReversed().map((f) => [f.region, f.color]))
