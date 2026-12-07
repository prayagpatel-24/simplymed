import { useI18n } from '../i18n/index.jsx'
import { usePersistentState } from '../usePersistentState.js'
import SpeakButton from './SpeakButton.jsx'

// Ticks are remembered on this device only, keyed by the checklist's contents.
function keyFor(items) {
  let hash = 0
  for (const ch of items.join('|')) hash = (hash * 31 + ch.charCodeAt(0)) | 0
  return `simplymed-checklist-${hash}`
}

export default function Checklist({ items }) {
  const { t } = useI18n()
  const [done, setDone] = usePersistentState(keyFor(items), [])
  const toggle = (i) => setDone((d) => (d.includes(i) ? d.filter((x) => x !== i) : [...d, i]))
  const count = items.filter((_, i) => done.includes(i)).length

  return (
    <section className="card" aria-labelledby="h-checklist">
      <SpeakButton />
      <h2 id="h-checklist">{t('checklist.title')}</h2>
      <div className="progress" aria-hidden="true">
        <div className="progress-bar" style={{ width: `${(count / items.length) * 100}%` }} />
      </div>
      <p className="hint" aria-live="polite">
        {t('checklist.done', { done: count, total: items.length })}
      </p>
      <ul className="checklist">
        {items.map((item, i) => (
          <li key={i}>
            <label className="checkbox">
              <input type="checkbox" checked={done.includes(i)} onChange={() => toggle(i)} />
              <span>{item}</span>
            </label>
          </li>
        ))}
      </ul>
    </section>
  )
}
