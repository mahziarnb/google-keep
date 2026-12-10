// Rendering note HTML (NFR-006). The server already keeps only b, i, u, h1,
// h2 and p without attributes (P5-T03, A-31); the client checks again before
// anything goes into v-html: it rebuilds the HTML from the text of a parsed
// copy, keeping only those six tags and nothing else. In search results the
// matching text is wrapped in <mark> (FR-029); that tag is added here, after
// escaping, so it never comes from the note itself.
import { splitHighlight } from './highlight'

const ALLOWED = new Set(['B', 'I', 'U', 'H1', 'H2', 'P'])

function escapeText(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

function textHtml(text: string, highlight: string): string {
  if (!highlight) return escapeText(text)
  return splitHighlight(text, highlight)
    .map((part) => (part.hit ? `<mark>${escapeText(part.text)}</mark>` : escapeText(part.text)))
    .join('')
}

function rebuild(node: Node, highlight: string): string {
  if (node.nodeType === Node.TEXT_NODE) return textHtml(node.textContent ?? '', highlight)
  if (node.nodeType !== Node.ELEMENT_NODE) return ''
  const el = node as Element
  if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE') return ''
  const inner = Array.from(el.childNodes)
    .map((child) => rebuild(child, highlight))
    .join('')
  if (!ALLOWED.has(el.tagName)) return inner
  const tag = el.tagName.toLowerCase()
  return `<${tag}>${inner}</${tag}>`
}

/**
 * Safe HTML for v-html: the six allowed tags, no attributes, text escaped.
 * With `highlight`, matches of that search text are wrapped in <mark>.
 */
export function safeNoteHtml(html: string | null, highlight = ''): string {
  if (!html) return ''
  // DOMParser builds an inert document: no scripts run, nothing loads.
  const doc = new DOMParser().parseFromString(html, 'text/html')
  return Array.from(doc.body.childNodes)
    .map((node) => rebuild(node, highlight))
    .join('')
}
