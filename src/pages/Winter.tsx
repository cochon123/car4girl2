import { useEffect, useId, useMemo, useState } from 'react'
import { Link, useLocation } from 'react-router'
import { Footer } from '../components/Footer'
import { EXTRA_COSTS, PRICES, SHOPS, SIZES, SOURCES, STARTING_AT, type Quadrant, type Source } from '../content/winter'
import { loadFsa, parsePostal, saveFsa, type Place } from '../lib/postal'
import './winter.css'

const money = (n: number) => n.toLocaleString('en-CA', { style: 'currency', currency: 'CAD' })
const longDate = (iso: string) => new Date(iso + 'T12:00:00').toLocaleDateString('en-CA', { month: 'long', day: 'numeric', year: 'numeric' })
const QUAD_NAME: Record<Quadrant, string> = { NW: 'northwest', NE: 'northeast', SW: 'southwest', SE: 'southeast' }

export default function Winter() {
  const handed = (useLocation().state as { fsa?: string } | null)?.fsa
  const [raw, setRaw] = useState(() => handed || loadFsa())
  const [remember, setRemember] = useState(() => loadFsa() !== '')
  const place = useMemo(() => (raw.trim() ? parsePostal(raw) : null), [raw])
  const ok = place?.kind === 'ok' ? place : null

  useEffect(() => {
    document.title = 'Winter tires near you · Car4Girl2'
    return () => {
      document.title = 'Car4Girl2 · how your car works'
    }
  }, [])

  // Turning Remember off forgets the code; while it is on, only a valid code replaces the saved one.
  useEffect(() => {
    if (!remember) saveFsa(null)
    else if (ok) saveFsa(ok.fsa)
  }, [remember, ok])

  return (
    <>
      <main className="winter">
        <header className="winter__head">
          <p className="kicker">Winter tires</p>
          <h1>Winter tires, explained and priced for Calgary</h1>
          <p className="winter__lede">
            Why they’re worth it, when to put them on, where to buy them near you, and the cheapest sets we could find in Calgary. Add your postal code to see the rules
            and shops for where you live.
          </p>
        </header>

        <PostalCard raw={raw} setRaw={setRaw} place={place} remember={remember} setRemember={setRemember} />

        <Section n="1" title="Do you have to?">
          {ok ? (
            <div className={`rule ${ok.province.required ? 'rule--required' : ''}`}>
              <p className="rule__where">{ok.province.name}</p>
              <p className="rule__verdict">{ok.province.verdict}</p>
              <p>{ok.province.detail}</p>
              {ok.province.source && <Cite source={ok.province.source} />}
            </div>
          ) : (
            <p className="muted">
              Quebec requires them on cars registered there, and British Columbia requires them on most highways. Add your postal code above to see the rule where you
              live.
            </p>
          )}
        </Section>

        <Section n="2" title="Why they’re worth it">
          <div className="facts">
            <Fact big="7 °C" title="Below this, all-season tires go hard">
              Their rubber stiffens in the cold and grips less, even on a dry road. Winter rubber stays soft well below freezing, and the tread has thousands of little slits
              that bite into snow and ice.
            </Fact>
            <Fact big="30%" title="Shorter stops, just below freezing">
              <StoppingBars />
              Winter tires can stop up to 30% shorter than all-seasons on cold roads. <Cite source={SOURCES.trac} />
            </Fact>
            <Fact title="Look for the mountain and snowflake" art={<SymbolArt />}>
              Tires with this symbol passed a snow traction test. <strong>M+S</strong> (mud and snow) on its own is not a winter tire: it has never been tested in snow.{' '}
              <Cite source={SOURCES.tc} />
            </Fact>
            <Fact big="4" title="Always a full set of four">
              Two winter tires and two all-seasons make the car grip differently at each end, so it can spin in a corner. Many shops won’t fit fewer than four.
            </Fact>
            <Fact big="4 mm" title="Enough tread to bite">
              Snow grip falls off quickly as the tread wears down. Replace winter tires below about 4 mm, even if they look fine.{' '}
              <Link to="/learn/tires">Check yours with the coin test</Link>.
            </Fact>
          </div>
        </Section>

        <Section n="3" title="When to put them on in Calgary">
          <Season />
          <p>
            Book the swap in early October: shops fill up after the first snow. Take them off once the days stay above 7 °C, usually mid-April. Chinooks can melt the snow in a
            day, and the meltwater freezes into glare ice overnight, so keep them on through a warm week in January.
          </p>
          <p className="muted">Check tire pressure monthly. Tires lose about 1 psi for every 5 °C the temperature drops.</p>
        </Section>

        <Section n="4" title="Shops near you">
          <Shops place={ok} />
        </Section>

        <Section n="5" title="The cheapest winter tires in Calgary">
          <Prices outside={ok !== null && ok.area.kind === 'elsewhere'} />
        </Section>

        <section className="winter__fine">
          <p>
            We’re not affiliated with any shop and earn nothing from these links. Prices change every week: treat them as a starting point, then ask for a written quote
            that includes installation, disposal of old tires and GST.
          </p>
        </section>
      </main>
      <Footer />
    </>
  )
}

