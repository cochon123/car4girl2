import { Canvas } from '@react-three/fiber'
import { PerformanceMonitor } from '@react-three/drei'
import { useEffect, useRef, useState, type CSSProperties, type PointerEvent as RPointerEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { Preloader } from '../components/Preloader'
import { Tach } from '../components/Tach'
import { Footer } from '../components/Footer'
import { StageErrorBoundary } from '../components/StageErrorBoundary'
import { LESSONS } from '../content/lessons'
import { GLOSSARY, MYTHS } from '../content/landing'
import { IDLE_RPM, landing } from '../lib/landingState'
import { preloadModel } from '../lib/models'
import { parsePostal } from '../lib/postal'
import { PAINTS } from '../lib/paint'
import { useDone } from '../lib/progress'
import { LandingScene } from '../three/LandingScene'
import './landing.css'

preloadModel('car')

const clamp01 = (x: number) => Math.min(1, Math.max(0, x))

export default function Landing() {
  const explodeRef = useRef<HTMLElement>(null)
  const [step, setStep] = useState(0)
  const [stageOn, setStageOn] = useState(true)
  const [lowPower, setLowPower] = useState(() => typeof window !== 'undefined' && window.matchMedia('(max-width: 720px)').matches)

  // scroll → shared 3D state
  useEffect(() => {
    landing.explode = 0
    landing.explodeS = 0
    landing.hero = 0
    const onScroll = () => {
      const vh = window.innerHeight
      landing.hero = clamp01(window.scrollY / vh)
      const el = explodeRef.current
      if (el) {
        const r = el.getBoundingClientRect()
        const p = clamp01(-r.top / Math.max(1, r.height - vh))
        landing.explode = p
        setStep(p < 0.3 ? 0 : p < 0.68 ? 1 : 2)
        // stop rendering the 3D stage once the opaque sections fully cover it
        setStageOn(r.bottom > -vh * 0.1)
      }
    }
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('resize', onScroll)
    return () => {
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', onScroll)
    }
  }, [])

  // pointer parallax
  useEffect(() => {
    const onMove = (e: PointerEvent) => {
      landing.px = (e.clientX / window.innerWidth) * 2 - 1
      landing.py = (e.clientY / window.innerHeight) * 2 - 1
    }
    window.addEventListener('pointermove', onMove, { passive: true })
    return () => window.removeEventListener('pointermove', onMove)
  }, [])

  useEffect(() => () => landing.sound.stop(), [])

  return (
    <div className="landing">
      <Preloader />
      <div className={`stage ${stageOn ? '' : 'is-off'}`} aria-hidden="true">
        <StageErrorBoundary label="The 3D car could not load on this device.">
        <Canvas
          shadows
          dpr={lowPower ? [1, 1.25] : [1, 1.75]}
          frameloop={stageOn ? 'always' : 'never'}
          camera={{ position: [11, 0.5, 13], fov: 30, near: 0.1, far: 80 }}
          gl={{ antialias: false, powerPreference: 'high-performance' }}
        >
          <PerformanceMonitor onDecline={() => setLowPower(true)} />
          <LandingScene lowPower={lowPower} />
        </Canvas>
        </StageErrorBoundary>
      </div>

      <h1 className="sr-only">Car4Girl2: interactive lessons on how cars work</h1>

      <section className="hero" id="top">
        <div className="hero__copy">
          <h2 className="hero__title">How your car actually works, one part at a time.</h2>
          <p className="hero__lede">
            Six short lessons with a 3D car you can spin and take apart: what’s under the hood, what the lights mean, how to change a wheel. Free, about 40
            minutes in total.
          </p>
          <div className="hero__ctas">
            <Link to="/learn/engine" className="btn btn--candy">
              Start with the engine
            </Link>
            <a href="#apart" className="btn btn--ghost">
              Take the car apart ↓
            </a>
          </div>
        </div>
        <div className="hero__controls">
          <PaintPicker />
          <RevButton />
        </div>
      </section>

      <section className="apart" id="apart" ref={explodeRef}>
        <div className="apart__sticky">
          <div className="apart__copy">
            {APART_STEPS.map((s, i) => (
              <div key={s.title} className={`apart__step ${step === i ? 'is-on' : ''}`} aria-hidden={step !== i}>
                <p className="kicker">{s.kicker}</p>
                <h2>{s.title}</h2>
                <p>{s.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <div className="solid">
        <Syllabus />
        <WinterTeaser />
        <Myths />
        <Glossary />
        <FinalCta />
        <Footer />
      </div>
    </div>
  )
}

const APART_STEPS = [
  { kicker: '1 of 3', title: 'A car has about 30,000 parts.', body: 'That count includes every bolt, clip and wire. Most of them you will never touch.' },
  { kicker: '2 of 3', title: 'About ten of them are worth knowing.', body: 'Engine, battery, radiator, brakes, tires, suspension, exhaust and fuel tank cover most of what you’ll hear about at the garage.' },
  { kicker: '3 of 3', title: 'Each label opens a lesson.', body: 'Click a part to see how it works and what you can check yourself.' },
]

function PaintPicker() {
  const [paint, setPaint] = useState(landing.paint)
  const current = PAINTS.find((p) => p.id === paint) ?? PAINTS[0]
  return (
    <div className="paint glass">
      <div className="paint__head">
        <span className="paint__label">Paint</span>
        <span className="paint__name">{current.name}</span>
      </div>
      <div className="paint__row" role="radiogroup" aria-label="Car paint colour">
        {PAINTS.map((p) => (
          <button
            key={p.id}
            role="radio"
            aria-checked={paint === p.id}
            aria-label={p.name}
            className={`paint__chip ${paint === p.id ? 'is-on' : ''}`}
            style={{ '--swatch': p.swatch } as CSSProperties}
            onClick={() => {
              landing.paint = p.id
              setPaint(p.id)
            }}
          />
        ))}
      </div>
    </div>
  )
}

function RevButton() {
  const [held, setHeld] = useState(false)
  const [rpm, setRpm] = useState(IDLE_RPM)
  const idleTimer = useRef<number | undefined>(undefined)

  useEffect(() => {
    let raf = 0
    const loop = () => {
      setRpm(landing.rpm)
      raf = requestAnimationFrame(loop)
    }
    raf = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(raf)
  }, [])

  const press = () => {
    window.clearTimeout(idleTimer.current)
    landing.sound.start()
    landing.rev = true
    setHeld(true)
  }
  const release = () => {
    if (!landing.rev) return
    landing.rev = false
    setHeld(false)
    if (landing.rpm > 4600) landing.pop = performance.now()
    idleTimer.current = window.setTimeout(() => landing.sound.stop(), 3500)
  }

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.repeat || e.key.toLowerCase() !== 'r' || (e.target as HTMLElement)?.closest('input, textarea')) return
      press()
    }
    const up = (e: KeyboardEvent) => e.key.toLowerCase() === 'r' && release()
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
    }
  })

  const onDown = (e: RPointerEvent<HTMLButtonElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId)
    press()
  }

  return (
    <div className="rev glass">
      <Tach value={rpm / 1000} size={92} label="rpm" />
      <div className="rev__side">
        <button
          className={`btn btn--candy rev__btn ${held ? 'is-held' : ''}`}
          onPointerDown={onDown}
          onPointerUp={release}
          onPointerCancel={release}
          onContextMenu={(e) => e.preventDefault()}
          onKeyDown={(e) => (e.key === ' ' || e.key === 'Enter') && !e.repeat && press()}
          onKeyUp={(e) => (e.key === ' ' || e.key === 'Enter') && release()}
          aria-pressed={held}
        >
          Hold to rev
        </button>
        <span className="rev__hint">
          Turn your sound on. Or hold <kbd>R</kbd>.
        </span>
      </div>
    </div>
  )
}

