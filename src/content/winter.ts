/**
 * Winter tire guide data. Everything here is a dated snapshot with a source link: the page shows the
 * dates and never presents a price as a live quote. Update `PRICES_CHECKED` whenever prices are re-checked.
 */

export type Quadrant = 'NW' | 'NE' | 'SW' | 'SE'

export type Source = { label: string; url: string }

export const SOURCES = {
  trac: { label: 'Tire and Rubber Association of Canada', url: 'https://www.tracanada.ca/wintertirevideos/whatyoushouldknow.html' },
  tc: { label: 'Transport Canada', url: 'https://tc.canada.ca/en/corporate-services/transparency/briefing-documents-transport-canada/20191120/winter-tires' },
  bc: { label: 'Road Safety at Work (BC)', url: 'https://roadsafetyatwork.ca/winter-driving-safety/winter-tires/' },
  saaq: { label: 'SAAQ (Quebec)', url: 'https://saaq.gouv.qc.ca/en/road-safety/modes-transportation/automobile/maintenance-safety/winter-preparation' },
  ontario: { label: 'Government of Ontario', url: 'https://news.ontario.ca/en/release/33592' },
  mpi: { label: 'Manitoba Public Insurance', url: 'https://www.mpi.mb.ca/mpi-helping-manitobans-save-money-on-dedicated-winter-tires/' },
  ratesca: { label: 'rates.ca', url: 'https://rates.ca/guides/car-insurance/winter-tire-car-insurance-discount' },
  prince: { label: 'Prince Tires, Calgary', url: 'https://princetires.ca/blogs/news/best-winter-tires-calgary-2027' },
  kal: { label: 'Kal Tire', url: 'https://www.kaltire.com/en/tires/winter-tires/' },
  fourtires: { label: '4tires.ca', url: 'https://www.4tires.ca/search/tires/winter/205-55-R16' },
  postal: { label: 'Canadian postal codes: T', url: 'https://en.wikipedia.org/wiki/List_of_postal_codes_of_Canada:_T' },
} satisfies Record<string, Source>

// ------------------------------------------------------------------ provinces

export type ProvinceRule = {
  name: string
  /** One-line verdict shown in big type. */
  verdict: string
  detail: string
  source?: Source
  /** true when winter tires are legally required at some point. */
  required?: boolean
}

const QC: ProvinceRule = {
  name: 'Quebec',
  required: true,
  verdict: 'Required by law from December 1 to March 15.',
  detail: 'All four tires must be winter tires with the mountain-and-snowflake symbol (studded tires also count). Studs are allowed from October 15 to May 1.',
  source: SOURCES.saaq,
}
const ON: ProvinceRule = {
  name: 'Ontario',
  verdict: 'Not required, but insurers must offer a discount.',
  detail: 'Since 2016, insurers in Ontario have to offer a winter tire discount, usually 2 to 5%. You normally have to tell them you have them.',
  source: SOURCES.ontario,
}

export const PROVINCES: Record<string, ProvinceRule> = {
  T: {
    name: 'Alberta',
    verdict: 'Not required by law in Alberta.',
    detail:
      'Some insurers give a small discount (often 2 to 5%) if you tell them you have winter tires, so ask yours. Banff and Jasper national parks require winter tires or chains from November 1 to March 31.',
    source: SOURCES.ratesca,
  },
  V: {
    name: 'British Columbia',
    required: true,
    verdict: 'Required on most highways from October 1 to April 30.',
    detail: 'Signed highways need tires with the mountain-and-snowflake symbol or M+S, with at least 3.5 mm of tread. Some routes end on March 31. The fine is $121.',
    source: SOURCES.bc,
  },
  G: QC,
  H: QC,
  J: QC,
  K: ON,
  L: ON,
  M: ON,
  N: ON,
  P: ON,
  R: {
    name: 'Manitoba',
    verdict: 'Not required, but MPI will lend you the money.',
    detail: 'Manitoba Public Insurance offers a loan of up to $2,000 for winter tires, repaid over 1 to 4 years. Since October 1, 2026, only tires with the mountain-and-snowflake symbol qualify.',
    source: SOURCES.mpi,
  },
  S: { name: 'Saskatchewan', verdict: 'No provincial winter tire law that we know of.', detail: 'Check with your insurer about a discount.' },
  A: { name: 'Newfoundland and Labrador', verdict: 'No provincial winter tire law that we know of.', detail: 'Check with your insurer about a discount.' },
  B: { name: 'Nova Scotia', verdict: 'No provincial winter tire law that we know of.', detail: 'Check with your insurer about a discount.' },
  C: { name: 'Prince Edward Island', verdict: 'No provincial winter tire law that we know of.', detail: 'Check with your insurer about a discount.' },
  E: { name: 'New Brunswick', verdict: 'No provincial winter tire law that we know of.', detail: 'Check with your insurer about a discount.' },
  X: { name: 'Northwest Territories or Nunavut', verdict: 'No territorial winter tire law that we know of.', detail: 'You probably already know you need them.' },
  Y: { name: 'Yukon', verdict: 'No territorial winter tire law that we know of.', detail: 'You probably already know you need them.' },
}

