import { useEffect, useState } from 'react'

// A tiny hash router (#/medicines, #/calendar, ...) so the Back button works
// without adding a routing library. Each page has a tab color; its title and overview
// are in the language files (src/i18n). "label" stays English: Feedback stores it.
export const ROUTES = [
  {
    path: '/',
    label: 'Simplify',
    icon: 'simplify',
    tint: 'mint',
  },
  {
    path: '/medicines',
    label: 'My Medicines',
    icon: 'pill',
    tint: 'peach',
  },
  {
    path: '/calendar',
    label: 'Calendar',
    icon: 'calendar',
    tint: 'sky',
  },
  {
    path: '/help',
    label: 'Help',
    icon: 'help',
    tint: 'lavender',
  },
  {
    path: '/feedback',
    label: 'Feedback',
    icon: 'feedback',
    tint: 'butter',
  },
  {
    path: '/settings',
    label: 'Settings',
    icon: 'settings',
    tint: 'rose',
    bottom: true, // A button at the bottom of the sidebar, not a main tab.
  },
  {
    path: '/account',
    label: 'Account',
    icon: 'user',
    tint: 'sage',
    bottom: true, // The account circle at the bottom of the sidebar.
  },
  {
    path: '/admin',
    label: 'Admin',
    icon: 'shield',
    tint: 'teal',
    adminOnly: true,
    hidden: true, // Admins open it from the Account page.
  },
  // Linked from the footer, the Simplify page and sign-up, not from the side tabs.
  {
    path: '/privacy',
    label: 'Privacy',
    icon: 'shield',
    tint: 'sage',
    hidden: true,
  },
  {
    path: '/terms',
    label: 'Terms',
    icon: 'help',
    tint: 'sage',
    hidden: true,
  },
]

const current = () => {
  const path = window.location.hash.replace(/^#/, '') || '/'
  return ROUTES.some((r) => r.path === path) ? path : '/'
}

export function useRoute() {
  const [route, setRoute] = useState(current)
  useEffect(() => {
    const onChange = () => {
      setRoute(current())
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}

export const href = (path) => `#${path}`

export const routeFor = (path) => ROUTES.find((r) => r.path === path) ?? ROUTES[0]
