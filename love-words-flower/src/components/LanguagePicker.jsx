import { useEffect, useMemo, useRef, useState } from 'react'
import { isTouch } from '../utils/device'

// "Māori" -> "maori", so names can be typed without accents
const fold = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()

/** Matches the English name first, then the phrase itself (so pasting "te amo" also works). */
function search(entries, query) {
  const q = fold(query.trim())
  if (!q) return entries
  return entries
    .map((e) => {
      const rank = e.name.startsWith(q) ? 0 : e.name.includes(` ${q}`) || e.name.includes(`(${q}`) ? 1 : e.name.includes(q) ? 2 : e.phrase.includes(q) ? 3 : -1
      return { e, rank }
    })
    .filter((r) => r.rank >= 0)
    .sort((a, b) => a.rank - b.rank)
    .map((r) => r.e)
}

export default function LanguagePicker({ languages, stacks, ready, pick, onPick, onReplay }) {
  const [touch] = useState(isTouch)
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)
  const [shown, setShown] = useState(null) // kept after clearing, so the phrase can fade out
  const panel = useRef()
  const list = useRef()

  const entries = useMemo(
    () =>
      languages
        .map((l, id) => ({ ...l, id, name: fold(l.lang), phrase: fold(l.text) }))
        .sort((a, b) => a.lang.localeCompare(b.lang)),
    [languages]
  )
  const results = useMemo(() => search(entries, query), [entries, query])

  useEffect(() => {
    if (pick !== null) setShown(languages[pick])
  }, [pick, languages])

  useEffect(() => {
    if (!ready) setOpen(false)
  }, [ready])

  useEffect(() => {
    if (!touch) return
    const vv = window.visualViewport
    if (!vv) return
    const update = () => {
      const inset = Math.max(0, window.innerHeight - vv.height - vv.offsetTop)
      document.documentElement.style.setProperty('--kb', `${inset}px`)
    }
    vv.addEventListener('resize', update)
    vv.addEventListener('scroll', update)
    update()
    return () => {
      vv.removeEventListener('resize', update)
      vv.removeEventListener('scroll', update)
      document.documentElement.style.setProperty('--kb', '0px')
    }
  }, [touch])

  const show = () => {
    setQuery('')
    setActive(0)
    setOpen(true)
  }
  const choose = (entry) => {
    onPick(entry.id)
    setOpen(false)
  }

  useEffect(() => {
    if (!ready) return
    const onKey = (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return
      if (e.key === '/' && !open) {
        e.preventDefault()
        show()
      } else if (e.key === 'Escape') {
        if (open) setOpen(false)
        else onPick(null)
      }
    }
    // a click anywhere else closes the search
    const onDown = (e) => open && !panel.current?.contains(e.target) && setOpen(false)
    window.addEventListener('keydown', onKey)
    window.addEventListener('pointerdown', onDown, true)
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('pointerdown', onDown, true)
    }
  }, [ready, open, onPick])

  useEffect(() => {
    list.current?.children[active]?.scrollIntoView({ block: 'nearest' })
  }, [active])

  const onInputKey = (e) => {
    if (e.nativeEvent.isComposing) return
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault()
      const step = e.key === 'ArrowDown' ? 1 : -1
      setActive((i) => (results.length ? (i + step + results.length) % results.length : 0))
    } else if (e.key === 'Enter' && results[active]) {
      choose(results[active])
    } else if (e.key === 'Tab') {
      setOpen(false)
    }
  }

  const font = (l) => ({ fontFamily: stacks[l.font] })

  return (
    <>
      {shown && (
        <div className={`phrase${pick !== null ? ' is-on' : ''}`} aria-live="polite">
          {/* keyed so that each new language fades in afresh */}
          <div key={shown.lang} className="phrase-body">
            <p className={`phrase-text is-${shown.font}`} dir={shown.rtl ? 'rtl' : 'ltr'} style={font(shown)}>
              {shown.text}
            </p>
            <p className="phrase-lang">
              {shown.lang}
              <button type="button" onClick={() => onPick(null)} aria-label="Clear the chosen language" tabIndex={pick !== null ? 0 : -1}>
                ×
              </button>
            </p>
          </div>
        </div>
      )}

      {ready && !open && (
        <>
          <button type="button" className="picker-heart" onClick={show} aria-label="Find a language" title="Find a language ( / )">
            ♡
          </button>
          <button type="button" className="picker-replay" onClick={onReplay} aria-label="Replay the bloom" title="Replay ( R )">
            ↺
          </button>
        </>
      )}

      {ready && open && (
        <div className={`picker${touch ? ' is-sheet' : ''}`} ref={panel}>
          <input
            autoFocus={!touch}
            type="text"
            value={query}
            placeholder="find your language"
            aria-label="Search languages"
            role="combobox"
            aria-expanded="true"
            aria-controls="picker-list"
            aria-activedescendant={results[active] ? `lang-${results[active].id}` : undefined}
            autoComplete="off"
            spellCheck="false"
            onChange={(e) => {
              setQuery(e.target.value)
              setActive(0)
            }}
            onKeyDown={onInputKey}
          />
          <ul id="picker-list" role="listbox" ref={list}>
            {results.map((l, i) => (
              <li
                key={l.id}
                id={`lang-${l.id}`}
                role="option"
                aria-selected={i === active}
                onPointerMove={() => i !== active && setActive(i)}
                onClick={() => choose(l)}
              >
                <span>{l.lang}</span>
                <bdi style={font(l)}>{l.text}</bdi>
              </li>
            ))}
          </ul>
          {!results.length && <p className="picker-none">not among the {languages.length} yet</p>}
        </div>
      )}
    </>
  )
}
