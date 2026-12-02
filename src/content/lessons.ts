export type LessonMeta = {
  slug: string
  num: string
  title: string
  short: string
  blurb: string
  minutes: number
  accent: string
  skill: string
}

export const LESSONS: LessonMeta[] = [
  {
    slug: 'engine',
    num: '01',
    title: 'How an engine works',
    short: 'Engine',
    blurb: 'One cylinder, four strokes: it pulls in air and fuel, squeezes it, burns it and pushes the exhaust out. Scrub through it as slowly as you like.',
    minutes: 6,
    accent: '#de4a22',
    skill: 'The 4-stroke cycle',
  },
  {
    slug: 'under-the-hood',
    num: '02',
    title: 'The 5-minute hood check',
    short: 'Under the hood',
    blurb: 'Open the hood and find what you can check without tools: oil, coolant, brake fluid, washer fluid, the battery and the air filter.',
    minutes: 8,
    accent: '#de4a22',
    skill: 'Check your fluids',
  },
  {
    slug: 'tires',
    num: '03',
    title: 'Reading your tires',
    short: 'Tires',
    blurb: 'The code on the sidewall gives the size, load, speed rating and age. Decode it, check the tread with a coin and set the pressure.',
    minutes: 7,
    accent: '#de4a22',
    skill: 'Size, tread and pressure',
  },
  {
    slug: 'brakes',
    num: '04',
    title: 'How brakes work',
    short: 'Brakes',
    blurb: 'Press the pedal and follow the fluid to the pads, which squeeze the disc and turn speed into heat.',
    minutes: 5,
    accent: '#de4a22',
    skill: 'When brakes need service',
  },
  {
    slug: 'dashboard',
    num: '05',
    title: 'Dashboard warning lights',
    short: 'Dashboard lights',
    blurb: 'Red means stop soon, amber means book a check, green and blue are information. Then a short quiz.',
    minutes: 5,
    accent: '#de4a22',
    skill: 'Read the warning lights',
  },
  {
    slug: 'flat-tire',
    num: '06',
    title: 'Changing a flat tire',
    short: 'Flat tire',
    blurb: 'Where the jack goes, what order to loosen the nuts in, and how to tighten them in a star pattern. Practise here before you need it.',
    minutes: 9,
    accent: '#de4a22',
    skill: 'Fit the spare safely',
  },
]

export const lessonBySlug = (slug: string) => LESSONS.find((l) => l.slug === slug)
export const nextLesson = (slug: string) => {
  const i = LESSONS.findIndex((l) => l.slug === slug)
  return LESSONS[(i + 1) % LESSONS.length]
}
