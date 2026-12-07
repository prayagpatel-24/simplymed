import { useEffect, useRef, useState } from 'react'
import Icon from './Icon.jsx'
import TextSizeControl from './TextSizeControl.jsx'
import { LanguageSelect, getLocale, useI18n } from '../i18n/index.jsx'
import { usePrefs } from '../prefs.jsx'
import { useVoice } from '../speech.js'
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

  // Four short rows. The text size buttons show their own size, and each choice changes the
  // page right away, so no extra explanation is needed.
  return (
    <>
      <section className="setting-row">
        <TextSizeControl value={textScale} onChange={onTextScaleChange} />
      </section>

      <section className="setting-row setting-pair">
        <LanguageSelect
          id="default-language"
          label={t('lang.label')}
          hint={language !== 'en' ? t('lang.testNote') : undefined}
        />
        <TimeFormat />
      </section>

      <EasierToUse />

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

// 12- or 24-hour time. The buttons show the same time both ways, so they need no translating.
function TimeFormat() {
  const { t } = useI18n()
  const { prefs, setPref } = usePrefs()
  const locale = getLocale()
  const usual = new Intl.DateTimeFormat(locale, { hour: 'numeric' }).resolvedOptions().hour12 ?? true
  const chosen = prefs.hour12 ?? usual
  const sample = (hour12) => new Date(2000, 0, 1, 20, 0).toLocaleTimeString(locale, { hour: 'numeric', minute: '2-digit', hour12 })

  return (
    <div role="group" aria-labelledby="time-label">
      <p id="time-label" className="field-label">
        {t('settings.time')}
      </p>
      <div className="text-size-buttons">
        {[true, false].map((hour12) => (
          <button
            key={String(hour12)}
            type="button"
            className="text-size-btn"
            aria-pressed={chosen === hour12}
            onClick={() => setPref('hour12', hour12)}
          >
            {sample(hour12)}
          </button>
        ))}
      </div>
    </div>
  )
}

const SWITCHES = [
  ['readAloud', 'settings.readAloud'],
  ['highContrast', 'settings.contrast'],
  ['wideSpacing', 'settings.spacing'],
  ['bigButtons', 'settings.bigButtons'],
  ['underlineLinks', 'settings.underline'],
  ['lessMotion', 'settings.motion'],
]

// On/off switches, two columns on wider screens. Each one changes the page right away.
function EasierToUse() {
  const { t } = useI18n()
  const { prefs, setPref } = usePrefs()
  const voice = useVoice(getLocale())

  return (
    <section className="setting-row" aria-labelledby="h-easier">
      <p id="h-easier" className="field-label">
        {t('settings.easier')}
      </p>
      <div className="switch-grid">
        {SWITCHES.map(([name, label]) => (
          <label key={name} className="switch">
            <input type="checkbox" role="switch" checked={prefs[name]} onChange={(e) => setPref(name, e.target.checked)} />
            <span>{t(label)}</span>
          </label>
        ))}
      </div>
      {prefs.readAloud && (
        <p className="hint switch-note" role="status">
          {voice ? t('settings.readAloudHint') : t('settings.noVoice')}
        </p>
      )}
    </section>
  )
}
