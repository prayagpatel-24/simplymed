import { useEffect, useRef, useState } from 'react'
import Icon from './Icon.jsx'
import TextSizeControl from './TextSizeControl.jsx'
import { LanguageSelect, useI18n } from '../i18n/index.jsx'
import { useCareStore } from '../store.jsx'

// Settings open in a pop-up over the page you are on, with the page blurred behind it.
// A native <dialog> keeps keyboard focus inside it, closes with Esc, and gives focus
// back to the Settings button when it closes.
export default function SettingsDialog({ open, onClose, textScale, onTextScaleChange }) {
  const { t } = useI18n()
  const ref = useRef(null)

  useEffect(() => {
    const dialog = ref.current
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  function handleClick(e) {
    // A click on the blurred page around the box closes it (the box itself has no padding,
    // so only the backdrop counts as the dialog). So does following a link inside it.
    if (e.target === e.currentTarget || e.target.closest('a')) onClose()
  }

  return (
    <dialog ref={ref} className="modal" aria-labelledby="settings-title" onClose={onClose} onClick={handleClick}>
      {open && (
        <div className="modal-inner tint-rose">
          <header className="modal-header">
            <span className="page-icon" aria-hidden="true">
              <Icon name="settings" size={24} />
            </span>
            <h2 id="settings-title">{t('title./settings')}</h2>
            <button type="button" className="btn btn-ghost btn-small modal-close" onClick={onClose}>
              {t('close')}
            </button>
          </header>
          <SettingsSections textScale={textScale} onTextScaleChange={onTextScaleChange} />
        </div>
      )}
    </dialog>
  )
}

function SettingsSections({ textScale, onTextScaleChange }) {
  const { t, language } = useI18n()
  const { signedIn, medicines, events, clearAll } = useCareStore()
  const [cleared, setCleared] = useState(false)

  function handleClear() {
    if (!window.confirm(t('settings.deleteConfirm'))) return
    clearAll()
    setCleared(true)
  }

  // Three short rows. The text size buttons show their own size, and the page changes
  // right away, so no extra explanation is needed.
  return (
    <>
      <section className="setting-row">
        <TextSizeControl value={textScale} onChange={onTextScaleChange} />
      </section>

      <section className="setting-row">
        <LanguageSelect
          id="default-language"
          label={t('lang.label')}
          hint={language !== 'en' ? t('lang.testNote') : undefined}
        />
      </section>

      <section className="setting-row" aria-labelledby="h-data">
        <p id="h-data" className="field-label">
          {t('settings.data')}
        </p>
        <p className="hint">
          {t('settings.counts', { meds: medicines.length, events: events.length })}
          {!signedIn && ` ${t('status.guest')}`}
        </p>
        <button
          type="button"
          className="btn btn-danger btn-small"
          onClick={handleClear}
          disabled={medicines.length === 0 && events.length === 0}
        >
          {t('settings.delete')}
        </button>
        {cleared && (
          <p className="note" role="status">
            {t('settings.deleted')}
          </p>
        )}
      </section>
    </>
  )
}
