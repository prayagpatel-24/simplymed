import { useEffect, useId, useRef } from 'react'
import Icon from './Icon.jsx'
import { getLocale, useI18n } from '../i18n/index.jsx'
import { usePrefs } from '../prefs.jsx'
import { readableText, speak, stopSpeaking, useSpeakingId, useVoice } from '../speech.js'

// "Read aloud" for one part of the care plan. Shown only when Read aloud is on in Settings
// and this device has a voice for the language. It reads the section it sits in.
export default function SpeakButton() {
  const { t, language } = useI18n()
  const { prefs } = usePrefs()
  const locale = getLocale()
  const voice = useVoice(locale)
  const speakingId = useSpeakingId()
  const id = useId()
  const ref = useRef(null)
  const active = speakingId === id

  // Stop reading when this part leaves the screen, or the language or setting changes.
  const activeRef = useRef(active)
  activeRef.current = active
  useEffect(() => () => activeRef.current && stopSpeaking(), [language, prefs.readAloud])

  if (!prefs.readAloud || !voice) return null

  return (
    <button
      ref={ref}
      type="button"
      className="btn btn-ghost btn-small speak-btn no-print"
      onClick={() => (active ? stopSpeaking() : speak(id, readableText(ref.current.closest('section')), voice, locale))}
    >
      <Icon name={active ? 'stop' : 'speaker'} size={16} />
      {active ? t('speak.stop') : t('settings.readAloud')}
    </button>
  )
}
