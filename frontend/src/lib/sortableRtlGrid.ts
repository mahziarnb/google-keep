// SortableJS plugin: reordering that works in a right-to-left card grid.
//
// Why: SortableJS decides "the pointer is past the last card" and "before
// the first card" by comparing the pointer with the left and right edges of
// those cards, as if every grid ran left to right. In our RTL grid that
// test is true over most cards of the first and last rows, so a dragged
// card jumped to the start or the end of the section. This plugin replaces
// the whole "where does the card go" step, with a rule that does not depend
// on the writing direction:
//
//   - only a card under the pointer counts (gaps and the section edge do
//     nothing, so the card never jumps);
//   - the pointer must be inside the middle part of that card, so cards of
//     different heights do not flicker back and forth after a swap;
//   - the dragged card takes that card's place: it goes after it when it
//     came from earlier in the list, before it when it came from later.
//
// Enabled per list with the option `rtlGrid: true`.
import Sortable from 'sortablejs'

/** Share of a card's width and height, at each edge, that does not swap. */
const EDGE = 0.15

interface DragOverArgs {
  sortable: Sortable
  target: HTMLElement | null
  dragEl: HTMLElement
  originalEvent: { clientX: number; clientY: number }
  completed: (insertion: boolean) => void
  changed: () => void
  cancel: () => void
  onMove: (target: HTMLElement, after: boolean) => boolean | -1 | 1 | void
}

/** Where `dragEl` should go when the pointer is at (x, y) over `target`. */
export function placement(
  children: Element[],
  dragEl: Element,
  target: Element,
  rect: { left: number; right: number; top: number; bottom: number },
  x: number,
  y: number,
): 'before' | 'after' | null {
  const from = children.indexOf(dragEl)
  const to = children.indexOf(target)
  if (from < 0 || to < 0 || from === to) return null
  const w = rect.right - rect.left
  const h = rect.bottom - rect.top
  const inside =
    x > rect.left + w * EDGE && x < rect.right - w * EDGE && y > rect.top + h * EDGE && y < rect.bottom - h * EDGE
  if (!inside) return null
  return from < to ? 'after' : 'before'
}

function RtlGrid(this: { sortable: Sortable }) {}

RtlGrid.prototype = {
  dragOverValid(this: { sortable: Sortable }, args: DragOverArgs): void {
    const { target, dragEl, originalEvent, completed, changed, cancel, onMove } = args
    const el = this.sortable.el
    let insertion = false
    if (target && target !== el && target.parentNode === el && !(target as { animated?: boolean }).animated) {
      const where = placement(
        Array.from(el.children),
        dragEl,
        target,
        target.getBoundingClientRect(),
        originalEvent.clientX,
        originalEvent.clientY,
      )
      if (where && onMove(target, where === 'after') !== false) {
        this.sortable.captureAnimationState()
        el.insertBefore(dragEl, where === 'after' ? target.nextSibling : target)
        changed()
        insertion = true
      }
    }
    completed(insertion)
    // Last, so SortableJS skips its own (left-to-right) placement. It must
    // come after completed(): that fires another plugin event, which clears
    // an earlier cancel.
    cancel()
  },
}

Object.assign(RtlGrid, { pluginName: 'rtlGrid' })

let mounted = false

/** Register the plugin once; lists turn it on with `rtlGrid: true`. */
export function mountRtlGrid(): void {
  if (mounted) return
  Sortable.mount(RtlGrid as unknown as Sortable.Plugin)
  mounted = true
}