// ------------------------------------------------------------------ Calgary postal areas

/**
 * Calgary forward sortation areas (first three characters of the postal code) and the quadrant(s) they
 * fall in. Neighbourhoods from Canada Post's list; quadrants from the street addresses of those
 * neighbourhoods. Codes that straddle Centre Street or Memorial Drive get two.
 */
export const CALGARY_FSA: Record<string, { quadrants: Quadrant[]; places: string }> = {
  T1Y: { quadrants: ['NE'], places: 'Rundle, Whitehorn, Monterey Park' },
  T2A: { quadrants: ['SE', 'NE'], places: 'Penbrooke Meadows, Marlborough' },
  T2B: { quadrants: ['SE'], places: 'Forest Lawn, Dover, Erin Woods' },
  T2C: { quadrants: ['SE'], places: 'Lynnwood Ridge, Ogden, Foothills Industrial' },
  T2E: { quadrants: ['NE'], places: 'Bridgeland, Greenview, the airport' },
  T2G: { quadrants: ['SE', 'SW'], places: 'Inglewood, Chinatown, Victoria Park' },
  T2H: { quadrants: ['SE'], places: 'Highfield, Burns Industrial' },
  T2J: { quadrants: ['SE'], places: 'Queensland, Lake Bonavista, Willow Park, Acadia' },
  T2K: { quadrants: ['NW', 'NE'], places: 'Thorncliffe, Tuxedo Park' },
  T2L: { quadrants: ['NW'], places: 'Brentwood, Collingwood, Nose Hill' },
  T2M: { quadrants: ['NW'], places: 'Mount Pleasant, Capitol Hill, Banff Trail' },
  T2N: { quadrants: ['NW'], places: 'Kensington, Parkdale, University' },
  T2P: { quadrants: ['SW', 'SE'], places: 'Downtown' },
  T2R: { quadrants: ['SW', 'SE'], places: 'Connaught, Victoria Park' },
  T2S: { quadrants: ['SW'], places: 'Elbow Park, Britannia, Mission' },
  T2T: { quadrants: ['SW'], places: 'Altadore, Bankview, Richmond' },
  T2V: { quadrants: ['SW'], places: 'Oakridge, Haysboro, Kingsland' },
  T2W: { quadrants: ['SW'], places: 'Braeside, Cedarbrae, Woodbine' },
  T2X: { quadrants: ['SE'], places: 'Midnapore, Sundance' },
  T2Y: { quadrants: ['SW'], places: 'Millrise, Somerset, Bridlewood, Evergreen' },
  T2Z: { quadrants: ['SE'], places: 'Douglas Glen, McKenzie Lake, Copperfield' },
  T3A: { quadrants: ['NW'], places: 'Dalhousie, Edgemont, Hamptons' },
  T3B: { quadrants: ['NW'], places: 'Montgomery, Bowness, Silver Springs' },
  T3C: { quadrants: ['SW'], places: 'Rosscarrock, Westgate, Shaganappi' },
  T3E: { quadrants: ['SW'], places: 'Lakeview, Glendale, Killarney, Glamorgan' },
  T3G: { quadrants: ['NW'], places: 'Hawkwood, Arbour Lake, Citadel, Royal Oak' },
  T3H: { quadrants: ['SW'], places: 'Discovery Ridge, Signal Hill, West Springs' },
  T3J: { quadrants: ['NE'], places: 'Martindale, Taradale, Saddle Ridge' },
  T3K: { quadrants: ['NW', 'NE'], places: 'Sandstone, Beddington, Harvest Hills, Panorama Hills' },
  T3L: { quadrants: ['NW'], places: 'Tuscany, Scenic Acres' },
  T3M: { quadrants: ['SE'], places: 'Cranston, Auburn Bay, Mahogany' },
  T3N: { quadrants: ['NE'], places: 'northeast Calgary' },
  T3P: { quadrants: ['NW'], places: 'Symons Valley' },
  T3R: { quadrants: ['NW'], places: 'northwest Calgary' },
  T3S: { quadrants: ['SE'], places: 'southeast Calgary' },
}

