// Search helpers (P7-T05): FR-029, BR-022, NFR-006.
import { describe, expect, it } from 'vitest'

import { normalizeForSearch, splitHighlight } from '../highlight'
import { safeNoteHtml } from '../richText'
import { filtersFromQuery, queryFromFilters, toggleValue } from '../search'

describe('search highlighting (FR-029)', () => {
  it('test_fr029_highlight_matches_partially_and_ignores_case', () => {
    expect(splitHighlight('Vue و vue', 'VU')).toEqual([
      { text: 'Vu', hit: true },
      { text: 'e و ', hit: false },
      { text: 'vu', hit: true },
      { text: 'e', hit: false },
    ])
  })

  it('test_br022_highlight_treats_arabic_yeh_and_kaf_as_persian', () => {
    expect(normalizeForSearch('كتاب علي')).toBe('کتاب علی')
    // The original letters are shown, only the match is found.
    expect(splitHighlight('كتاب', 'کتا')).toEqual([
      { text: 'كتا', hit: true },
      { text: 'ب', hit: false },
    ])
  })

  it('test_fr029_highlight_without_query_or_match_is_plain', () => {
    expect(splitHighlight('پروژه', '  ')).toEqual([{ text: 'پروژه', hit: false }])
    expect(splitHighlight('پروژه', 'خرید')).toEqual([{ text: 'پروژه', hit: false }])
    expect(splitHighlight('', 'x')).toEqual([])
  })

  it('test_nfr006_highlighted_html_stays_escaped', () => {
    const html = safeNoteHtml('<p>ایده <b>پروژه</b> &lt;mark&gt;</p><img src=x onerror=alert(1)>', 'پروژه')
    expect(html).toBe('<p>ایده <b><mark>پروژه</mark></b> &lt;mark&gt;</p>')
    // A query that looks like HTML is text too.
    expect(safeNoteHtml('<p>a &lt;b&gt; c</p>', '<b>')).toBe('<p>a <mark>&lt;b&gt;</mark> c</p>')
  })
})

describe('search filters in the address (FR-029)', () => {
  it('test_fr029_filters_round_trip_through_the_address', () => {
    const f = filtersFromQuery({
      q: 'پروژه',
      type: ['IMAGE', 'LINK', 'BOGUS'],
      label: 'l1',
      color: ['STORM', 'NOPE'],
    })
    expect(f).toEqual({ q: 'پروژه', types: ['LINK', 'IMAGE'], labels: ['l1'], colors: ['STORM'] })
    expect(queryFromFilters(f)).toEqual({ q: 'پروژه', type: ['LINK', 'IMAGE'], label: ['l1'], color: ['STORM'] })
    expect(queryFromFilters({ q: '  ', types: [], labels: [], colors: [] })).toEqual({})
  })

  it('toggles a value and keeps the reference order', () => {
    expect(toggleValue(['IMAGE'], 'LINK', ['LINK', 'CHECKLIST', 'IMAGE'])).toEqual(['LINK', 'IMAGE'])
    expect(toggleValue(['a', 'b'], 'a')).toEqual(['b'])
  })
})
