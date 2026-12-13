// Copied from unrest-game-ui's demo (demo/src/usePanZoom.js), never imported, so this repo builds on its own.
// Added here: showBox (animated fit to a map box, left alone when the box is already on screen).
import { onBeforeUnmount, onMounted, reactive } from 'vue'

// Pan and zoom for a fixed size stage (map pixels) inside a viewport element. `view` is { x, y, scale }: the
// stage's top-left corner in viewport px and viewport px per map px. Drag pans, wheel and pinch zoom about the
// pointer, a click that doesn't move calls onClick with map px.
export function usePanZoom(viewport, getSize, { maxScale = 6, onClick } = {}) {
  const view = reactive({ x: 0, y: 0, scale: 1 })
  const pointers = new Map()
  let gesture = null
  let fitScale = 1
  let fitted = false

  const rect = () => viewport.value.getBoundingClientRect()
  const clamp = (scale) => Math.min(maxScale, Math.max(fitScale / 2, scale))

  const fit = () => {
    const size = getSize()
    const { width, height } = rect()
    if (!size || !width) return
    fitScale = Math.min(width / size[0], height / size[1]) * 0.95
    view.scale = fitScale
    view.x = (width - size[0] * fitScale) / 2
    view.y = (height - size[1] * fitScale) / 2
    fitted = true
  }

  // Zoom by `factor` keeping viewport point (px, py) fixed; defaults to the viewport centre
  const zoomAt = (factor, px, py) => {
    if (px === undefined) {
      const { width, height } = rect()
      ;[px, py] = [width / 2, height / 2]
    }
    const scale = clamp(view.scale * factor)
    view.x = px - ((px - view.x) * scale) / view.scale
    view.y = py - ((py - view.y) * scale) / view.scale
    view.scale = scale
  }

  // Put map point (x, y) in the middle of the viewport, zoomed in to at least `minFit` times the fitted scale
  const centerOn = (x, y, minFit = 3) => {
    const { width, height } = rect()
    view.scale = clamp(Math.max(view.scale, fitScale * minFit))
    view.x = width / 2 - x * view.scale
    view.y = height / 2 - y * view.scale
  }

  const local = (event) => {
    const r = rect()
    return { x: event.clientX - r.left, y: event.clientY - r.top }
  }
  const toMap = ({ x, y }) => ({ x: (x - view.x) / view.scale, y: (y - view.y) / view.scale })

  const startGesture = () => {
    const [a, b] = [...pointers.values()]
    gesture = b
      ? { pinch: Math.hypot(a.x - b.x, a.y - b.y), mid: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, moved: true }
      : { last: { ...a }, start: { ...a }, moved: false }
  }

  const onPointerDown = (event) => {
    if (event.button !== 0 || event.target.closest('button, a')) return
    viewport.value.setPointerCapture(event.pointerId)
    pointers.set(event.pointerId, local(event))
    startGesture()
  }

  const onPointerMove = (event) => {
    if (!pointers.has(event.pointerId)) return
    pointers.set(event.pointerId, local(event))
    const [a, b] = [...pointers.values()]
    if (b) {
      const dist = Math.hypot(a.x - b.x, a.y - b.y)
      const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }
      view.x += mid.x - gesture.mid.x
      view.y += mid.y - gesture.mid.y
      zoomAt(dist / gesture.pinch, mid.x, mid.y)
      Object.assign(gesture, { pinch: dist, mid })
    } else {
      view.x += a.x - gesture.last.x
      view.y += a.y - gesture.last.y
      gesture.last = { ...a }
      gesture.moved ||= Math.hypot(a.x - gesture.start.x, a.y - gesture.start.y) > 4
    }
  }

  const onPointerUp = (event) => {
    if (!pointers.has(event.pointerId)) return
    const point = pointers.get(event.pointerId)
    pointers.delete(event.pointerId)
    if (!pointers.size && !gesture.moved && event.type === 'pointerup') onClick?.(toMap(point))
    if (pointers.size) startGesture()
  }

  const onWheel = (event) => {
    event.preventDefault()
    const { x, y } = local(event)
    zoomAt(Math.exp(-event.deltaY * (event.deltaMode ? 0.05 : 0.0015)), x, y)
  }

  const listeners = { pointerdown: onPointerDown, pointermove: onPointerMove, pointerup: onPointerUp, pointercancel: onPointerUp, wheel: onWheel }
  let observer
  onMounted(() => {
    for (const [name, fn] of Object.entries(listeners)) viewport.value.addEventListener(name, fn, { passive: false })
    // Fit once the viewport has a size and the stage size is known; later resizes keep the current view
    observer = new ResizeObserver(() => fitted || fit())
    observer.observe(viewport.value)
  })
  onBeforeUnmount(() => observer?.disconnect())

  // Bring map box [x0, y0, x1, y1] into view: animated, with `pad` viewport px around it. If the whole box is
  // already visible the view doesn't move, so clicking around the board doesn't jerk the map. `zoom` fits the
  // box even when it's visible, zooming in up to `zoom` times the fitted scale.
  let frame
  const showBox = ([x0, y0, x1, y1], { pad = 60, zoom = 0 } = {}) => {
    const { width, height } = rect()
    const sx0 = view.x + x0 * view.scale, sy0 = view.y + y0 * view.scale
    const sx1 = view.x + x1 * view.scale, sy1 = view.y + y1 * view.scale
    if (!zoom && sx0 >= 0 && sy0 >= 0 && sx1 <= width && sy1 <= height) return
    const fits = Math.min((width - 2 * pad) / (x1 - x0), (height - 2 * pad) / (y1 - y0))
    const scale = clamp(zoom ? Math.min(fits, fitScale * zoom) : Math.min(view.scale, fits))
    const to = { scale, x: width / 2 - ((x0 + x1) / 2) * scale, y: height / 2 - ((y0 + y1) / 2) * scale }
    const from = { ...view }
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    const start = performance.now(), ms = reduce ? 0 : 350
    cancelAnimationFrame(frame)
    const step = (now) => {
      const t = ms ? Math.min(1, (now - start) / ms) : 1
      const e = 1 - (1 - t) ** 3
      for (const k of ['x', 'y', 'scale']) view[k] = from[k] + (to[k] - from[k]) * e
      if (t < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
  }

  // Call fit() again once getSize() first returns a size
  return { view, fit, zoomAt, centerOn, showBox }
}
