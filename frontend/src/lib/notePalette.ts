// The 12 note colors (SRS names, ADR-012 codes). Keys match the values the
// API stores; each maps to a Tailwind class defined in styles/main.css.
export const NOTE_COLORS = [
  'DEFAULT',
  'CORAL',
  'PEACH',
  'SAND',
  'MINT',
  'SAGE',
  'FOG',
  'STORM',
  'DUSK',
  'BLOSSOM',
  'CLAY',
  'CHALK',
] as const

export type NoteColor = (typeof NOTE_COLORS)[number]

// Full class names, written out so Tailwind finds them when scanning sources.
export const NOTE_COLOR_BG_CLASS: Record<NoteColor, string> = {
  DEFAULT: 'bg-note-default',
  CORAL: 'bg-note-coral',
  PEACH: 'bg-note-peach',
  SAND: 'bg-note-sand',
  MINT: 'bg-note-mint',
  SAGE: 'bg-note-sage',
  FOG: 'bg-note-fog',
  STORM: 'bg-note-storm',
  DUSK: 'bg-note-dusk',
  BLOSSOM: 'bg-note-blossom',
  CLAY: 'bg-note-clay',
  CHALK: 'bg-note-chalk',
}

/** Persian names of the palette colours (MCardMenu mockup), for screen readers and tooltips. */
export const NOTE_COLOR_NAMES: Record<NoteColor, string> = {
  DEFAULT: 'پیش‌فرض',
  CORAL: 'مرجانی',
  PEACH: 'هلویی',
  SAND: 'شنی',
  MINT: 'نعنایی',
  SAGE: 'مریم‌گلی',
  FOG: 'مه',
  STORM: 'طوفانی',
  DUSK: 'غروب',
  BLOSSOM: 'شکوفه',
  CLAY: 'رسی',
  CHALK: 'گچی',
}
