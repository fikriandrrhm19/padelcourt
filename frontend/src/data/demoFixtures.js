/**
 * FICTIONAL DEMO FIXTURES FOR PHASE 1 UI PREVIEW ONLY.
 *
 * All venue names, addresses, prices, schedules, and sample booking rows below
 * are synthetic placeholder data - NOT real businesses, bookings, or payments.
 * Replace entirely with FastAPI / PostgreSQL responses during Phase 6 integration.
 */

export const DEMO_DAY_NAMES = Object.freeze([
  'Senin',
  'Selasa',
  'Rabu',
  'Kamis',
  'Jumat',
  'Sabtu',
  'Minggu',
])

function buildStandardSchedule(openTime = '07:00', closeTime = '22:00', closedDays = []) {
  return DEMO_DAY_NAMES.map((dayName, dayOfWeek) => {
    const isClosed = closedDays.includes(dayOfWeek)
    return {
      day_of_week: dayOfWeek,
      day_name: dayName,
      is_closed: isClosed,
      open_time: isClosed ? null : openTime,
      close_time: isClosed ? null : closeTime,
    }
  })
}

export const DEMO_VENUES = [
  {
    id: 1,
    name: 'Contoh Venue A - Kemang Selatan',
    area: 'Jakarta Selatan',
    address: 'Jl. Contoh Raya No. 10 (Data Fiktif), Jakarta Selatan',
    description: 'Contoh venue padel dalam ruangan berdinding kaca dengan pencahayaan standar permainan.',
    is_active: true,
    starting_rate: 250000,
    active_court_count: 2,
  },
  {
    id: 2,
    name: 'Contoh Venue B - Senayan Barat',
    area: 'Jakarta Pusat',
    address: 'Jl. Contoh Olahraga No. 24 (Data Fiktif), Jakarta Pusat',
    description: 'Contoh venue padel semi-terbuka dengan pagar mesh logam dan rumput sintetis khusus padel.',
    is_active: true,
    starting_rate: 300000,
    active_court_count: 2,
  },
  {
    id: 3,
    name: 'Contoh Venue C - Kelapa Gading',
    area: 'Jakarta Utara',
    address: 'Jl. Contoh Boulevard No. 8 (Data Fiktif), Jakarta Utara',
    description: 'Contoh venue padel lingkungan untuk sesi bermain santai 1-4 jam penuh.',
    is_active: true,
    starting_rate: 220000,
    active_court_count: 1,
  },
]

export const DEMO_COURTS = [
  {
    id: 101,
    venue_id: 1,
    name: 'Court 1 - Indoor Glass',
    description: 'Contoh lapangan indoor berdinding kaca.',
    is_active: true,
    pricing: { weekday: 250000, weekend: 320000 },
    operating_hours: buildStandardSchedule('07:00', '22:00'),
  },
  {
    id: 102,
    venue_id: 1,
    name: 'Court 2 - Panoramic',
    description: 'Contoh lapangan kaca panoramik standar.',
    is_active: true,
    pricing: { weekday: 280000, weekend: 350000 },
    operating_hours: buildStandardSchedule('08:00', '22:00'),
  },
  {
    id: 201,
    venue_id: 2,
    name: 'Court A - Covered Glass',
    description: 'Contoh lapangan semi-indoor berkanopi.',
    is_active: true,
    pricing: { weekday: 300000, weekend: 380000 },
    operating_hours: buildStandardSchedule('07:00', '23:00'),
  },
  {
    id: 202,
    venue_id: 2,
    name: 'Court B - Practice',
    description: 'Contoh lapangan latihan (nonaktif untuk uji badge).',
    is_active: false,
    pricing: { weekday: 260000, weekend: 330000 },
    operating_hours: buildStandardSchedule('09:00', '21:00', [0]),
  },
  {
    id: 301,
    venue_id: 3,
    name: 'Court 1 - Outdoor Mesh',
    description: 'Contoh lapangan padel berpagar mesh dan kaca.',
    is_active: true,
    pricing: { weekday: 220000, weekend: 290000 },
    operating_hours: buildStandardSchedule('07:00', '22:00'),
  },
]