/** Towns close enough that a Calgary shop is a reasonable drive, and which side of the city they face. */
export const NEAR_CALGARY: Record<string, { town: string; quadrants: Quadrant[] }> = {
  T4A: { town: 'Airdrie', quadrants: ['NE', 'NW'] },
  T4B: { town: 'Airdrie', quadrants: ['NE', 'NW'] },
  T4C: { town: 'Cochrane', quadrants: ['NW'] },
  T1X: { town: 'Chestermere', quadrants: ['NE', 'SE'] },
  T1S: { town: 'Okotoks', quadrants: ['SE', 'SW'] },
  T1P: { town: 'Strathmore', quadrants: ['NE', 'SE'] },
}

// ------------------------------------------------------------------ shops

export type Shop = { chain: string; name: string; address: string; quadrant: Quadrant }

const kal = (name: string, address: string): Shop => ({ chain: 'Kal Tire', name: `Kal Tire ${name}`, address, quadrant: address.slice(-2) as Quadrant })

export const SHOPS: Shop[] = [
  { chain: 'Prince Tires', name: 'Prince Tires SW', address: '111 42 Ave SW', quadrant: 'SW' },
  { chain: 'Prince Tires', name: 'Prince Tires NE', address: '3928 Edmonton Trail NE, Unit 101', quadrant: 'NE' },
  { chain: 'Costco', name: 'Costco East Calgary', address: '75 East Hills Blvd SE', quadrant: 'SE' },
  { chain: 'Costco', name: 'Costco North Calgary', address: '2853 32 St NE', quadrant: 'NE' },
  { chain: 'Costco', name: 'Costco South Calgary', address: '99 Heritage Gate SE', quadrant: 'SE' },
  { chain: 'Costco', name: 'Costco NW Calgary', address: '11588 Sarcee Trail NW', quadrant: 'NW' },
  kal('Douglasdale', '11488 24 St SE'),
  kal('East Lake', '10999 40 St SE'),
  kal('Shawnessy', '360 Shawville Blvd SE'),
  kal('Willow Park', '9950 Macleod Trail SE'),
  kal('Deerfoot Meadows', '7373 11 St SE'),
  kal('Chinook', '6607 Macleod Trail SW'),
  kal('Foothills', '5375 68 Ave SE'),
  kal('Stanley Park', '4704 Macleod Trail SW'),
  kal('Manchester', '404 42 Ave SE'),
  kal('Vista Heights', '2363 20 Ave NE'),
  kal('North Hill', '1620 14 Ave NW'),
  kal('Horizon', '3314 32 St NE'),
  kal('Highland Park', '3712 Edmonton Trail NE'),
  kal('Crowfoot', '155 Crowfoot Way NW'),
  kal('Creekside', '12330 Symons Valley Rd NW'),
  kal('Deer Valley', '14947 Deer Ridge Dr SE'),
]

// ------------------------------------------------------------------ prices

export const PRICES_CHECKED = '2026-12-01'

export type TireSize = { id: string; label: string; fits: string }

export const SIZES: TireSize[] = [
  { id: '205/55R16', label: '205/55 R16', fits: 'a common size on compact cars' },
  { id: '225/65R17', label: '225/65 R17', fits: 'a common size on compact SUVs' },
  { id: '265/70R17', label: '265/70 R17', fits: 'a common size on full-size pickups' },
]

export type Price = {
  model: string
  /** Size id from SIZES. */
  size: string
  /** Exact size as the seller lists it, when it differs (LT = light truck). */
  exact?: string
  perTire: number
  seller: string
  where: 'calgary' | 'online'
  /** When the seller last updated the price, if they say. */
  updated: string
  note?: string
  source: Source
}

