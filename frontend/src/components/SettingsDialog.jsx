import { useEffect, useRef, useState } from 'react'
import Icon from './Icon.jsx'
import TextSizeControl from './TextSizeControl.jsx'
import { LanguageSelect, useI18n } from '../i18n/index.jsx'
import { useCareStore } from '../store.jsx'
import { href } from '../useRoute.js'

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
  const { t } = useI18n()
  const { signedIn, medicines, events, clearAll } = useCareStore()
  const [cleared, setCleared] = useState(false)

  function handleClear() {
    if (!window.confirm(t('settings.deleteConfirm'))) return
    clearAll()
    setCleared(true)
  }

  return (
    <>
      <section className="modal-section" aria-labelledby="h-display">
        <h3 id="h-display">{t('settings.reading')}</h3>
        <TextSizeControl value={textScale} onChange={onTextScaleChange} />
        <p className="hint">
          {t('settings.textHint')} {signedIn ? t('settings.savedAccount') : t('settings.savedDevice')}
        </p>
        <p className="sample-text" aria-hidden="true">
          {t('settings.example')}
        </p>
      </section>

      <section className="modal-section" aria-labelledby="h-defaults">
        <h3 id="h-defaults">{t('lang.label')}</h3>
        <div className="field-row wide">
          <LanguageSelect id="default-language" label={t('settings.languageLabel')} />
        </div>
        <p className="hint">{t('settings.languageHint')}</p>
        <p className="hint">{t('lang.testNote')}</p>
      </section>

      <section className="modal-section" aria-labelledby="h-data">
        <h3 id="h-data">{t('settings.data')}</h3>
        {signedIn ? (
          <p>{t('settings.dataAccount')}</p>
        ) : (
          <p>
            {t('settings.dataGuest')} <a href={href('/account')}>{t('settings.signInLink')}</a>{' '}
            {t('settings.dataGuestRest')}
          </p>
        )}
        <p>{t('settings.counts', { meds: medicines.length, events: events.length })}</p>
        <button
          type="button"
          className="btn btn-danger"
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