function Section({ n, title, children }: { n: string; title: string; children: React.ReactNode }) {
  return (
    <section className="wsec">
      <h2>
        <span className="wsec__n mono">{n}</span>
        {title}
      </h2>
      <div className="wsec__body">{children}</div>
    </section>
  )
}

function Cite({ source }: { source: Source }) {
  return (
    <a className="cite" href={source.url} target="_blank" rel="noreferrer">
      Source: {source.label}
    </a>
  )
}

function Fact({ big, title, art, children }: { big?: string; title: string; art?: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="fact">
      <div className="fact__mark">{art ?? <span className="fact__big">{big}</span>}</div>
      <div className="fact__text">
        <h3>{title}</h3>
        <div>{children}</div>
      </div>
    </div>
  )
}

// ------------------------------------------------------------------ postal code

function PostalCard({
  raw,
  setRaw,
  place,
  remember,
  setRemember,
}: {
  raw: string
  setRaw: (v: string) => void
  place: Place | null
  remember: boolean
  setRemember: (v: boolean) => void
}) {
  const id = useId()
  let result: React.ReactNode = <span className="muted">For example T2N 1N4, or just T2N.</span>
  if (place?.kind === 'invalid') result = <span className="postal__err">{place.reason}</span>
  if (place?.kind === 'ok') {
    const a = place.area
    result =
      a.kind === 'calgary' ? (
        <span>
          <strong>Calgary {a.quadrants.join(' / ')}</strong> · {a.places}
        </span>
      ) : a.kind === 'near' ? (
        <span>
          <strong>{a.town}</strong> · we’ll show the Calgary shops on your side of the city
        </span>
      ) : (
        <span>
          <strong>{place.province.name}</strong> · our shop and price lists only cover Calgary for now
        </span>
      )
  }
  return (
    <form className="postal glass" onSubmit={(e) => e.preventDefault()} role="search">
      <label htmlFor={id} className="postal__label">
        Your postal code
      </label>
      <div className="postal__row">
        <input
          id={id}
          className="postal__input mono"
          value={raw}
          onChange={(e) => setRaw(e.target.value.toUpperCase().slice(0, 7))}
          placeholder="T2N 1N4"
          autoComplete="postal-code"
          inputMode="text"
          spellCheck={false}
          maxLength={7}
          aria-describedby={`${id}-result ${id}-privacy`}
        />
        <p id={`${id}-result`} className="postal__result" aria-live="polite">
          {result}
        </p>
      </div>
      <div className="postal__foot">
        <p id={`${id}-privacy`} className="postal__privacy">
          We only read the first three characters, and they never leave this browser.
        </p>
        <label className="postal__remember">
          <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} /> Remember on this device
        </label>
      </div>
    </form>
  )
}