export const PRICES: Price[] = [
  // Prince Tires (two Calgary stores). Per tire, before install and GST. Updated by the shop on 2026-11-04.
  { model: 'Kumho WinterCraft WP72', size: '205/55R16', perTire: 171.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Cooper Endeavor Snow Claw', size: '225/65R17', perTire: 191.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Kumho WinterCraft WS71', size: '225/65R17', perTire: 192.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Toyo Observe GSi-6 LS', size: '225/65R17', perTire: 216.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'General Altimax Arctic X', size: '225/65R17', perTire: 232.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Bridgestone Blizzak IcePeak', size: '225/65R17', perTire: 242.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Michelin X-Ice Snow+', size: '225/65R17', perTire: 256.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Cooper Discoverer Snow Claw', size: '265/70R17', exact: 'LT265/70R17', perTire: 292.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Bridgestone Blizzak IcePeak', size: '265/70R17', perTire: 302.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Toyo Open Country WLT1', size: '265/70R17', exact: 'LT265/70R17', perTire: 304.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  { model: 'Firestone Winterforce LT', size: '265/70R17', exact: 'LT265/70R17', perTire: 334.99, seller: 'Prince Tires', where: 'calgary', updated: '2026-11-04', source: SOURCES.prince },
  // 4tires.ca: online, ships from Quebec. You pay a local shop to mount them.
  {
    model: 'Zeta ZMAX Ice Pioneer 868',
    size: '205/55R16',
    perTire: 71.99,
    seller: '4tires.ca',
    where: 'online',
    updated: '2026-12-01',
    note: 'Budget import brand with few independent tests.',
    source: SOURCES.fourtires,
  },
  { model: 'Praxent Frostora PW', size: '205/55R16', perTire: 74.99, seller: '4tires.ca', where: 'online', updated: '2026-12-01', note: 'Budget import brand with few independent tests.', source: SOURCES.fourtires },
  { model: 'Westlake SW606', size: '205/55R16', perTire: 94.6, seller: '4tires.ca', where: 'online', updated: '2026-12-01', source: SOURCES.fourtires },
  { model: 'Sailun Ice Blazer WSL2', size: '205/55R16', perTire: 103.71, seller: '4tires.ca', where: 'online', updated: '2026-12-01', source: SOURCES.fourtires },
  { model: 'Hankook Winter i*cept iZ3', size: '205/55R16', perTire: 152.33, seller: '4tires.ca', where: 'online', updated: '2026-12-01', source: SOURCES.fourtires },
  { model: 'Firestone Winterforce 2', size: '205/55R16', perTire: 169.99, seller: '4tires.ca', where: 'online', updated: '2026-12-01', source: SOURCES.fourtires },
  { model: 'Michelin X-Ice Snow+', size: '205/55R16', perTire: 237.95, seller: '4tires.ca', where: 'online', updated: '2026-12-01', source: SOURCES.fourtires },
]

/** "From" prices that are not tied to a size: useful as a floor, not as a quote. */
export const STARTING_AT: { model: string; perTire: number; seller: string; note: string; source: Source }[] = [
  { model: 'RoadX RXFrost FX11', perTire: 95.69, seller: 'Kal Tire', note: 'sale price, smallest size', source: SOURCES.kal },
  { model: 'Sumitomo Ice Edge', perTire: 110.0, seller: 'Kal Tire', note: 'sale price, smallest size', source: SOURCES.kal },
  { model: 'Cooper Endeavor Snow Claw', perTire: 139.99, seller: 'Prince Tires', note: 'smallest size', source: SOURCES.prince },
  { model: 'Nokian Hakkapeliitta R5', perTire: 153.5, seller: 'Kal Tire', note: 'sale price, smallest size', source: SOURCES.kal },
  { model: 'Firestone Winterforce 2', perTire: 167.99, seller: 'Prince Tires', note: 'smallest size', source: SOURCES.prince },
]

export const EXTRA_COSTS = [
  { what: 'Mounting and balancing on your own wheels', cost: 'from $30 per tire', source: SOURCES.prince },
  { what: 'Seasonal swap if they are already on wheels', cost: '$15 per tire ($20 for trucks)', source: SOURCES.prince },
  { what: 'A set of four steel winter wheels', cost: 'about $280 to $400', source: { label: 'Cansumer', url: 'https://cansumer.ca/winter-tires-cost/' } },
  { what: 'Tire pressure sensors for a second set of wheels', cost: 'about $35 to $75 each', source: { label: 'APA', url: 'https://www.apa.ca/en/infos-and-tools/winter-tires-ratings/' } },
]
