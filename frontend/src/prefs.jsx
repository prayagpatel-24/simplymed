import { createContext, useContext, useEffect } from 'react'
import { usePersistentState } from './usePersistentState.js'

// "Easier to use" choices from Settings, plus 12- or 24-hour time.
// Display preferences only, remembered on this device (like the language). Nothing is sent
// to a server. Each switch puts a class on <html>; styles.css does the rest.

const DEFAULTS = {
  readAloud: false,
  highContrast: false,
  wideSpacing: false,
  lessMotion: false,
  bigButtons: false,
  underlineLinks: false,
  hour12: null, // null: follow the language (8:00 PM in English, 20:00 in French)
}

// Switch name -> class on <html>.
const CLASSES = {
  highContrast: 'pref-contrast',
  wideSpacing: 'pref-spacing',
  lessMotion: 'pref-motion',
  bigButtons: 'pref-big',
  underlineLinks: 'pref-underline',
}

// formatTime() in calendar.js is a plain function, so it reads the time choice from here.
let currentHour12 = null
export const getHour12 = () => currentHour12

const PrefsContext = createContext(null)

export function PrefsProvider({ children }) {
  const [saved, setSaved] = usePersistentState('simplymed-prefs', DEFAULTS)
  const prefs = { ...DEFAULTS, ...saved }
  currentHour12 = prefs.hour12

  useEffect(() => {
    const root = document.documentElement
    for (const [name, cls] of Object.entries(CLASSES)) root.classList.toggle(cls, Boolean(prefs[name]))
  })

  const setPref = (name, value) => setSaved((old) => ({ ...DEFAULTS, ...old, [name]: value }))

  return <PrefsContext.Provider value={{ prefs, setPref }}>{children}</PrefsContext.Provider>
}

export function usePrefs() {
  return useContext(PrefsContext)
}
