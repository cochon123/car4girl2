import { CALGARY_FSA, NEAR_CALGARY, PROVINCES, type ProvinceRule, type Quadrant } from '../content/winter'

export type Place =
  | { kind: 'invalid'; reason: string }
  | {
      kind: 'ok'
      /** First three characters, upper case, e.g. "T2N". */
      fsa: string
      province: ProvinceRule
      /** Calgary itself, a town next to it, or anywhere else. */
      area: { kind: 'calgary'; quadrants: Quadrant[]; places: string } | { kind: 'near'; town: string; quadrants: Quadrant[] } | { kind: 'elsewhere' }
    }

// Canada Post never uses D, F, I, O, Q, U in postal codes, nor W or Z as the first letter.
const FSA_RE = /^[ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z]$/

/** Reads a full postal code ("T2N 1N4") or just its first three characters. Runs in the browser only. */
export function parsePostal(raw: string): Place {
  const clean = raw.toUpperCase().replace(/[^A-Z0-9]/g, '')
  if (clean.length < 3) return { kind: 'invalid', reason: 'Type at least the first three characters, like T2N.' }
  const fsa = clean.slice(0, 3)
  if (!FSA_RE.test(fsa)) return { kind: 'invalid', reason: `${fsa} doesn’t look like a Canadian postal code. They go letter, number, letter.` }
  const province = PROVINCES[fsa[0]]
  if (!province) return { kind: 'invalid', reason: `${fsa} doesn’t look like a Canadian postal code.` }
  const city = CALGARY_FSA[fsa]
  if (city) return { kind: 'ok', fsa, province, area: { kind: 'calgary', ...city } }
  const near = NEAR_CALGARY[fsa]
  if (near) return { kind: 'ok', fsa, province, area: { kind: 'near', ...near } }
  return { kind: 'ok', fsa, province, area: { kind: 'elsewhere' } }
}

const KEY = 'c4g.fsa'

/** Only the first three characters are ever stored, and only if the person asks. */
export function loadFsa(): string {
  try {
    return window.localStorage.getItem(KEY) ?? ''
  } catch {
    return ''
  }
}

export function saveFsa(fsa: string | null) {
  try {
    if (fsa) window.localStorage.setItem(KEY, fsa)
    else window.localStorage.removeItem(KEY)
  } catch {
    /* storage blocked: nothing to do */
  }
}
