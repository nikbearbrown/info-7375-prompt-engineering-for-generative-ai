// Proxa job finder. Pure JS (no DOM), shared by the web app and Node tests.
// Sources: public Greenhouse, Lever and Ashby company boards (JSON, CORS open), and optionally the SimplifyJobs list.

export const DEFAULTS = {
  keywords: 'software engineer',
  location: 'United States',
  roles: 'software engineer, software developer, full stack, fullstack, backend, back end, frontend, front end, web developer, application developer, platform engineer, associate engineer, junior engineer, software development engineer, swe',
  exclude: 'senior, sr., staff, principal, lead, manager, director, head of, architect, vice president, vp, intern, internship, co-op, apprentice, machine learning, ml engineer, data engineer, data scientist, data analyst, research scientist, quality, qa, sdet, test engineer, test automation, solutions engineer, sales engineer, support engineer, field engineer, firmware, embedded, hardware, mechanical, electrical, civil, nurse, technician, recruiter',
  skipCompanies: 'Epic, Palantir',
  hours: 72,
  maxYears: 3,
  usOnly: true,
  skipDefense: true,
  sources: { boards: true, simplify: false },
  boards: 'greenhouse:airbnb, greenhouse:stripe, greenhouse:databricks, greenhouse:datadog, greenhouse:cloudflare, greenhouse:coinbase, greenhouse:discord, greenhouse:dropbox, greenhouse:figma, greenhouse:gitlab, greenhouse:instacart, greenhouse:lyft, greenhouse:pinterest, greenhouse:reddit, greenhouse:robinhood, greenhouse:twilio, greenhouse:verkada, greenhouse:rubrik, greenhouse:asana, greenhouse:brex, greenhouse:carta, greenhouse:chime, greenhouse:duolingo, greenhouse:elastic, greenhouse:mongodb, greenhouse:okta, greenhouse:squarespace, greenhouse:samsara, greenhouse:gusto, greenhouse:affirm, greenhouse:vercel, greenhouse:anthropic, greenhouse:scaleai, greenhouse:liftoff, greenhouse:flexport, greenhouse:fivetran, lever:wealthfront, lever:zoox, greenhouse:toast, greenhouse:klaviyo, greenhouse:doordashusa, greenhouse:nuro, greenhouse:mercury, greenhouse:pagerduty, greenhouse:zscaler, ashby:ramp, ashby:notion, ashby:openai, ashby:linear, ashby:sierra, ashby:benchling, ashby:plaid, ashby:webflow, ashby:vanta, ashby:posthog, ashby:secureframe, ashby:spruceid, ashby:parallel, ashby:cohere, ashby:snowflake, ashby:supabase',
};

