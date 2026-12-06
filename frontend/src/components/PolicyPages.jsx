import PageHeader from './PageHeader.jsx'
import { fillLabels, useI18n } from '../i18n/index.jsx'

// The Privacy and Terms pages. Their text is in the language files ('privacy.sections',
// 'terms.sections') so it can be translated. English is the official version.
function PolicyPage({ path, name }) {
  const { t, language } = useI18n()
  return (
    <div className="page policy">
      <PageHeader path={path} />
      <p className="hint">{t('policy.updated')}</p>
      {language !== 'en' && (
        <p className="notice small" role="note">
          {t('policy.official')}
        </p>
      )}
      {t(`${name}.sections`).map((section) => (
        <section key={section.title} className="card">
          <h2>{section.title}</h2>
          <ul>
            {section.items.map((item) => (
              <li key={item}>{fillLabels(t, item)}</li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}

export const PrivacyPage = () => <PolicyPage path="/privacy" name="privacy" />
export const TermsPage = () => <PolicyPage path="/terms" name="terms" />
