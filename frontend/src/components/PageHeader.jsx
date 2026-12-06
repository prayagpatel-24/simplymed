import Icon from './Icon.jsx'
import { useI18n } from '../i18n/index.jsx'
import { routeFor } from '../useRoute.js'

// The top of every page: the page's colored icon, its title and a short line about it.
// The line is the first two points of the page's overview text, so every language has it.
export default function PageHeader({ path, title, children }) {
  const { t } = useI18n()
  const route = routeFor(path)
  const overview = t(`overview.${route.path}`)
  const subtitle = Array.isArray(overview) ? overview.slice(0, 2).join(' ') : ''
  return (
    <header className={`page-header tint-${route.tint}`}>
      <div className="page-header-title">
        <span className="page-icon">
          <Icon name={route.icon} size={26} />
        </span>
        <div>
          <h1>{title ?? t(`title.${route.path}`)}</h1>
          {subtitle && <p className="page-subtitle">{subtitle}</p>}
        </div>
      </div>
      {children}
    </header>
  )
}
