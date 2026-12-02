import { Link } from 'react-router'
import { LESSONS } from '../content/lessons'
import { Wordmark } from './Nav'

export function Footer() {
  return (
    <footer className="footer">
      <div className="footer__brand">
        <Wordmark />
        <p>Free 3D lessons on how your car works, for people who are new to it.</p>
      </div>
      <nav className="footer__links" aria-label="All lessons">
        {LESSONS.map((l) => (
          <Link key={l.slug} to={`/learn/${l.slug}`}>
            <span className="mono">{l.num}</span> {l.short}
          </Link>
        ))}
        <Link to="/winter">Winter tires near you</Link>
      </nav>
      <p className="footer__fine">
        A learning resource, not a repair manual: your owner’s manual always wins, and when something feels wrong, a good mechanic will happily explain. Tire prices on the
        winter page are a dated snapshot, not quotes, and we earn nothing from any shop.
      </p>
    </footer>
  )
}
