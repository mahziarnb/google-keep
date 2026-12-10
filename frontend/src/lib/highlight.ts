// Search highlighting (FR-029, Search mockup). The match follows the
// server's rule (BR-022, design document 2.5): Arabic ي/ك count as Persian
// ی/ک and English letters ignore case. Both changes keep the text's length,
// so a position in the normalized text is the same position in the original;
// the original text is what gets shown (search never changes the content).

/** The same normalization as the database function normalize_persian_search. */
export function normalizeForSearch(text: string): string {
  return text.replace(/ي/g, 'ی').replace(/ك/g, 'ک').replace(/[A-Z]/g, (c) => c.toLowerCase())
}

export interface Segment {
  text: string
  hit: boolean
}

/** Split `text` into plain and matching parts; one plain part when nothing matches. */
export function splitHighlight(text: string, query: string): Segment[] {
  const needle = normalizeForSearch(query.trim())
  if (!needle || !text) return text ? [{ text, hit: false }] : []
  const haystack = normalizeForSearch(text)
  const parts: Segment[] = []
  let from = 0
  for (let at = haystack.indexOf(needle); at !== -1; at = haystack.indexOf(needle, at + needle.length)) {
    if (at > from) parts.push({ text: text.slice(from, at), hit: false })
    parts.push({ text: text.slice(at, at + needle.length), hit: true })
    from = at + needle.length
  }
  if (from < text.length) parts.push({ text: text.slice(from), hit: false })
  return parts
}