export const DEMO_SAMPLE_BOOKINGS = [
  {
    id: 9001,
    booking_code: 'PDL-DEMO01-A1B2C3',
    venue_id: 1,
    venue_name: 'Contoh Venue A - Kemang Selatan',
    court_id: 101,
    court_name: 'Court 1 - Indoor Glass',
    customer_name: 'Pelanggan Contoh 1',
    start_at: '2027-01-15T10:00:00Z',
    end_at: '2027-01-15T12:00:00Z',
    duration_hours: 2,
    hourly_rate_snapshot: 250000,
    total_price: 500000,
    status: 'pending',
    cancellation_note: null,
    payment: {
      total_amount: 500000,
      deposit_amount: 150000,
      amount_paid: 0,
      status: 'unpaid',
      payment_note: null,
    },
  },
  {
    id: 9002,
    booking_code: 'PDL-DEMO02-D4E5F6',
    venue_id: 1,
    venue_name: 'Contoh Venue A - Kemang Selatan',
    court_id: 102,
    court_name: 'Court 2 - Panoramic',
    customer_name: 'Pelanggan Contoh 2',
    start_at: '2027-01-16T02:00:00Z',
    end_at: '2027-01-16T04:00:00Z',
    duration_hours: 2,
    hourly_rate_snapshot: 350000,
    total_price: 700000,
    status: 'confirmed',
    cancellation_note: null,
    payment: {
      total_amount: 700000,
      deposit_amount: 210000,
      amount_paid: 210000,
      status: 'deposit_paid',
      payment_note: 'Contoh catatan DP simulasi',
    },
  },
  {
    id: 9003,
    booking_code: 'PDL-DEMO03-G7H8J9',
    venue_id: 1,
    venue_name: 'Contoh Venue A - Kemang Selatan',
    court_id: 101,
    court_name: 'Court 1 - Indoor Glass',
    customer_name: 'Pelanggan Contoh 3',
    start_at: '2026-12-20T03:00:00Z',
    end_at: '2026-12-20T04:00:00Z',
    duration_hours: 1,
    hourly_rate_snapshot: 320000,
    total_price: 320000,
    status: 'completed',
    cancellation_note: null,
    payment: {
      total_amount: 320000,
      deposit_amount: 96000,
      amount_paid: 320000,
      status: 'paid',
      payment_note: 'Contoh catatan lunas simulasi',
    },
  },
]

export function getDemoVenueById(venueId) {
  return DEMO_VENUES.find((venue) => venue.id === Number(venueId)) || null
}

export function getDemoCourtsByVenue(venueId, activeOnly = false) {
  return DEMO_COURTS.filter(
    (court) => court.venue_id === Number(venueId) && (!activeOnly || court.is_active),
  )
}

export function getDemoCourtById(courtId) {
  return DEMO_COURTS.find((court) => court.id === Number(courtId)) || null
}

/**
 * Build whole-hour demo slots for a local YYYY-MM-DD date in Asia/Jakarta.
 * Deterministically marks sample booked slots for UI testing only.
 */
export function buildDemoSlots(court, localDate) {
  if (!court || !localDate) return { isClosed: true, dayType: 'weekday', hourlyRate: 0, slots: [] }

  const parsed = new Date(`${localDate}T12:00:00+07:00`)
  const jsDay = Number.isNaN(parsed.getTime()) ? 1 : parsed.getUTCDay()
  // Map JS Sun=0..Sat=6 to Mon=0..Sun=6 (D-006)
  const dayOfWeek = (jsDay + 6) % 7
  const dayType = dayOfWeek >= 5 ? 'weekend' : 'weekday'
  const hourlyRate = court.pricing[dayType]
  const schedule = court.operating_hours.find((row) => row.day_of_week === dayOfWeek)

  if (!schedule || schedule.is_closed || !schedule.open_time || !schedule.close_time) {
    return { isClosed: true, dayType, hourlyRate, slots: [] }
  }

  const openHour = Number(schedule.open_time.slice(0, 2))
  const closeHour = Number(schedule.close_time.slice(0, 2))
  const bookedHours = [10, 19]
  const slots = []

  for (let hour = openHour; hour < closeHour; hour += 1) {
    const startLabel = `${String(hour).padStart(2, '0')}:00`
    const endLabel = `${String(hour + 1).padStart(2, '0')}:00`
    const isBooked = bookedHours.includes(hour)
    slots.push({
      start_at: `${localDate}T${startLabel}:00+07:00`,
      end_at: `${localDate}T${endLabel}:00+07:00`,
      local_start: startLabel,
      local_end: endLabel,
      available: !isBooked,
      reason: isBooked ? 'booked' : null,
    })
  }

  return { isClosed: false, dayType, hourlyRate, slots }
}
