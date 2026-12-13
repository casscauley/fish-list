# Fish List

A fish tracker for the Sea of Sorrow update to *Hollow Knight: Silksong*. Fish are laid out like Saltservant Scratch's board in the game, next to the game's map with every fish shown on the water it bites in. Click each fish as you catch it to see how close you are to Saltservant Scratch's rewards at 12, 22, 36 and 60 kinds. (Narrow screens get the board on its own.)

Progress is saved in your browser. Nothing is sent anywhere. To move progress between devices, use the save icon next to the title.

## Embedding

The tracker can be put inside another page:

```html
<iframe src="https://casscauley.github.io/fish-list/?embed" width="100%" height="900" style="border:0"></iframe>
```

`?embed` hides the page title and the link to this repo; the Team Cherry credit stays. Progress in an iframe is saved per site, so it is separate from progress saved on the GitHub Pages site.

## Development

```
cd client
npm install
npm run dev     # http://fish-list.localhost:5193/
npm run build   # static site in client/dist
```

Fish data lives in `client/src/data/fish.json`. Each fish has an `id` (also the saved-progress key, so don't rename one), `name`, `region`, `spot`, `lure` (`linecaster`, `lava` or `lifeblood`), and an optional `note` for spots the guides disagree on. Add an `icon` path and the board shows that image in place of the letter.

## Credits

The map, fish sprites, names and journal text come from *Hollow Knight: Silksong*, © Team Cherry (see `tools/` for how they're extracted). Guide spot descriptions come from the [cixgaming Sea of Sorrow fishing guide](https://cixgaming.com/articles/silksong-sea-of-sorrow-fishing/). Fan-made and not affiliated with Team Cherry.
