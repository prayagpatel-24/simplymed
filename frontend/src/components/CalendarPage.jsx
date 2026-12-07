import { useState } from 'react'
import {
  WEEKDAYS, addDays, addMonths, dayHeading, expandEvents, formatTime, monthGrid, monthLabel,
  startOfMonth, startOfWeek, todayKey,
} from '../calendar.js'
import { buildIcs, downloadFile, toLocalDate } from '../ics.js'
import { fillLabels, getLocale, useI18n } from '../i18n/index.jsx'
import { firstMatchingDate, weekdayName } from '../schedule.js'
import { useCareStore } from '../store.jsx'
import { href } from '../useRoute.js'
import { usePersistentState } from '../usePersistentState.js'
import { usePrefs } from '../prefs.jsx'
import PageHeader from './PageHeader.jsx'

const blankEvent = (date) => ({ kind: 'other', title: '', date, time: '', repeatDays: '', notes: '', medicineId: null })

const longDate = (key, options) => toLocalDate(key).toLocaleDateString(getLocale(), options)

export default function CalendarPage() {
  const { t } = useI18n()
  usePrefs() // Times redraw when 12- or 24-hour time changes in Settings.
  const countLabel = (n) => (n === 0 ? t('cal.count0') : n === 1 ? t('cal.count1') : t('cal.countN', { n }))
  // Saved reminders are called "Take <medicine>" (in the language used when they were saved).
  // The month grid is small, so it shows just the medicine name.
  const prefixes = ['Take ', `${t('rem.take', { name: '' }).trim()} `]
  const chipText = (title) => {
    const prefix = prefixes.find((p) => p.trim() && title.startsWith(p))
    return prefix ? title.slice(prefix.length) : title
  }
  const { events, loading, addEvent, updateEvent, removeEvent } = useCareStore()
  const [view, setView] = usePersistentState('simplymed-calendar-view', 'month')
  const [monthStart, setMonthStart] = useState(() => startOfMonth(todayKey()))
  const [weekStart, setWeekStart] = useState(() => startOfWeek(todayKey()))
  const [selectedDay, setSelectedDay] = useState(todayKey)
  const [editingId, setEditingId] = useState(null)
  const [addingOn, setAddingOn] = useState(null)

  const editing = events.find((e) => e.id === editingId)
  const formOpen = Boolean(editing || addingOn)

  function startEdit(id) {
    setAddingOn(null)
    setEditingId(id)
    window.scrollTo({ top: 0 })
  }

  function startAdd(date) {
    setEditingId(null)
    setAddingOn(date)
    window.scrollTo({ top: 0 })
  }

  const closeForm = () => {
    setEditingId(null)
    setAddingOn(null)
  }

  function handleRemove(event) {
    const repeats = Number(event.repeatDays) > 1
    const message = repeats
      ? t('cal.removeRepeat', { title: event.title, n: event.repeatDays })
      : t('cal.removeOne', { title: event.title })
    if (window.confirm(message)) removeEvent(event.id)
  }

  function handleDownload() {
    const doses = []
    const appointments = []
    for (const e of events) {
      if (e.time) {
        doses.push({
          title: e.title,
          description: e.notes,
          start: toLocalDate(firstMatchingDate(e.date, e.weekdays), e.time),
          days: Math.max(1, Number(e.repeatDays) || 1),
          weekdays: e.weekdays,
        })
      } else {
        appointments.push({ title: e.title, description: e.notes, date: toLocalDate(e.date) })
      }
    }
    downloadFile(buildIcs({ doses, appointments }), 'simplymed-calendar.ics')
  }

  const itemList = (items) => (
    <ul className="agenda">
      {items.map((e) => (
        <li key={e.id}>
          <p className="agenda-time">{formatTime(e.time)}</p>
          <div className="agenda-body">
            <p className="agenda-title">{e.title}</p>
            {e.notes && <p className="hint">{e.notes}</p>}
            <div className="button-row small">
              <button type="button" className="btn btn-ghost" onClick={() => startEdit(e.id)}>
                {t('meds.edit')} <span className="visually-hidden">{e.title}</span>
              </button>
              <button type="button" className="btn btn-ghost btn-danger-outline" onClick={() => handleRemove(e)}>
                {t('meds.remove')} <span className="visually-hidden">{e.title}</span>
              </button>
            </div>
          </div>
        </li>
      ))}
    </ul>
  )

  return (
    <div className="page">
      <PageHeader path="/calendar" />

      {formOpen && (
        <EventForm
          key={editing?.id ?? `new-${addingOn}`}
          initial={editing ?? blankEvent(addingOn)}
          title={editing ? t('cal.change', { title: editing.title }) : t('cal.add')}
          onSave={(data) => {
            if (editing) updateEvent(editing.id, data)
            else addEvent(data)
            setSelectedDay(data.date)
            setMonthStart(startOfMonth(data.date))
            closeForm()
          }}
          onCancel={closeForm}
        />
      )}

      {loading && (
        <p className="card" role="status">
          {t('cal.loading')}
        </p>
      )}

      {!loading && events.length === 0 && !formOpen && (
        <div className="card empty">
          <p>
            <strong>{t('cal.emptyStrong')}</strong> <a href={href('/')}>{t('meds.emptyLink')}</a>
            {fillLabels(t, t('cal.emptyRest'))}
          </p>
        </div>
      )}

      <div className="toolbar">
        <div className="segmented" role="group" aria-label={t('cal.view')}>
          <button type="button" aria-pressed={view === 'month'} onClick={() => setView('month')}>
            {t('cal.month')}
          </button>
          <button type="button" aria-pressed={view === 'week'} onClick={() => setView('week')}>
            {t('cal.week')}
          </button>
        </div>
        <div className="button-row">
          {!formOpen && (
            <button type="button" className="btn btn-primary" onClick={() => startAdd(selectedDay)}>
              {t('cal.add')}
            </button>
          )}
          <button type="button" className="btn btn-ghost" onClick={handleDownload} disabled={events.length === 0}>
            {t('cal.download')}
          </button>
        </div>
      </div>
      <p className="hint">
        {t('cal.downloadHint')}
      </p>

      {view === 'month' ? (
        <>
          <nav className="week-nav" aria-label={t('cal.chooseMonth')}>
            <button type="button" className="btn btn-ghost" onClick={() => setMonthStart(addMonths(monthStart, -1))}>
              {t('cal.prevMonth')}
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => {
                setMonthStart(startOfMonth(todayKey()))
                setSelectedDay(todayKey())
              }}
            >
              {t('cal.thisMonth')}
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => setMonthStart(addMonths(monthStart, 1))}>
              {t('cal.nextMonth')}
            </button>
          </nav>

          <div className="card month-card">
            <table className="month">
              <caption className="week-label" aria-live="polite">
                {monthLabel(monthStart)}
              </caption>
              <thead>
                <tr>
                  {WEEKDAYS.map((d, i) => (
                    <th key={d} scope="col" abbr={weekdayName(i, getLocale())}>
                      {weekdayName(i, getLocale(), 'short')}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {monthGrid(monthStart).map((week) => (
                  <tr key={week[0]}>
                    {expandEvents(events, week[0], 7).map(({ key, items }) => (
                      <td key={key} className={key.slice(0, 7) === monthStart.slice(0, 7) ? '' : 'other-month'}>
                        <button
                          type="button"
                          className={`day-cell${key === todayKey() ? ' is-today' : ''}`}
                          aria-pressed={key === selectedDay}
                          aria-label={`${longDate(key, { weekday: 'long', month: 'long', day: 'numeric' })}, ${countLabel(items.length)}`}
                          onClick={() => setSelectedDay(key)}
                        >
                          <span className="day-number">{Number(key.slice(8))}</span>
                          {items.slice(0, 2).map((e) => (
                            <span key={e.id} className={`chip chip-${e.kind}`}>
                              {chipText(e.title)}
                            </span>
                          ))}
                          {items.length > 2 && <span className="chip chip-more">{t('cal.more', { n: items.length - 2 })}</span>}
                          {items.length > 0 && <span className="day-count">{items.length}</span>}
                        </button>
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {expandEvents(events, selectedDay, 1).map(({ key, items }) => (
            <section key={key} className="card day day-selected" aria-labelledby="selected-day">
              <h2 id="selected-day">{dayHeading(key)}</h2>
              {items.length === 0 ? <p className="hint">{t('cal.nothing')}</p> : itemList(items)}
              {!formOpen && (
                <button type="button" className="btn btn-ghost" onClick={() => startAdd(key)}>
                  {t('cal.addOn', { date: longDate(key, { month: 'long', day: 'numeric' }) })}
                </button>
              )}
            </section>
          ))}
        </>
      ) : (
        <>
          <nav className="week-nav" aria-label={t('cal.chooseWeek')}>
            <button type="button" className="btn btn-ghost" onClick={() => setWeekStart(addDays(weekStart, -7))}>
              {t('cal.prevWeek')}
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => setWeekStart(startOfWeek(todayKey()))}>
              {t('cal.thisWeek')}
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => setWeekStart(addDays(weekStart, 7))}>
              {t('cal.nextWeek')}
            </button>
          </nav>
          <h2 className="week-label" aria-live="polite">
            {t('cal.weekRange', {
              start: longDate(weekStart, { month: 'long', day: 'numeric' }),
              end: longDate(addDays(weekStart, 6), { month: 'long', day: 'numeric', year: 'numeric' }),
            })}
          </h2>
          {expandEvents(events, weekStart, 7).map(({ key, items }) => (
            <section key={key} className={`card day${key === todayKey() ? ' day-today' : ''}`} aria-labelledby={`day-${key}`}>
              <h3 id={`day-${key}`}>{dayHeading(key)}</h3>
              {items.length === 0 ? <p className="hint">{t('cal.nothing')}</p> : itemList(items)}
            </section>
          ))}
        </>
      )}
    </div>
  )
}

function EventForm({ initial, title, onSave, onCancel }) {
  const { t } = useI18n()
  const [form, setForm] = useState(() => ({ ...initial, time: initial.time ?? '', repeatDays: initial.repeatDays ?? '' }))
  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }))

  function handleSubmit(e) {
    e.preventDefault()
    if (!form.title.trim() || !form.date) return
    const repeatDays = Number(form.repeatDays)
    onSave({
      ...form,
      title: form.title.trim(),
      time: form.time || null,
      repeatDays: repeatDays > 1 ? Math.min(repeatDays, 365) : null,
    })
  }

  return (
    <form className="card event-form" onSubmit={handleSubmit} aria-label={title}>
      <h2>{title}</h2>
      <div className="form-field">
        <label htmlFor="event-title" className="field-label">{t('cal.what')}</label>
        <input id="event-title" type="text" value={form.title} onChange={set('title')} required />
      </div>
      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="event-date" className="field-label">{t('cal.date')}</label>
          <input id="event-date" type="date" value={form.date} onChange={set('date')} required />
        </div>
        <div className="form-field">
          <label htmlFor="event-time" className="field-label">{t('cal.time')}</label>
          <input id="event-time" type="time" value={form.time} onChange={set('time')} />
        </div>
        <div className="form-field">
          <label htmlFor="event-repeat" className="field-label">
            {form.weekdays?.length ? t('cal.repeatTotal') : t('cal.repeatDaily')}
          </label>
          <input id="event-repeat" type="number" min="1" max="365" value={form.repeatDays} onChange={set('repeatDays')} placeholder="1" />
        </div>
      </div>
      {form.weekdays?.length > 0 && (
        <p className="hint">
          {fillLabels(t, t('cal.onlyOn', { days: form.weekdays.map((d) => weekdayName(d, getLocale())).join(', ') }))}
        </p>
      )}
      <div className="form-field">
        <label htmlFor="event-notes" className="field-label">{t('cal.notes')}</label>
        <textarea id="event-notes" rows={2} value={form.notes} onChange={set('notes')} />
      </div>
      <div className="button-row">
        <button type="submit" className="btn btn-primary">{t('common.save')}</button>
        <button type="button" className="btn btn-ghost" onClick={onCancel}>{t('common.cancel')}</button>
      </div>
    </form>
  )
}