function Syllabus() {
  const done = useDone()
  return (
    <section className="syllabus" id="lessons">
      <header className="section-head">
        <h2>The lessons</h2>
        <p>Do them in order or skip around. Each takes 5 to 9 minutes, and your progress stays in this browser.</p>
      </header>
      <ol className="lessons">
        {LESSONS.map((l) => {
          const isDone = done.includes(l.slug)
          return (
            <li key={l.slug}>
              <Link to={`/learn/${l.slug}`} className={`lrow ${isDone ? 'is-done' : ''}`}>
                <span className="lrow__num mono">{l.num}</span>
                <span className="lrow__main">
                  <strong>{l.title}</strong>
                  <span>{l.blurb}</span>
                </span>
                <span className="lrow__skill">{l.skill}</span>
                <span className="lrow__time mono">{isDone ? 'Done ✓' : `${l.minutes} min`}</span>
              </Link>
            </li>
          )
        })}
      </ol>
    </section>
  )
}

function WinterTeaser() {
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const month = new Date().getMonth()
  const inSeason = month >= 9 || month <= 3
  return (
    <section className="wteaser" id="winter">
      <div className="wteaser__copy">
        <p className="kicker">{inSeason ? 'It’s tire season' : 'Before the first snow'}</p>
        <h2>Below 7 °C, all-season tires stop gripping well.</h2>
        <p>
          Winter tires can stop up to 30% shorter on cold roads. Our winter guide explains what to buy, when to put them on, and lists the cheapest sets we could find in
          Calgary.
        </p>
      </div>
      <form
        className="wteaser__form"
        onSubmit={(e) => {
          e.preventDefault()
          // Hand over only the validated first three characters, in router state rather than the URL.
          const place = parsePostal(code)
          navigate('/winter', { state: place.kind === 'ok' ? { fsa: place.fsa } : null })
        }}
      >
        <label htmlFor="wteaser-code">Your postal code</label>
        <div>
          <input id="wteaser-code" className="mono" value={code} onChange={(e) => setCode(e.target.value.toUpperCase().slice(0, 7))} placeholder="T2N 1N4" autoComplete="postal-code" />
          <button className="btn btn--candy" type="submit">
            Show shops and prices
          </button>
        </div>
        <p>It stays in your browser.</p>
      </form>
    </section>
  )
}

