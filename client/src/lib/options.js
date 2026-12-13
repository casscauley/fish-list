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

// Uncaught-ring color per region. The three marked "seen" were sampled from an in-game screenshot of Scratch's board;
// the game appears to color by area (all coast regions share one), so the rest are guesses until the extraction.
const COAST = '#3f8db2' // seen
export const regionColors = {
  'The Pillars': COAST,
  'Pharloom Bay': COAST,
  'Saltbreak Manor': COAST,
  'Clambite Cove': COAST,
  'Sharpshoal Reef': COAST,
  'Gamorga': '#305ba7', // seen
  'Drowned Depths': '#43a094', // seen
  'Moss Grotto': '#6b9c45',
  'The Marrow': '#c0663a',
  'Deep Docks': '#c98a3a',
  'Far Fields': '#c9a64c',
  'Greymoor': '#8d93a6',
  'Wisp Thicket': '#9c74c4',
  'Shellwood': '#86b45e',
  'Weavenest Atla': '#b9a9d8',
  'High Halls': '#d4b75e',
  'The Underworks': '#a65a3c',
  'The Slab': '#7f8894',
  'Mount Fay': '#a9cbe3',
  "Sinner's Road": '#937d5c',
  'Bilewater': '#71903c',
  'Putrified Ducts': '#806e3e',
  'Pale Lake': '#cbd7df',
  'Verdania': '#52b06d',
}
