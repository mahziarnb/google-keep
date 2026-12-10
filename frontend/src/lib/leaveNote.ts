// Archive, unarchive and trash from a card outside the board (label view,
// search, archive; P7-T06, FR-030, FR-031). The page's `act` runs the
// request and loads its list again; this file only adds the toasts. Only
// the archive toast has an action, «برگرداندن» (ADR-012); trash has none,
// because the trash page restores.
import { setArchived, trashNote, type Note } from './notes'

export interface LeaveToast {
  message: string
  action?: { label: string; run: () => Promise<void> }
}

type Act = (note: Note, action: () => Promise<unknown>) => Promise<string | null>

export function leaveActions(act: Act, show: (toast: LeaveToast) => void, showError: (code: string | null) => void) {
  /** Archive an active note, or take an archived one out (FR-030). */
  async function archive(note: Note): Promise<void> {
    const archiving = note.status !== 'ARCHIVED'
    let updated: Note | null = null
    const code = await act(note, async () => {
      updated = await setArchived(note, archiving)
    })
    if (code) return showError(code)
    if (!archiving || updated === null) return show({ message: 'یادداشت از آرشیو خارج شد' })
    const archived: Note = updated
    show({
      message: 'یادداشت آرشیو شد',
      action: {
        label: 'برگرداندن',
        run: async () => showError(await act(archived, () => setArchived(archived, false))),
      },
    })
  }

  /** Move to the trash (FR-031). */
  async function trash(note: Note): Promise<void> {
    const code = await act(note, () => trashNote(note))
    if (code) return showError(code)
    show({ message: 'یادداشت به سطل زباله منتقل شد' })
  }

  return { archive, trash }
}