function Myths() {
  return (
    <section className="myths" id="myths">
      <header className="section-head">
        <h2>Things people tell you about cars</h2>
        <p>Some of it was true in 1985. Here is what holds up today.</p>
      </header>
      <dl className="myths__list">
        {MYTHS.map((m) => (
          <div key={m.myth} className="myth">
            <dt>
              <span className="myth__tag">They say</span>
              <s>{m.myth}</s>
            </dt>
            <dd>
              <span className="myth__tag myth__tag--fact">Actually</span>
              {m.fact}
            </dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

function Glossary() {
  const [open, setOpen] = useState(0)
  const g = GLOSSARY[open]
  return (
    <section className="glossary">
      <header className="section-head">
        <h2>Words you’ll hear at the garage</h2>
        <p>Pick one to see what it means, in plain words.</p>
      </header>
      <div className="glossary__body">
        <div className="glossary__chips" role="tablist" aria-label="Car words">
          {GLOSSARY.map((w, i) => (
            <button key={w.word} role="tab" aria-selected={open === i} className={`gchip ${open === i ? 'is-on' : ''}`} onClick={() => setOpen(i)}>
              {w.word}
            </button>
          ))}
        </div>
        <div className="glossary__card glass" role="tabpanel" aria-live="polite">
          <h3>{g.word}</h3>
          <p className="glossary__say">Also called: {g.say}</p>
          <p>{g.def}</p>
          {g.lesson && (
            <Link className="glossary__link" to={`/learn/${g.lesson}`}>
              See it in the lesson →
            </Link>
          )}
        </div>
      </div>
    </section>
  )
}

function FinalCta() {
  return (
    <section className="final">
      <div className="final__inner">
        <h2>Not sure where to start? Check your oil.</h2>
        <p>It takes about eight minutes and a paper towel, and it’s the check that saves the most engines.</p>
        <div className="hero__ctas">
          <Link to="/learn/under-the-hood" className="btn btn--candy">
            Open the hood check
          </Link>
          <Link to="/winter" className="btn btn--ghost">
            Winter tires near you
          </Link>
        </div>
      </div>
    </section>
  )
}
