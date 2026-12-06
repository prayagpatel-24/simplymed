import { useState } from 'react'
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

export default function FeedbackPage() {
  const { t } = useI18n()
  const [form, setForm] = useState(empty)
  const [status, setStatus] = useState('idle') // idle | sending | sent | error
  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }))

  async function handleSubmit(e) {
    e.preventDefault()
    if (!form.ease) return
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
    if (!error) setForm(empty)
  }

  return (
    <div className="page">
      <PageHeader path="/feedback" />

      {!supabase && (
        <p className="notice" role="note">
          {t('fb.notConnected')}
        </p>
      )}

      {status === 'sent' ? (
        <div className="card success" role="status">
          <h2>{t('fb.thanksTitle')}</h2>
          <p>{t('fb.thanksBody')}</p>
          <button type="button" className="btn btn-ghost" onClick={() => setStatus('idle')}>
            {t('fb.more')}
          </button>
        </div>
      ) : (
        <form className="card" onSubmit={handleSubmit} aria-label={t('nav./feedback')}>
          <fieldset className="choice-group">
            <legend className="field-label">{t('fb.ease')}</legend>
            <div className="choice-row">
              {EASE.map((value, i) => (
                <label key={value} className="choice">
                  <input
                    type="radio"
                    name="ease"
                    checked={form.ease === value}
                    onChange={() => setForm((f) => ({ ...f, ease: value }))}
                    required
                  />
                  <span>
                    <strong>{value}</strong> {t('fb.easeLabels')[i]}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="choice-group">
            <legend className="field-label">{t('fb.madeSense')}</legend>
            <div className="choice-row">
              {MADE_SENSE.map((value, i) => (
                <label key={value} className="choice">
                  <input
                    type="radio"
                    name="made-sense"
                    checked={form.madeSense === value}
                    onChange={() => setForm((f) => ({ ...f, madeSense: value }))}
                  />
                  <span>{t('fb.madeSenseLabels')[i]}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <div className="form-grid">
            <div className="form-field">
              <label htmlFor="fb-page" className="field-label">
                {t('fb.page')}
              </label>
              <select id="fb-page" value={form.page} onChange={set('page')}>
                <option value="Whole app">{t('fb.wholeApp')}</option>
                {ROUTES.filter((r) => r.path !== '/feedback' && !r.adminOnly && !r.hidden).map((r) => (
                  <option key={r.path} value={r.label}>
                    {t(`nav.${r.path}`)}
                  </option>
                ))}
              </select>
            </div>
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

          <div className="form-field">
            <label htmlFor="fb-comments" className="field-label">
              {t('fb.comments')}
            </label>
            <textarea
              id="fb-comments"
              rows={5}
              maxLength={2000}
              value={form.comments}
              onChange={set('comments')}
              aria-describedby="fb-comments-hint"
            />
            <p id="fb-comments-hint" className="hint">
              {t('fb.commentsHint')}
            </p>
          </div>

          {status === 'error' && (
            <p className="error" role="alert">
              {t('fb.error')}
            </p>
          )}

          <button
            type="submit"
            className="btn btn-primary btn-large"
            disabled={!supabase || !form.ease || status === 'sending'}
            aria-busy={status === 'sending'}
          >
            {status === 'sending' ? t('fb.sending') : t('fb.send')}
          </button>
        </form>
      )}
    </div>
  )
}