// ------------------------------------------------------------------ shops

function Shops({ place }: { place: Extract<Place, { kind: 'ok' }> | null }) {
  const quads = place && place.area.kind !== 'elsewhere' ? place.area.quadrants : null
  if (!place) return <p className="muted">Add your postal code above to see tire shops on your side of Calgary.</p>
  if (!quads)
    return (
      <p className="muted">
        We only list Calgary shops for now. Costco, Canadian Tire, Kal Tire and Fountain Tire all have stores across Canada.
      </p>
    )
  const near = SHOPS.filter((s) => quads.includes(s.quadrant))
  const chains = [...new Set(near.map((s) => s.chain))]
  return (
    <>
      <p>
        {near.length} shops in {quads.map((q) => QUAD_NAME[q]).join(' and ')} Calgary. Call ahead: shops get busy after the first snow.
      </p>
      <div className="shops">
        {chains.map((chain) => (
          <div key={chain} className="shops__chain">
            <h3>{chain}</h3>
            <ul>
              {near
                .filter((s) => s.chain === chain)
                .map((s) => (
                  <li key={s.name}>
                    <a href={`https://www.google.com/maps/search/${encodeURIComponent(`${s.chain} ${s.address} Calgary AB`)}`} target="_blank" rel="noreferrer">
                      {s.name}
                    </a>
                    <span className="mono">{s.address}</span>
                  </li>
                ))}
            </ul>
          </div>
        ))}
      </div>
      <p className="muted small">
        Canadian Tire, Fountain Tire, Walmart and OK Tire also sell winter tires in Calgary. We couldn’t check their prices or store lists this season, so they aren’t listed here.
      </p>
    </>
  )
}

// ------------------------------------------------------------------ prices

