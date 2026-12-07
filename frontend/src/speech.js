import { useEffect, useState } from 'react'

// "Read aloud" uses the browser's built-in speech. Only voices that run on the device itself
// (localService) are used, so the words are never sent to a speech service on the internet.
// If the device has no such voice for the chosen language, Read aloud is not offered.

const supported = () => typeof window !== 'undefined' && 'speechSynthesis' in window

export function findVoice(locale) {
  if (!supported()) return null
  const want = locale.toLowerCase().split('-u-')[0] // "ar-u-nu-latn" -> "ar"
  const base = want.split('-')[0]
  const voices = window.speechSynthesis.getVoices().filter((v) => v.localService)
  const lang = (v) => v.lang.toLowerCase().replace('_', '-')
  return (
    voices.find((v) => lang(v) === want) ??
    voices.find((v) => lang(v).split('-')[0] === base) ??
    // Tagalog voices are often labeled Filipino.
    (base === 'fil' || base === 'tl' ? voices.find((v) => ['fil', 'tl'].includes(lang(v).split('-')[0])) : null) ??
    null
  )
}

// The voice for a language, updated when the browser finishes loading its voices.
export function useVoice(locale) {
  const [voice, setVoice] = useState(() => findVoice(locale))
  useEffect(() => {
    if (!supported()) return
    const update = () => setVoice(findVoice(locale))
    update()
    window.speechSynthesis.addEventListener('voiceschanged', update)
    return () => window.speechSynthesis.removeEventListener('voiceschanged', update)
  }, [locale])
  return voice
}

// One thing reads at a time. Buttons listen for this event to show "Stop" or "Read aloud".
const EVENT = 'simplymed-speech'
let speakingId = null

function announce(id) {
  speakingId = id
  window.dispatchEvent(new CustomEvent(EVENT, { detail: id }))
}

export function useSpeakingId() {
  const [id, setId] = useState(speakingId)
  useEffect(() => {
    const on = (e) => setId(e.detail)
    window.addEventListener(EVENT, on)
    return () => window.removeEventListener(EVENT, on)
  }, [])
  return id
}

export function speak(id, text, voice, locale) {
  stopSpeaking()
  const u = new SpeechSynthesisUtterance(text)
  u.voice = voice
  u.lang = voice?.lang ?? locale
  u.rate = 0.9 // A little slower than normal is easier to follow.
  u.onend = u.onerror = () => {
    if (speakingId === id) announce(null)
  }
  announce(id)
  window.speechSynthesis.speak(u)
}

export function stopSpeaking() {
  if (supported()) window.speechSynthesis.cancel()
  if (speakingId !== null) announce(null)
}

// The words of one part of the page, in reading order, without button labels.
// Each block (heading, paragraph, list item, table cell) ends with a pause.
export function readableText(root) {
  const parts = []
  const walk = (node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      parts.push(node.textContent)
      return
    }
    if (node.nodeType !== Node.ELEMENT_NODE) return
    if (node.matches('button, .no-speak, [aria-hidden="true"], input, select, textarea')) return
    const block = !['inline', 'inline-block', 'contents'].includes(getComputedStyle(node).display)
    if (block) parts.push('\n')
    node.childNodes.forEach(walk)
    if (block) parts.push('\n')
  }
  walk(root)
  return parts
    .join('')
    .split('\n')
    .map((line) => line.replace(/\s+/g, ' ').trim())
    .filter(Boolean)
    .map((line) => (/[.!?:;。！？]$/.test(line) ? line : `${line}.`))
    .join(' ')
}