const DEFENSE = ["aerojet", "aerospace corporation", "aeroviroment", "aerovironment", "amentum", "anduril", "apex space", "applied intuition federal", "applied physics laboratory", "bae systems", "bespoke technologies", "blue origin", "boeing", "booz allen", "bwx technologies", "caci", "charles stark draper", "cna", "cobham", "collins aerospace", "cubic", "curtiss-wright", "dcs corp", "department of defense", "dlh", "draper", "eagle eye", "epirus", "federal reserve", "firefly aerospace", "frequentis", "gdit", "general atomics", "general dynamics", "grvty", "hadrian", "honeywell aerospace", "honeywell federal", "huntington ingalls", "ida", "impulse space", "institute for defense analyses", "intuitive research", "jacobs", "jet propulsion laboratory", "johns hopkins applied physics", "kbr", "kratos", "l3", "l3harris", "lawrence livermore", "leidos", "lincoln laboratory", "lockheed", "lockheed martin", "los alamos", "m9 solutions", "mantech", "maxar", "mercury systems", "mit lincoln", "mit lincoln laboratory", "mitre", "mitretek", "nasa jpl", "naval nuclear laboratory", "nga", "noblis", "northrop", "northrop grumman", "oak ridge", "palantir", "palladyne", "parsons", "peraton", "planet federal", "pratt & whitney", "pratt and whitney", "raytheon", "relativity space", "riverside research", "rocket lab", "rtx", "saic", "sandia", "saronic", "shield ai", "sierra nevada", "sierra space", "sigma defense", "smx", "space dynamics laboratory", "spacex", "sparksoft", "sri international federal", "stoke space", "str", "textron", "the aerospace corporation", "true anomaly", "two six", "ultra electronics", "ursa major", "us air force", "us army", "us navy", "vannevar", "vantor", "varda", "vectrus", "viasat", "viasat government"];
const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const DEFENSE_RE = new RegExp('(?<![a-z0-9])(' + [...DEFENSE].sort((a, b) => b.length - a.length).map(esc).join('|') + ')(?![a-z0-9])', 'i');
const NON_US = /\b(canada|toronto|vancouver|montreal|ontario|british columbia|india|bangalore|bengaluru|hyderabad|pune|mumbai|gurgaon|chennai|noida|united kingdom|\buk\b|london|ireland|dublin|germany|berlin|munich|france|paris|spain|madrid|barcelona|netherlands|amsterdam|poland|warsaw|krakow|israel|tel aviv|singapore|australia|sydney|melbourne|japan|tokyo|china|beijing|shanghai|brazil|sao paulo|mexico|argentina|colombia|emea|apac|latam|europe|asia|philippines|vietnam|ukraine|romania|portugal|sweden|stockholm|switzerland|zurich|czech|prague|hungary|budapest|turkey|egypt|nigeria|kenya|south africa|dubai|uae|korea|seoul|taiwan|denmark|norway|finland|belgium|austria|italy|milan|rome|estonia|tallinn|greece|athens|latvia|riga|lithuania|vilnius|serbia|belgrade|croatia|zagreb|bulgaria|sofia|slovakia|bratislava|slovenia|ljubljana|luxembourg|iceland|reykjavik|new zealand|auckland|wellington|indonesia|jakarta|malaysia|kuala lumpur|thailand|bangkok|pakistan|karachi|lahore|bangladesh|dhaka|sri lanka|colombo|chile|santiago|peru|lima|uruguay|montevideo|costa rica|saudi|riyadh|qatar|doha|abu dhabi|morocco|ghana|accra|hong kong|scotland|edinburgh|glasgow|england|manchester|belfast|lisbon|porto|copenhagen|oslo|helsinki|brussels|vienna|cairo|lagos|nairobi|cape town|johannesburg|istanbul|ankara|manila|ho chi minh|hanoi|kyiv|kiev|haifa|hamburg|frankfurt|cologne|stuttgart|geneva|lausanne|zug|lyon|rotterdam|eindhoven|the hague|bucharest|cluj|wroclaw|gdansk|calgary|ottawa|waterloo|quebec|guadalajara|monterrey|buenos aires|bogota|medellin|nepal|kathmandu)\b/i;
// US place names in any case; two-letter state codes only in capitals, so "in" or "or" is not a state.
const US_NAME = /\b(united states|usa|u\.s\.|us-remote|remote[ -]?(?:\(|-|,)?\s*us\b|new york|san francisco|seattle|boston|austin|chicago|los angeles|denver|atlanta|us|united states of america|remote us)\b/i;
const US_STATE = /\b(AL|AK|AZ|AR|CA|CO|CT|DE|DC|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)\b/;
const US_HINT = { test: l => US_NAME.test(l) || US_STATE.test(l) };
// C14a: one place for a job listed in several (separated by ";"), a US one first, and how many more.
export function placeLabel(location) {
  const parts = String(location || '').split(';').map(s => s.trim()).filter(Boolean);
  if (!parts.length) return '';
  const first = parts.find(p => US_HINT.test(p)) || parts[0];
  return parts.length > 1 ? `${first} +${parts.length - 1}` : first;
}
const CLEARANCE_RE = /(security clearance|clearance (?:is |will be )?(?:required|needed)|active (?:secret|top secret|ts)\b|\bts\/sci\b|top secret|\bsecret clearance\b|public trust|polygraph|\bdod\b.{0,30}clearance|ability to obtain (?:a |an )?(?:u\.?s\.? )?(?:government |security )?clearance|eligib\w+ (?:to obtain|for) (?:a |an )?(?:security )?clearance|\bsci eligib)/i;
const CITIZEN_RE = /(u\.?s\.? citizen(?:ship|s)?(?: (?:is |are )?(?:required|only|needed))?|citizenship (?:is |will be )?(?:required|needed)|must be (?:a )?(?:u\.?s\.? )?citizen|\bu\.?s\.? persons?\b|\bitar\b|export[- ]control|(?:green card|permanent resident)s? (?:holder )?(?:or|and) (?:u\.?s\.? )?citizens?|citizens? or (?:lawful )?permanent residents?)/i;
const EEO = /(discriminat|regardless of|protected (?:class|status)|equal opportunity|national origin|without regard)/i;
const STAFFING_RE = /(\bour client\b|on behalf of (?:our|a) client|\bstaffing\b|recruiting (?:firm|agency)|recruitment (?:firm|agency)|third[- ]party recruit|\bc2c\b|corp[- ]to[- ]corp|\bw2 contract|contract[- ]to[- ]hire|\bour direct client\b)/i;
const NO_SPONSOR = /(unable to sponsor|not (?:able to )?(?:provide |offer )?sponsor|no (?:visa )?sponsorship|without (?:the )?need (?:for|of) (?:visa )?sponsorship|sponsorship (?:is )?not (?:available|offered|provided))/i;
const YEARS_RE = /(\d{1,2})\s*\+?\s*(?:-|to|–)?\s*(\d{1,2})?\s*\+?\s*years?(?:['’]s)?(?:\s+of)?(?:\s+(?:relevant|related|professional|hands[- ]on|industry|work|full[- ]time|software|engineering|development|programming|backend|experience))*\s*(?:of\s+)?(?:experience|exp\b)/gi;

const list = s => String(s || '').split(',').map(x => x.trim().toLowerCase()).filter(Boolean);
const wordRe = w => new RegExp('(?<![a-z0-9])' + esc(w) + '(?![a-z0-9])', 'i');
export const stripHtml = h => String(h || '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;|&#x27;/g, "'").replace(/&amp;/g, '&')
  .replace(/<\s*(br|\/p|\/li|\/div|\/h\d)\s*\/?>/gi, '\n').replace(/<li[^>]*>/gi, '\n- ').replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&')
  .replace(/[ \t]+/g, ' ').replace(/\n\s*\n\s*\n+/g, '\n\n').trim();
const pretty = t => t.replace(/[-_]/g, ' ').replace(/\d+$/, '').replace(/\b\w/g, c => c.toUpperCase()).trim();

export const dedupeKey = j => [j.company, j.title, (j.location || '').split(/[;,]/)[0]].map(s => String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()).join('|');
function dedupe(jobs) { const seen = new Set(); return jobs.filter(j => { const k = dedupeKey(j); if (seen.has(k)) return false; seen.add(k); return true; }); }

export function makeOpts(o = {}) {
  const x = { ...DEFAULTS, ...o, sources: { ...DEFAULTS.sources, ...(o.sources || {}) } };
  return { ...x, _roles: list(x.roles), _exclude: list(x.exclude).map(wordRe), _skip: list(x.skipCompanies) };
}

// Title, company, location and age checks. Returns '' when the job passes, otherwise the reason.
export function quickReject(j, o) {
  const t = (j.title || '').toLowerCase();
  if (o._roles.length && !o._roles.some(r => t.includes(r))) return 'role';
  if (o._exclude.some(re => re.test(t))) return 'excluded word';
  const co = (j.company || '').toLowerCase();
  if (o._skip.some(s => co === s || co.startsWith(s + ' '))) return 'skipped company';
  if (o.skipDefense && DEFENSE_RE.test(co)) return 'defense employer';
  if (o.usOnly && j.location && NON_US.test(j.location) && !US_HINT.test(j.location)) return 'outside US';
  if (o.hours && j.posted && Date.now() - j.posted > o.hours * 3600e3) return 'too old';
  if (o.hours && !j.posted) return 'no date';
  return '';
}

// Reads the description. Hard problems drop the job; soft ones become flags.
export function screen(j, o) {
  const d = j.description || '';
  const flags = [];
  if (d) {
    if (CLEARANCE_RE.test(d)) return { drop: 'needs security clearance' };
    const cm = d.match(CITIZEN_RE);
    if (cm) { const at = d.indexOf(cm[0]); if (!EEO.test(d.slice(Math.max(0, at - 120), at + 120))) return { drop: 'US citizenship required' }; }
    let minYears = 0;
    for (const m of d.matchAll(YEARS_RE)) { const n = Number(m[1]); if (n > 0 && n < 20) minYears = minYears ? Math.min(minYears, n) : n; }
    if (minYears && o.maxYears && minYears > o.maxYears) return { drop: `asks ${minYears}+ years` };
    if (minYears) flags.push(`${minYears}+ yrs`);
    if (STAFFING_RE.test(d)) flags.push('Agency');
    if (NO_SPONSOR.test(d)) flags.push('No sponsorship');
  }
  if (j.sponsorship && /citizen/i.test(j.sponsorship)) return { drop: 'US citizenship required' };
  if (j.sponsorship && /does not offer/i.test(j.sponsorship)) flags.push('No sponsorship');
  if (/remote/i.test(j.location || '')) flags.push('Remote');
  return { flags };
}

async function getJSON(url, fetchImpl) { const r = await fetchImpl(url); if (!r.ok) throw new Error(`${r.status} ${url}`); return r.json(); }
async function pool(items, n, fn) { const out = []; let i = 0; await Promise.all(Array.from({ length: Math.min(n, items.length) }, async () => { while (i < items.length) { const k = i++; try { out[k] = await fn(items[k]); } catch (e) { out[k] = { error: e.message }; } } })); return out; }

const FETCHERS = {
  async greenhouse(token, f) {
    const d = await getJSON(`https://boards-api.greenhouse.io/v1/boards/${token}/jobs`, f);
    return (d.jobs || []).map(x => ({ source: 'boards', board: 'greenhouse', token, nid: x.id, id: `gh:${token}:${x.id}`, title: x.title, company: x.company_name || pretty(token), location: x.location?.name || '', url: x.absolute_url, posted: Date.parse(x.first_published || x.updated_at) || 0 }));
  },
  async lever(token, f) {
    const d = await getJSON(`https://api.lever.co/v0/postings/${token}?mode=json`, f);
    return (Array.isArray(d) ? d : []).map(x => ({ source: 'boards', board: 'lever', token, id: `lv:${token}:${x.id}`, title: x.text, company: pretty(token), location: x.categories?.location || '', url: x.hostedUrl, posted: x.createdAt || 0, description: [x.descriptionPlain, ...(x.lists || []).map(l => `${l.text}\n${stripHtml(l.content)}`), x.additionalPlain].filter(Boolean).join('\n\n') }));
  },
  async ashby(token, f) {
    const d = await getJSON(`https://api.ashbyhq.com/posting-api/job-board/${token}`, f);
    return (d.jobs || []).filter(x => x.isListed !== false).map(x => ({ source: 'boards', board: 'ashby', token, id: `ab:${token}:${x.id}`, title: x.title, company: pretty(token), location: [x.location, ...(x.secondaryLocations || []).map(s => s.location)].filter(Boolean).join('; '), url: x.jobUrl, posted: Date.parse(x.publishedAt) || 0, description: x.descriptionPlain || stripHtml(x.descriptionHtml) }));
  },
};

export async function greenhouseDetail(j, f = fetch) {
  const d = await getJSON(`https://boards-api.greenhouse.io/v1/boards/${j.token}/jobs/${j.nid}`, f);
  return stripHtml(d.content || '');
}

// Reads the company boards (and Simplify when asked). progress(msg) is optional.
async function readSources(o, stats, progress, f) {
  const all = [];
  if (o.sources.boards !== false) {
    const boards = list(o.boards).map(b => b.split(':')).filter(([k, t]) => FETCHERS[k] && t);
    progress(`Reading ${boards.length} company boards`);
    const res = await pool(boards, 8, ([k, t]) => FETCHERS[k](t, f));
    for (const r of res) { if (Array.isArray(r)) { stats.boards++; all.push(...r); } else stats.failed++; }
  }
  if (o.sources.simplify) {
    progress('Reading the SimplifyJobs new-grad list');
    try {
      const a = await getJSON('https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json', f);
      all.push(...a.filter(x => x.active && x.is_visible).map(x => ({ source: 'simplify', id: `sj:${x.id}`, title: x.title, company: x.company_name, location: (x.locations || []).join('; '), url: x.url, posted: (x.date_posted || 0) * 1000, sponsorship: x.sponsorship })));
    } catch { stats.failed++; }
  }
  stats.seen = all.length;
  return all;
}

// C14a: every job whose title matches the job titles and passes the background rules (excluded title words, companies
// to skip), whatever its age or place, newest first. No Greenhouse description is read here: the Jobs page reads
// those for the jobs its filters show.
export async function fetchBoards(opts, progress = () => {}, f = (...a) => fetch(...a)) {
  const o = makeOpts({ ...opts, hours: 0, usOnly: false, skipDefense: false });
  const stats = { boards: 0, failed: 0, seen: 0, kept: 0, dropped: {} };
  const keep = [];
  for (const j of await readSources(o, stats, progress, f)) { const r = quickReject(j, o); if (r) stats.dropped[r] = (stats.dropped[r] || 0) + 1; else keep.push(j); }
  keep.sort((a, b) => b.posted - a.posted);
  const jobs = dedupe(keep);
  stats.kept = jobs.length;
  return { jobs, stats };
}

// Company boards + Simplify, every screen applied, the newest 80 read in full. progress(msg) is optional.
export async function searchBoards(opts, progress = () => {}, f = (...a) => fetch(...a)) {
  const o = makeOpts(opts); const stats = { boards: 0, failed: 0, seen: 0, kept: 0, dropped: {} };
  const drop = r => { stats.dropped[r] = (stats.dropped[r] || 0) + 1; };
  const all = await readSources(o, stats, progress, f);
  const keep = [];
  for (const j of all) { const r = quickReject(j, o); if (r) drop(r); else keep.push(j); }
  keep.sort((a, b) => b.posted - a.posted);
  const top = dedupe(keep).slice(0, 80);
  const gh = top.filter(j => j.board === 'greenhouse');
  if (gh.length) { progress(`Screening ${gh.length} job descriptions`); await pool(gh, 8, async j => { j.description = await greenhouseDetail(j, f); }); }
  const out = [];
  for (const j of top) { const s = screen(j, o); if (s.drop) { drop(s.drop); continue; } j.flags = s.flags; out.push(j); }
  stats.kept = out.length;
  return { jobs: out, stats };
}