function Prices({ outside }: { outside: boolean }) {
  const [size, setSize] = useState(SIZES[0].id)
  const rows = PRICES.filter((p) => p.size === size).sort((a, b) => a.perTire - b.perTire)
  const meta = SIZES.find((s) => s.id === size)!
  return (
    <>
      {outside && <p className="note">These are Calgary prices. Expect similar numbers at national chains near you, but check locally.</p>}
      <p>
        Your size is the first part of the code on your tire’s sidewall, like <span className="mono">205/55 R16</span>.{' '}
        <Link to="/learn/tires">Not sure how to read it?</Link>
      </p>
      <div className="seg" role="group" aria-label="Tire size">
        {SIZES.map((s) => (
          <button key={s.id} type="button" aria-pressed={size === s.id} onClick={() => setSize(s.id)} className="mono">
            {s.label}
          </button>
        ))}
      </div>
      <p className="muted small">{meta.label} is {meta.fits}.</p>

      <div className="ptable-wrap">
        <table className="ptable">
          <caption>
            The lowest prices we could verify at Calgary stores, cheapest first. Per tire in CAD, before installation and GST.
          </caption>
          <thead>
            <tr>
              <th scope="col">Tire</th>
              <th scope="col">Where</th>
              <th scope="col" className="num">
                Per tire
              </th>
              <th scope="col" className="num">
                Set of 4
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.model + r.seller}>
                <td>
                  <strong>{r.model}</strong>
                  {i === 0 && <span className="tag">lowest we found</span>}
                  {r.exact && <span className="sub mono">{r.exact} (light truck)</span>}
                  {r.note && <span className="sub">{r.note}</span>}
                </td>
                <td>
                  <a href={r.source.url} target="_blank" rel="noreferrer">
                    {r.seller}
                  </a>
                  <span className="sub">Calgary, SW and NE stores · checked {longDate(r.updated)}</span>
                </td>
                <td className="num mono">
                  {money(r.perTire)}
                  <span className="sub only-narrow">{money(r.perTire * 4)} for 4</span>
                </td>
                <td className="num mono">{money(r.perTire * 4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted small">
        Prices change with stock, so none of these are quotes. We couldn’t check Costco, Canadian Tire, Fountain Tire or Walmart, so a cheaper set may exist. Online
        sellers we found don’t ship to Alberta.
      </p>

      <h3 className="wsub">Starting prices, any size</h3>
      <p className="muted small">The lowest price each seller advertises, usually for the smallest size. Yours will likely cost more.</p>
      <ul className="plist">
        {STARTING_AT.map((s) => (
          <li key={s.model + s.seller}>
            <span>
              <strong>{s.model}</strong> at{' '}
              <a href={s.source.url} target="_blank" rel="noreferrer">
                {s.seller}
              </a>
              <span className="sub">{s.note}</span>
            </span>
            <span className="mono">from {money(s.perTire)}</span>
          </li>
        ))}
      </ul>

      <h3 className="wsub">Costs on top of the tires</h3>
      <ul className="plist">
        {EXTRA_COSTS.map((c) => (
          <li key={c.what}>
            <span>
              {c.what}{' '}
              <a className="cite" href={c.source.url} target="_blank" rel="noreferrer">
                {c.source.label}
              </a>
            </span>
            <span className="mono">{c.cost}</span>
          </li>
        ))}
      </ul>
      <p className="muted small">
        A second set of cheap steel wheels costs more up front but makes every spring and fall swap quicker and cheaper, and it saves your nice wheels from road salt.
      </p>
    </>
  )
}

// ------------------------------------------------------------------ small drawings

function StoppingBars() {
  return (
    <svg className="bars" viewBox="0 0 320 64" role="img" aria-label="Stopping distance: winter tires stop up to 30% shorter than all-season tires">
      <text x="0" y="12" className="bars__label">
        All-season
      </text>
      <rect x="0" y="17" width="300" height="10" rx="2" className="bars__long" />
      <text x="0" y="45" className="bars__label">
        Winter
      </text>
      <rect x="0" y="50" width="210" height="10" rx="2" className="bars__short" />
      <line x1="300" x2="300" y1="14" y2="62" className="bars__stop" />
      <text x="214" y="59" className="bars__label bars__label--accent">
        stops here
      </text>
    </svg>
  )
}

/** The three-peak mountain snowflake symbol, drawn simply. */
function SymbolArt() {
  const flake = [0, 60, 120].map((a) => {
    const r = (a * Math.PI) / 180
    const dx = Math.cos(r) * 9
    const dy = Math.sin(r) * 9
    return <line key={a} x1={40 - dx} y1={44 - dy} x2={40 + dx} y2={44 + dy} />
  })
  return (
    <svg className="symbol" viewBox="0 0 80 64" role="img" aria-label="Three-peak mountain with a snowflake">
      <path d="M4 60 L22 24 L30 36 L40 14 L50 34 L58 24 L76 60 Z" />
      <g className="symbol__flake">{flake}</g>
    </svg>
  )
}

/** A strip of months with the Calgary winter tire season marked, and today. */
function Season() {
  const months = ['Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul']
  // position in "months since Aug 1", using each month's real length
  const pos = (m: number, d: number) => {
    const days = new Date(2026, m + 1, 0).getDate()
    return ((m - 7 + 12) % 12) + (d - 1) / days
  }
  const now = new Date()
  const today = pos(now.getMonth(), now.getDate())
  const on = pos(9, 15) // Oct 15
  const off = pos(3, 15) // Apr 15
  const pct = (x: number) => `${(x / 12) * 100}%`
  return (
    <div className="season" role="img" aria-label="Winter tire season in Calgary: mid-October to mid-April">
      <div className="season__band" style={{ left: pct(on), width: pct(off - on) }}>
        <span>Winter tires on</span>
      </div>
      <div className={`season__today ${today > 10.5 ? 'season__today--end' : ''}`} style={{ left: pct(today) }}>
        <span>today</span>
      </div>
      <div className="season__months">
        {months.map((m) => (
          <span key={m}>{m}</span>
        ))}
      </div>
    </div>
  )
}
