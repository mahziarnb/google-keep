// Card placement while dragging (FR-021, ADR-012): independent of RTL.
import { describe, expect, it } from 'vitest'

import { placement } from '../sortableRtlGrid'

const cards = ['a', 'b', 'c', 'd'].map((id) => Object.assign(document.createElement('article'), { id }))
const [a, b, c, d] = cards as [HTMLElement, HTMLElement, HTMLElement, HTMLElement]
const rect = { left: 100, right: 300, top: 100, bottom: 200 }

describe('drag placement', () => {
  it('test_fr021_card_dragged_forward_goes_after_target', () => {
    expect(placement(cards, a, c, rect, 200, 150)).toBe('after')
  })

  it('test_fr021_card_dragged_backward_goes_before_target', () => {
    expect(placement(cards, d, b, rect, 200, 150)).toBe('before')
  })

  it('test_fr021_card_edges_and_itself_do_not_move', () => {
    expect(placement(cards, a, c, rect, 105, 150)).toBeNull() // near the left edge
    expect(placement(cards, a, c, rect, 295, 150)).toBeNull() // near the right edge
    expect(placement(cards, a, c, rect, 200, 195)).toBeNull() // near the bottom
    expect(placement(cards, a, a, rect, 200, 150)).toBeNull()
  })
})
