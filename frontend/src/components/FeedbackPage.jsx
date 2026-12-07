import { useRef, useState } from 'react'
import Icon from './Icon.jsx'
import PageHeader from './PageHeader.jsx'
import { useI18n } from '../i18n/index.jsx'
import { supabase } from '../supabase.js'
import { ROUTES } from '../useRoute.js'

// What is saved stays in English, whatever language the page is shown in, so the Admin
// page and the CSV download can be compared. Only the labels on screen are translated.
const EASE = [1, 2, 3, 4, 5]
const MADE_SENSE = ['yes', 'partly', 'no']
const ROLES = ['Patient', 'Family member or caregiver', 'Doctor, nurse, or pharmacist', 'Other']
const AGE_GROUPS = ['Under 18', '18 to 44', '45 to 64', '65 to 74', '75 or older']

const empty = { ease: null, madeSense: '', page: 'Whole app', role: '', ageGroup: '', comments: '' }

// One question first: how easy was it? After a rating, "Tell us more" opens below it.
// Everything else is optional, and "About you" starts folded away.
export default function FeedbackPage() {
  const { t } = useI18n()
  const [form, setForm] = useState(empty)
  const [status, setStatus] = useState('idle') // idle | sending | sent | error
  const [needRating, setNeedRating] = useState(false)
  const ratingRef = useRef(null)
  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }))
  const pick = (field, value) => setForm((f) => ({ ...f, [field]: value }))

  const pages = [
    { value: 'Whole app', label: t('fb.wholeApp') },
    ...ROUTES.filter((r) => r.path !== '/feedback' && !r.adminOnly && !r.hidden).map((r) => ({
      value: r.label,
      label: t(`nav.${r.path}`),
    })),
  ]

  async function handleSubmit(e) {
    e.preventDefault()
    if (!form.ease) {
      // The button stays green; it points to the rating instead of looking broken.
      setNeedRating(true)
      ratingRef.current?.querySelector('input')?.focus()
      return
    }
    setStatus('sending')
    const { error } = await supabase.from('feedback').insert({
      ease: form.ease,
      made_sense: form.madeSense || null,
      page: form.page,
      role: form.role || null,
      age_group: form.ageGroup || null,
      comments: form.comments.trim().slice(0, 2000) || null,
    })
    setStatus(error ? 'error' : 'sent')
    if (!error) {
      setForm(empty)
      setNeedRating(false)
    }
  }

  return (
    <div className="page">
      <PageHeader path="/feedback" />

      <div className="feedback">
        {!supabase && (
          <p className="notice" role="note">
            {t('fb.notConnected')}
          </p>
        )}

        {status === 'sent' ? (
          <div className="card feedback-thanks" role="status">
            <span className="ready-icon" aria-hidden="true">
              <Icon name="check" size={22} />
            </span>
            <div>
              <h2>{t('fb.thanksTitle')}</h2>
              <p>{t('fb.thanksBody')}</p>
              <button type="button" className="btn btn-ghost btn-small" onClick={() => setStatus('idle')}>
                {t('fb.more')}
              </button>
            </div>
          </div>
        ) : (
          <form className="card feedback-form" onSubmit={handleSubmit} aria-label={t('nav./feedback')} noValidate>
            <fieldset className="chip-group" ref={ratingRef}>
              <legend className="feedback-question">{t('fb.ease')}</legend>
              <div className="rate-chips">
                {EASE.map((value, i) => (
                  <label key={value} className="rate-chip">
                    <input
                      type="radio"
                      name="ease"
                      className="visually-hidden"
                      checked={form.ease === value}
                      onChange={() => {
                        pick('ease', value)
                        setNeedRating(false)
                      }}
                    />
                    <Icon name={`face${value}`} size={30} />
                    <span>{t('fb.easeLabels')[i]}</span>
                  </label>
                ))}
              </div>
            </fieldset>

            {form.ease && (
              <div className="feedback-more">
                <h2 className="feedback-more-title">{t('fb.tellMore')}</h2>

                <ChipGroup
                  name="made-sense"
                  legend={t('fb.madeSense')}
                  options={MADE_SENSE.map((value, i) => ({ value, label: t('fb.madeSenseLabels')[i] }))}
                  value={form.madeSense}
                  onChange={(v) => pick('madeSense', v)}
                />

                <ChipGroup
                  name="page"
                  legend={t('fb.page')}
                  options={pages}
                  value={form.page}
                  onChange={(v) => pick('page', v)}
                />

                <div className="form-field">
                  <label htmlFor="fb-comments" className="field-label">
                    {t('fb.comments')}
                  </label>
                  <textarea
                    id="fb-comments"
                    rows={4}
                    maxLength={2000}
                    value={form.comments}
                    onChange={set('comments')}
                    aria-describedby="fb-comments-hint"
                  />
                  <p id="fb-comments-hint" className="hint">
                    {t('fb.commentsHint')}
                  </p>
                </div>

                <details className="fold">
                  <summary>{t('fb.aboutYou')}</summary>
                  <div className="fold-body">
                    <div className="form-field">
                      <label htmlFor="fb-role" className="field-label">
                        {t('fb.role')}
                      </label>
                      <select id="fb-role" value={form.role} onChange={set('role')}>
                        <option value="">{t('fb.preferNot')}</option>
                        {ROLES.map((r, i) => (
                          <option key={r} value={r}>
                            {t('fb.roles')[i]}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="form-field">
                      <label htmlFor="fb-age" className="field-label">
                        {t('fb.ageGroup')}
                      </label>
                      <select id="fb-age" value={form.ageGroup} onChange={set('ageGroup')}>
                        <option value="">{t('fb.preferNot')}</option>
                        {AGE_GROUPS.map((a, i) => (
                          <option key={a} value={a}>
                            {t('fb.ageGroups')[i]}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                </details>
              </div>
            )}

            {status === 'error' && (
              <p className="error" role="alert">
                {t('fb.error')}
              </p>
            )}

            <div className="feedback-send">
              <button
                type="submit"
                className="btn btn-primary"
                disabled={!supabase || status === 'sending'}
                aria-busy={status === 'sending'}
              >
                {status === 'sending' ? t('fb.sending') : t('fb.send')}
              </button>
              {!form.ease && (
                <p className={needRating ? 'feedback-pick needed' : 'feedback-pick'} role={needRating ? 'alert' : undefined}>
                  {t('fb.pickFirst')}
                </p>
              )}
            </div>
          </form>
        )}
      </div>
    </div>
  )
}

// A question answered by tapping one chip (radio buttons that look like the Text size buttons).
function ChipGroup({ name, legend, options, value, onChange }) {
  return (
    <fieldset className="chip-group">
      <legend className="field-label">{legend}</legend>
      <div className="chips">
        {options.map((o) => (
          <label key={o.value} className="chip-option">
            <input
              type="radio"
              name={name}
              className="visually-hidden"
              checked={value === o.value}
              onChange={() => onChange(o.value)}
            />
            <span>{o.label}</span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}
