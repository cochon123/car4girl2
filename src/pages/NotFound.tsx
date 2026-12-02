import { Link } from 'react-router'

export function NotFound() {
  return (
    <main style={{ minHeight: '100svh', display: 'grid', placeItems: 'center', textAlign: 'center', padding: '120px 16px' }}>
      <div>
        <p className="kicker">404</p>
        <h1 style={{ fontSize: 'clamp(48px, 10vw, 120px)', margin: '16px 0 20px' }}>Page not found</h1>
        <p style={{ color: 'var(--muted)', marginBottom: 28 }}>We couldn’t find that page. It may have moved.</p>
        <Link to="/" className="btn btn--candy">
          Back to the start
        </Link>
      </div>
    </main>
  )
}
