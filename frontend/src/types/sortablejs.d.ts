// The few SortableJS types the board uses (sortablejs ships no types;
// vuedraggable wraps it, ADR-011).
declare module 'sortablejs' {
  class Sortable {
    el: HTMLElement
    captureAnimationState(): void
    static mount(plugin: Sortable.Plugin): void
  }
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace Sortable {
    type Plugin = { pluginName: string }
  }
  export default Sortable
}
