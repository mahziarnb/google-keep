// TipTap set-up for note bodies (FR-018, FR-019, ADR-011, A-31).
//
// The editor can only produce what the server keeps: b, i, u, h1, h2 and p,
// with no attributes (A-31). Every extension that would add something else
// is left out: no lists, links, code, hard breaks (each new line is a
// paragraph). Bold and Italic print <b> and <i> instead of TipTap's
// default <strong> and <em>.
//
// Keyboard: only Ctrl+Z (undo) and Ctrl+Y (redo) (ADR-011). The usual
// shortcuts of the formatting extensions (Ctrl+B, Ctrl+Alt+1, ...) and the
// Markdown-like typing rules ("**bold**", "# heading") are switched off;
// formatting comes from the toolbar only.
//
// The 20,000-character limit is checked by the server (FR-015); the editor
// shows its CONTENT_TOO_LONG error like any other failed save.
import type { AnyExtension } from '@tiptap/core'
import Bold from '@tiptap/extension-bold'
import Document from '@tiptap/extension-document'
import Heading from '@tiptap/extension-heading'
import Italic from '@tiptap/extension-italic'
import Paragraph from '@tiptap/extension-paragraph'
import Text from '@tiptap/extension-text'
import Underline from '@tiptap/extension-underline'
import { Placeholder, UndoRedo } from '@tiptap/extensions'

const noShortcuts = {
  addKeyboardShortcuts: () => ({}),
  addInputRules: () => [],
  addPasteRules: () => [],
}

export function noteExtensions(placeholder: string): AnyExtension[] {
  return [
    Document,
    Paragraph.extend({ ...noShortcuts }),
    Text,
    Bold.extend({ ...noShortcuts, renderHTML: () => ['b', 0] }),
    Italic.extend({ ...noShortcuts, renderHTML: () => ['i', 0] }),
    Underline.extend({ ...noShortcuts, renderHTML: () => ['u', 0] }),
    Heading.extend({ ...noShortcuts }).configure({ levels: [1, 2] }),
    UndoRedo.extend({
      addKeyboardShortcuts() {
        return {
          'Mod-z': () => this.editor.commands.undo(),
          'Mod-y': () => this.editor.commands.redo(),
        }
      },
    }),
    Placeholder.configure({ placeholder }),
  ]
}
