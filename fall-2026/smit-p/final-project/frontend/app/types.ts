// Shapes returned by the backend's /api/trips endpoints (backend/waypoint/trips.py).

export type PriceFact = {
  kind: "price"; amount: number | null; currency: string; status: "ok" | "unavailable";
  basis?: string; source: string; url?: string | null; retrieved_on: string; raw?: string | null;
  assumption?: boolean; estimate?: boolean;
};
export type HoursFact = {
  kind: "hours"; date?: string; status?: "open" | "closed" | "unknown"; open?: string | null; close?: string | null;
  windows?: string[][] | null; caveat?: string | null; reason?: string | null; raw?: string | null;
  source: string; url?: string | null; retrieved_on: string;
};
export type Fact = PriceFact | HoursFact;

export type Block = {
  id: string; slot: string; start: string; end: string; place: string; area: string | null;
  place_id: string; kind: string | null; lat: number | null; lon: number | null; url?: string | null;
  summary?: string; cost_fact: string; hours_fact: string; fixed: boolean;
};
export type Day = { day: number; date: string; area: string | null; blocks: Block[]; travel_note?: string };
export type Plan = {
  trip_id: string; currency: string; engine: string; origin: string; destination: string;
  transport: { mode: string; cost_fact: string; round_trip: boolean };
  lodging: { nights: number; nightly_fact: string; name: string | null; place_id: string | null; rooms: number };
  days: Day[]; facts: Record<string, Fact>; notes: string[];
};
export type Issue = { code: string; level: "error" | "warning"; where: string | number | null; detail?: string };
export type BudgetLine = { label: string; fact: string; amount: number | null; status: string; unit?: string | null };
export type Budget = {
  currency: string; lines: BudgetLine[]; all_lines: BudgetLine[]; total: number; incomplete: boolean;
  unpriced: string[]; budget: number; remaining: number; scope: string;
};
export type TransportOption = {
  mode: string; door_to_door_h: number | null; distance_km?: number; drive_days_each_way?: number;
  time_basis?: string; sensible?: boolean; note?: string; source?: string; url?: string; retrieved_on?: string;
  price: { status: string; usd?: number; basis?: string; reason?: string; assumption?: boolean };
  fares?: Fare[]; departure_airports?: Airport[]; arrival_airports?: Airport[];
  price_insights?: { lowest_price?: number; price_level?: string; typical_price_range?: number[] };
  google_flights_url?: string; retrieved_at?: string; arrival_local?: string; chosen_fare?: number;
};
export type Airport = { iata: string; name: string; city: string; country: string; km: number };
export type Fare = {
  price: number; group: string; airlines: string[]; stops: number; total_minutes: number | null;
  depart: string; arrive: string; from: string; to: string;
  legs: { airline: string; flight_number: string; from: string; depart: string; to: string; arrive: string; minutes: number }[];
  layovers: { airport: string; minutes: number; overnight: boolean }[];
};
export type WeatherDay = { date: string; observed_date: string | null; tmax_c: number | null; tmin_c: number | null;
  precip_mm: number | null; precip_prob_pct: number | null };
export type Passage = { heading: string; text: string; page: string; revid: number; url: string; retrieved_on: string; score: number };
export type BeforeYouGo = {
  weather: { kind: string; source: string; url: string; retrieved_on: string; days: WeatherDay[] } | null;
  packing: { item: string; why: string }[];
  advance_bookings: { day: number; place: string; quote: string; source: string; url: string }[];
  local_transport: Passage[]; stay_safe: Passage[];
  events: EventItem[];
  events_status: string; documents: string[];
};
export type Source = { what: string; source: string; url: string; retrieved_on: string };
export type ErrorRec = { part: string; error: string; message: string; source?: string | null };
export type Decision = {
  gate_id: string; status: string; by: string; at: string; sha256: string; seen_sha256: string;
  day: number; request: string; detail?: string;
};
export type TraceStep = { step: number; tool?: string; status: string; errors?: Issue[] };
export type Run = { kind: string; engine: string; status: string | null; trace?: TraceStep[]; error?: string;
  fallback?: string; day?: number; request?: string; usage?: { model?: string; input_tokens: number; output_tokens: number; calls: number } | null };
export type Place = { name: string; admin1?: string; country?: string; country_code?: string; lat: number; lon: number; timezone?: string };

export type TripInput = {
  origin: string; destination: string; start_date: string; end_date: string; travelers: number; budget: number; currency: string;
  pace: "relaxed" | "moderate" | "packed"; interests: string[]; transport_mode: "auto" | "flight" | "drive";
  mpg: number; gas_usd_per_gal: number;
};
export type Hotel = {
  id: string; name: string; type: string; description?: string | null; per_night: number; total: number | null;
  lat: number; lon: number; rating: number | null; reviews: number | null; stars: number | null;
  location_rating?: number | null; image: string | null; link: string | null; check_in_time?: string | null;
  check_out_time?: string | null; amenities: string[]; km_to_stops?: number;
};
export type Hotels = { options: Hotel[]; check_in: string; check_out: string; nights: number; adults_per_room: number;
  google_hotels_url: string | null; retrieved_at: string };

export type TripView = {
  trip_id: string; version: number; trip: TripInput & { budget: { amount: number; scope: string; entered?: BudgetEntered | null } };
  plan: Plan; budget: Budget; issues: Issue[]; transport_options: TransportOption[];
  destination: Place; origin: Place | null; before_you_go: BeforeYouGo; sources: Source[]; errors: ErrorRec[];
  history: Decision[]; runs: Run[]; claude_available: boolean;
  banner?: { url: string; page: string; artist: string; license: string; file: string } | null;
  hotels?: Hotels | null;
};
export type Health = { ok: boolean; claude: boolean; optional_keys: Record<string, boolean> };
export type DayDiff = {
  added: string[]; removed: string[]; modified: string[];
  detail: Record<string, { before: Block | null; after: Block | null }>;
};
export type Proposal = {
  status: string; engine?: string; message?: string; trace?: TraceStep[];
  gate_id?: string; sha256?: string;
  diff?: { changed_days: number[]; days: Record<string, DayDiff>; shared: string[] };
  proposed_plan?: Plan; checks?: Issue[]; budget_before?: Budget; budget_after?: Budget;
};
export type EventItem = {
  name: string; date?: string; first_date?: string; last_date?: string; when?: string; time?: string | null;
  venue?: string; type?: string; price_min?: number | null; currency?: string | null; url?: string;
  ticket_sellers?: string[]; notable?: boolean; notable_reason?: string;
};

export type BudgetEntered = { amount: number; currency: string; rate_to_usd: number; rate_date: string; source: string; url: string };
