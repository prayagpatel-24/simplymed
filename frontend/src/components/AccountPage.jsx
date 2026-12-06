import { useState } from 'react'
import PageHeader from './PageHeader.jsx'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { useCareStore } from '../store.jsx'
import { href } from '../useRoute.js'

export default function AccountPage() {
  const auth = useAuth()
  const { t } = useI18n()
  const { medicines, events } = useCareStore()

  if (!auth.configured) {
    return (
      <div className="page">
        <PageHeader path="/account" />
        <div className="card">
          <h2>{t('acc.offTitle')}</h2>
          <p>{t('acc.offBody')}</p>
          <p className="hint">
            For the person running SimplyMed: add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY (see the README).
          </p>
        </div>
      </div>
    )
  }

  if (auth.recovering) return <NewPasswordForm />

  if (auth.user) {
    return (
      <div className="page">
        <PageHeader path="/account" />
        <section className="card" aria-labelledby="h-signed-in">
          <h2 id="h-signed-in">{t('acc.signedInTitle')}</h2>
          <p>
            {t('acc.email')}: <strong>{auth.user.email}</strong>
          </p>
          <p>{t('acc.saved', { meds: medicines.length, events: events.length })}</p>
          <SignOutButton />
        </section>
        {/* Only admins see this. The database still checks who is an admin (is_admin()). */}
        {auth.isAdmin && (
          <section className="card" aria-labelledby="h-admin-tools">
            <h2 id="h-admin-tools">{t('acc.adminTitle')}</h2>
            <p>{t('acc.adminBody')}</p>
            <a className="btn btn-primary" href={href('/admin')}>
              {t('acc.adminLink')}
            </a>
          </section>
        )}
        <DeleteAccount />
      </div>
    )
  }

  return <SignInForms />
}

function SignInForms() {
  const auth = useAuth()
  const { t } = useI18n()
  const [mode, setMode] = useState('signIn')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  function switchTo(next) {
    setMode(next)
    setError('')
    setMessage('')
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      if (mode === 'signIn') {
        await auth.signIn(email.trim(), password)
        window.location.hash = '#/medicines'
      } else if (mode === 'signUp') {
        const { needsConfirmation } = await auth.signUp(email.trim(), password)
        if (needsConfirmation) {
          setMessage(t('acc.checkEmail'))
          setMode('signIn')
        } else {
          window.location.hash = '#/medicines'
        }
      } else {
        await auth.sendReset(email.trim())
        setMessage(t('acc.resetSent'))
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page">
      <PageHeader path="/account" />

      <div className="segmented" role="group" aria-label={t('acc.choose')}>
        <button type="button" aria-pressed={mode !== 'signUp'} onClick={() => switchTo('signIn')}>
          {t('acc.haveAccount')}
        </button>
        <button type="button" aria-pressed={mode === 'signUp'} onClick={() => switchTo('signUp')}>
          {t('acc.new')}
        </button>
      </div>

      <form className="card account-form" onSubmit={handleSubmit} aria-labelledby="h-account">
        <h2 id="h-account">{t(`acc.${mode}.title`)}</h2>
        {mode === 'signUp' && (
          <p className="hint">
            {t('acc.signUpHint')} <a href={href('/terms')}>{t('footer.terms')}</a> ·{' '}
            <a href={href('/privacy')}>{t('footer.privacy')}</a>
          </p>
        )}
        <div className="form-field">
          <label htmlFor="account-email" className="field-label">
            {t('acc.email')}
          </label>
          <input
            id="account-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>
        {mode !== 'reset' && (
          <div className="form-field">
            <label htmlFor="account-password" className="field-label">
              {mode === 'signUp' ? t('acc.passwordNew') : t('acc.password')}
            </label>
            <input
              id="account-password"
              type="password"
              autoComplete={mode === 'signUp' ? 'new-password' : 'current-password'}
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
        )}

        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {message && (
          <p className="note" role="status">
            {message}
          </p>
        )}

        <button type="submit" className="btn btn-primary btn-large" disabled={busy} aria-busy={busy}>
          {busy ? t('acc.wait') : t(`acc.${mode}.button`)}
        </button>

        <div className="button-row">
          {mode === 'reset' ? (
            <button type="button" className="link-button" onClick={() => switchTo('signIn')}>
              {t('acc.back')}
            </button>
          ) : (
            <button type="button" className="link-button" onClick={() => switchTo('reset')}>
              {t('acc.reset.title')}
            </button>
          )}
        </div>
      </form>

      <p>
        <a href={href('/')}>{t('acc.continue')}</a>. {t('acc.continueRest')}
      </p>
    </div>
  )
}

function NewPasswordForm() {
  const auth = useAuth()
  const { t } = useI18n()
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await auth.setNewPassword(password)
      window.location.hash = '#/medicines'
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page">
      <PageHeader path="/account" />
      <form className="card account-form" onSubmit={handleSubmit} aria-labelledby="h-new-password">
        <h2 id="h-new-password">{t('acc.newPwTitle')}</h2>
        <div className="form-field">
          <label htmlFor="new-password" className="field-label">
            {t('acc.newPwLabel')}
          </label>
          <input
            id="new-password"
            type="password"
            autoComplete="new-password"
            minLength={6}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button type="submit" className="btn btn-primary btn-large" disabled={busy}>
          {t('acc.newPwSave')}
        </button>
      </form>
    </div>
  )
}

function SignOutButton() {
  const auth = useAuth()
  const { t } = useI18n()
  const [error, setError] = useState('')
  return (
    <>
      <button
        type="button"
        className="btn btn-ghost"
        onClick={() => auth.signOut().catch((err) => setError(err.message))}
      >
        {t('acc.signOut')}
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </>
  )
}

function DeleteAccount() {
  const auth = useAuth()
  const { t } = useI18n()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function handleDelete() {
    if (!window.confirm(t('acc.deleteConfirm'))) return
    setBusy(true)
    setError('')
    try {
      await auth.deleteAccount()
      window.location.hash = '#/'
    } catch (err) {
      setError(t('acc.deleteError', { error: err.message }))
      setBusy(false)
    }
  }

  return (
    <section className="card" aria-labelledby="h-delete-account">
      <h2 id="h-delete-account">{t('acc.deleteTitle')}</h2>
      <p>{t('acc.deleteBody')}</p>
      <button type="button" className="btn btn-ghost btn-danger-outline" onClick={handleDelete} disabled={busy} aria-busy={busy}>
        {busy ? t('acc.wait') : t('acc.deleteTitle')}
      </button>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </section>
  )
}
