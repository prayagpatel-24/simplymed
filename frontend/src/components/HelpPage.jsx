import { useEffect, useRef, useState } from 'react'
import Icon from './Icon.jsx'
import PageHeader from './PageHeader.jsx'
import { askHelper } from '../api.js'
import { fillLabels, useI18n } from '../i18n/index.jsx'
import { href } from '../useRoute.js'

// "- one\n- two" -> ["one", "two"]. Anything else stays one paragraph.
function bullets(text) {
  const lines = text.split('\n').map((l) => l.trim()).filter(Boolean)
  const items = lines.filter((l) => /^[-*•]\s+/.test(l)).map((l) => l.replace(/^[-*•]\s+/, ''))
  return items.length === lines.length ? items : null
}

export default function HelpPage({ carePlan }) {
  const { t } = useI18n()
  const fill = (text) => fillLabels(t, text)
  return (
    <div className="page">
      <PageHeader path="/help" />

      {/* The helper comes first: asking a question is the quickest way to get unstuck. */}
      <Chat carePlan={carePlan} />

      <section aria-labelledby="h-howto">
        <h2 id="h-howto" className="section-title">
          {t('help.howTo')}
        </h2>
        {t('help.topics').map((topic) => (
          <details key={topic.title} className="card accordion">
            <summary>{topic.title}</summary>
            <ol className="steps">
              {topic.steps.map((s) => (
                <li key={s}>{fill(s)}</li>
              ))}
            </ol>
          </details>
        ))}
      </section>

      <section className="card" aria-labelledby="h-problems">
        <h2 id="h-problems">{t('help.problemsTitle')}</h2>
        <dl className="problems">
          {t('help.problems').map(([problem, fix]) => (
            <div key={problem}>
              <dt>{fill(problem)}</dt>
              <dd>{fill(fix)}</dd>
            </div>
          ))}
        </dl>
        <p>
          {t('help.stuck')} <a href={href('/feedback')}>{t('help.stuckLink')}</a> {t('help.stuckRest')}
        </p>
      </section>
    </div>
  )
}

function Chat({ carePlan }) {
  const { t, language } = useI18n()
  // The greeting is shown on screen only (in the current language); the AI gets the real conversation.
  const [messages, setMessages] = useState([])
  const shown = [{ role: 'assistant', content: t('chat.welcome') }, ...messages]
  const [draft, setDraft] = useState('')
  const [includePlan, setIncludePlan] = useState(Boolean(carePlan))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const logRef = useRef(null)

  useEffect(() => {
    if (messages.length) logRef.current?.lastElementChild?.scrollIntoView({ block: 'nearest' })
  }, [messages])

  async function handleSend(e) {
    e.preventDefault()
    const question = draft.trim()
    if (!question || busy) return
    const next = [...messages, { role: 'user', content: question }]
    setMessages(next)
    setDraft('')
    setBusy(true)
    setError('')
    try {
      const { reply } = await askHelper({
        messages: next.slice(-12),
        plan: includePlan ? carePlan : null,
        language,
      })
      setMessages((all) => [...all, { role: 'assistant', content: reply }])
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="card chat tint-lavender-soft" aria-labelledby="h-chat">
      <h2 id="h-chat">
        <Icon name="chat" /> {t('chat.title')}
      </h2>
      <p className="notice small">
        <strong>{t('chat.noticeStrong')}</strong> {t('chat.notice')}
      </p>

      <ol className="chat-log" ref={logRef} aria-live="polite" aria-label={t('chat.log')}>
        {shown.map((m, i) => {
          const items = m.role === 'assistant' ? bullets(m.content) : null
          return (
            <li key={i} className={`bubble bubble-${m.role}`}>
              <span className="bubble-who">{m.role === 'user' ? t('chat.you') : t('chat.helper')}</span>
              {items ? (
                <ul>
                  {items.map((item, k) => (
                    <li key={k}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p>{m.content}</p>
              )}
            </li>
          )
        })}
        {busy && (
          <li className="bubble bubble-assistant">
            <span className="bubble-who">{t('chat.helper')}</span>
            <p>{t('chat.thinking')}</p>
          </li>
        )}
      </ol>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      <form onSubmit={handleSend} className="chat-form">
        <label htmlFor="chat-input" className="field-label">
          {t('chat.question')}
        </label>
        <textarea
          id="chat-input"
          rows={2}
          maxLength={2000}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) handleSend(e)
          }}
          placeholder={t('chat.placeholder')}
        />
        {carePlan && (
          <label className="checkbox">
            <input type="checkbox" checked={includePlan} onChange={(e) => setIncludePlan(e.target.checked)} />
            {t('chat.includePlan')}
          </label>
        )}
        <button type="submit" className="btn btn-primary" disabled={!draft.trim() || busy}>
          {t('chat.send')}
        </button>
      </form>
    </section>
  )
}
