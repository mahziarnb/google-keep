// The few SortableJS types the app uses (sortablejs ships no types;
// vuedraggable wraps it for the board, ADR-011; the checklist editor uses
// it directly).
declare module 'sortablejs' {
  class Sortable {
    el: HTMLElement
    captureAnimationState(): void
    destroy(): void
    static mount(plugin: Sortable.Plugin): void
    static create(el: HTMLElement, options: Sortable.Options): Sortable
  }
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace Sortable {
    type Plugin = { pluginName: string }
    interface SortableEvent {
      item: HTMLElement
      from: HTMLElement
      oldIndex?: number
      newIndex?: number
    }
    interface Options {
      handle?: string
      draggable?: string
      animation?: number
      ghostClass?: string
      forceFallback?: boolean
      onEnd?: (event: SortableEvent) => void
    }
  }
  export default Sortable
}
