// C7 (docs/CONTRACT.md), extending C6c: fills one application form in the current tab, only when the user clicks Fill
// in the Proxa side panel. It sets empty fields from the user's own profile (contact, history, profile answers and the
// answers the user kept), picks matching options in selects and radio groups, and attaches the approved resume, then
// stops: it never clicks, submits, moves focus or presses keys. The user reads the form and presses the site's own
// button. Injected by sidepanel.js; the pure parts (classify, choose, plan, sameCompany, questionKey) are tested in node.
(() => {
  const TEXT = new Set(['', 'text', 'email', 'tel', 'url', 'search']);
  // Fields about someone else, or ones only the user fills. ponytail: a word list over labels; a site that labels a
  // field in another language or only with an image is left to the user.
  const NEVER = /refer|recruit|hear about|how did you|emergency|reference|manager|supervisor|\bcover|preferred|pronoun|signature/;
  const AUTO = { 'given-name': 'firstName', 'family-name': 'lastName', name: 'fullName', email: 'email', tel: 'phone' };
  // Profile questions answered from the Profile page (selects and radios), checked in this order.
  const QUESTIONS = [
    ['sponsorship', /sponsor|\bvisa\b/],
    ['authorized', /authori[sz]|eligible to work|right to work|legally (able|permitted|entitled)/],
    ['relocate', /relocat/],
    ['hispanic', /hispanic|latin[oax]/],
    ['race', /\brace\b|ethnic/],
    ['gender', /\bgender\b|\bsex\b/],
    ['veteran', /veteran/],
    ['disability', /disabilit/],
    ['degree', /\bdegree\b|level of education|education level|highest (level of )?education/],
  ];
  const AVAILABLE = /when can you start|earliest (possible )?start|start date|available to start|availability to start|date available/;
  const ASKS = /\?\s*$|^\s*(why|what|how|tell|describe|explain|share|please (describe|explain|tell|share))\b/i;

  function classify(d) {
    const tag = String(d.tag || '').toLowerCase(), type = String(d.type || '').toLowerCase();
    const words = [d.label, d.name, d.id, d.placeholder].filter(Boolean).join(' ')
      .replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[_\-[\]()/:.]+/g, ' ').toLowerCase();
    if (type === 'checkbox' || NEVER.test(words)) return null;
    if (type === 'file') return /resume|\bcv\b|curriculum/.test(words) ? 'resume' : null;
    const choice = tag === 'select' || type === 'radio' || type.startsWith('select');
    const area = tag === 'textarea';
    if (!choice && !area && !TEXT.has(type)) return null;
    if (!choice && !area) {
      if (!d.block && AVAILABLE.test(words)) return 'availableDate';
      if (/salary|compensation|pay expectation|desired pay/.test(words)) return 'salary';
    }
    // C18b (review V2): a question that asks about authorization and sponsorship at once is the user's to answer.
    if (QUESTIONS[0][1].test(words) && QUESTIONS[1][1].test(words)) return null;
    const asked = QUESTIONS.find(([, re]) => re.test(words))?.[0];
    if (asked) return choice || (asked === 'degree' && !area) ? asked : null;
    if (d.block && !area) {
      const span = /\bmonth\b/.test(words) ? 'Month' : /\byear\b/.test(words) ? 'Year' : '';
      const start = /\b(start|from|begin)/.test(words), end = /\b(end|to|until|finish|graduat)/.test(words);
      if (span && start !== end) return (start ? 'start' : 'end') + span;
      if (!choice && !span && start !== end) return start ? 'from' : 'to';
    }
    if (choice) return null;
    if (area) return 'question';
    const auto = AUTO[String(d.autocomplete || '').toLowerCase()];
    if (auto) return auto;
    if (/linked ?in/.test(words)) return 'linkedin';
    if (/git ?hub/.test(words)) return 'github';
    if (/\b(first|given) ?name\b/.test(words)) return 'firstName';
    if (/\b(last|family) ?name\b|\bsurname\b/.test(words)) return 'lastName';
    if (/\be ?mail\b/.test(words) || type === 'email') return 'email';
    if (/\b(phone|mobile|tel)\b/.test(words) || type === 'tel') return 'phone';
    if (ASKS.test(String(d.label || ''))) return 'question';
    if (/\b(company|employer|organi[sz]ation)\b|\borg\b/.test(words)) return 'company';
    if (/\btitle\b/.test(words)) return 'title';
    if (/\b(school|university|college|institution)\b/.test(words)) return 'school';
    if (/\b(website|portfolio|blog)\b|personal (site|url)/.test(words)) return 'website';
    if (/\b(location|city)\b/.test(words)) return 'location';
    if (/\bname\b/.test(words)) return 'fullName';
    return null;
  }

  // Which option of a select or radio group answers the question: the one option that matches, else -1 (left).
  const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
  const PLACEHOLDER = /^(|select\b.*|choose\b.*|please (select|choose)\b.*|-+.*|month|year|mm|yyyy|none)$/;
  const YES_NO = new Set(['authorized', 'sponsorship', 'relocate', 'hispanic', 'veteran', 'disability']);
  const DECLINE = /decline|prefer not|rather not|(not|n't) (wish|want|like) to|choose not|not to (answer|say|disclose|self)|no answer/;
  const norm = s => String(s ?? '').toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/\s+/g, ' ').trim();
  // C18b: an option that starts with Yes or No means that, whatever follows ("Yes, ... do not require sponsorship").
  const polarity = t => DECLINE.test(t) ? 'decline' : /^no\b/.test(t) ? 'no' : /^yes\b/.test(t) ? 'yes' : /\bnot\b|n't\b/.test(t) ? 'no' : 'yes';
  const level = t => /\bph\.? ?d\b|doctor/.test(t) ? 'doctor' : /master|\bm\.?(s|a|sc|eng|tech|phil)\b|\bmba\b/.test(t) ? 'master'
    : /bachelor|\bb\.?(s|a|sc|eng|tech)\b/.test(t) ? 'bachelor' : /associate/.test(t) ? 'associate' : /high school|secondary|\bged\b/.test(t) ? 'school' : '';
  const escape = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  function choose(key, value, options) {
    if (value == null || value === '') return -1;
    const opts = (options || []).map((o, i) => ({ i, t: norm(o.text) })).filter(o => !PLACEHOLDER.test(o.t));
    let hits;
    if (/Month$/.test(key)) {
      const m = Number(value);
      hits = m >= 1 && m <= 12 ? opts.filter(o => o.t.startsWith(MONTHS[m - 1]) || (/^\d{1,2}$/.test(o.t) && Number(o.t) === m)) : [];
    } else if (/Year$/.test(key)) hits = opts.filter(o => o.t === String(value));
    else if (key === 'degree') { const l = level(norm(value)); hits = l ? opts.filter(o => level(o.t) === l) : []; }
    else {
      const v = norm(value);
      const want = v === 'decline' ? 'decline' : !YES_NO.has(key) ? '' : /^(yes|y|true)$/.test(v) ? 'yes' : /^(no|n|false)$/.test(v) ? 'no' : '';
      const other = { authorized: /sponsor|\bvisa\b/, sponsorship: /authori[sz]/ }[key];
      if (want && other && opts.some(o => other.test(o.t))) return -1;   // C18b: options that mix the two are left
      if (want) {
        hits = opts.filter(o => polarity(o.t) === want);
        const exact = hits.filter(o => o.t.replace(/[.!]$/, '') === want);
        if (exact.length === 1) hits = exact;
      } else {
        hits = opts.filter(o => o.t === v);
        if (!hits.length) hits = opts.filter(o => new RegExp(`\\b${escape(v)}\\b`).test(o.t));
      }
    }
    return hits.length === 1 ? hits[0].i : -1;
  }

  // The key a kept answer is stored under: the question's label, ignoring case, spacing, asterisks and end punctuation.
  const questionKey = label => String(label || '').toLowerCase().replace(/\*|\(required\)/g, ' ').replace(/\s+/g, ' ').trim().replace(/[\s?.!:]+$/, '');

  // Values in repeating sections come from the master entry with the same position (block n is master entry n).
  const BLOCK_KEYS = new Set(['company', 'title', 'location', 'school', 'degree', 'from', 'to', 'startMonth', 'startYear', 'endMonth', 'endYear']);
  const pad = n => String(n).padStart(2, '0');
  const when = s => s?.year ? (s.month ? `${pad(s.month)}/${s.year}` : String(s.year)) : '';
  function valueFor(key, d, rec, src, seen) {
    if (key === 'question') return rec.answers?.[questionKey(d.label)];
    if (!d.block || !BLOCK_KEYS.has(key)) return src[key];
    const kind = d.block.kind === 'education' ? 'education' : 'experience';
    const n = Number.isInteger(d.block.n) ? d.block.n : (seen[kind + key] = (seen[kind + key] ?? -1) + 1);
    const e = src[kind]?.[n];
    if (!e) return undefined;
    if (key === 'from') return when(e.start);
    if (key === 'to') return e.current ? '' : when(e.end);
    if (key === 'startMonth' || key === 'startYear') return e.start?.[key.slice(5).toLowerCase()];
    if (key === 'endMonth' || key === 'endYear') return e.end?.[key.slice(3).toLowerCase()];
    return e[key];
  }

  // Which fields to set: empty ones only, one option per select or radio group, and one resume file at most (none if a
  // resume is already attached). Steps: {i,key,value} for text, {i,key,option} for selects, {i,key,radio:true} for radios.
  function plan(descs, rec) {
    const src = { ...rec.fields, ...rec.profile };
    const steps = [], seen = {}, groups = new Map(), done = new Set();
    let resumeDone = false;
    descs.forEach((d, i) => { if (d.type === 'radio') { const g = d.group ?? d.label; groups.set(g, [...(groups.get(g) || []), i]); } });
    descs.forEach((d, i) => {
      const key = classify(d);
      if (!key) return;
      if (key === 'resume') {
        if (d.hasFile) resumeDone = true;
        else if (!resumeDone && rec.pdf?.base64) { resumeDone = true; steps.push({ i, key }); }
        return;
      }
      if (d.type === 'radio') {
        const g = d.group ?? d.label;
        if (done.has(g)) return;
        done.add(g);
        const members = groups.get(g);
        if (members.some(j => descs[j].checked)) return;
        const pick = choose(key, valueFor(key, d, rec, src, seen), members.map(j => ({ text: descs[j].option, value: descs[j].value })));
        if (pick >= 0) steps.push({ i: members[pick], key, radio: true });
        return;
      }
      const value = valueFor(key, d, rec, src, seen);
      if (String(d.value ?? '').trim()) return;
      if (d.tag === 'select' || String(d.type || '').startsWith('select')) {
        const option = choose(key, value, d.options);
        if (option >= 0) steps.push({ i, key, option });
        return;
      }
      const text = value == null ? '' : /Month$/.test(key) ? pad(value) : String(value);
      if (text) steps.push({ i, key, value: text });
    });
    return steps;
  }

  // The tab must show the form of the job the resume was approved for (side panel check before filling).
  const HOSTS = new Set(['job-boards.greenhouse.io', 'jobs.lever.co', 'jobs.ashbyhq.com']);
  const formKey = u => {
    const x = new URL(u), host = x.hostname === 'boards.greenhouse.io' ? 'job-boards.greenhouse.io' : x.hostname;
    if (x.protocol !== 'https:' || !HOSTS.has(host)) throw new Error('not a supported form');
    return host + x.pathname.replace(/\/(apply|application)\/?$/, '').replace(/\/+$/, '');
  };
  const sameForm = (tabUrl, formUrl) => { try { return formKey(tabUrl) === formKey(formUrl); } catch { return false; } };
  // Without a known form address, the page must name the job's company as whole words in its host, title or heading.
  // A hint against a wrong-company mistake, not proof of origin: the side panel also has the user confirm the site.
  const SUFFIX = new Set(['inc', 'incorporated', 'corp', 'corporation', 'co', 'company', 'llc', 'ltd', 'limited', 'plc', 'gmbh', 'pbc', 'lp', 'llp', 'ag']);
  const flat = s => String(s || '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, ' ').trim();
  function sameCompany(page, company) {
    const words = flat(company).split(' ').filter(w => w && !SUFFIX.has(w));
    if (!words.length) return false;
    let where = '';
    try { where = new URL(page.url).hostname; } catch { /* no address: title and heading only */ }
    const hay = ` ${flat(`${page.title || ''} ${page.heading || ''} ${where}`)} `;
    return hay.includes(` ${words.join(' ')} `) || (words.length > 1 && hay.includes(` ${words.join('')} `));
  }

  // ---- In the page ----
  const textOf = ids => (ids || '').split(/\s+/).map(id => document.getElementById(id)?.innerText || '').join(' ').trim();
  const labelOf = el => {
    const byFor = [...(el.labels || [])].map(l => l.innerText).join(' ');
    const byAria = el.getAttribute('aria-label') || textOf(el.getAttribute('aria-labelledby'));
    const around = el.closest('label, fieldset, [class*="field"], [class*="question"]')?.querySelector('label, legend')?.innerText || '';
    return (byFor || byAria || around).trim().slice(0, 200);
  };
  // A radio's question is its group's legend or label; its own label is the option.
  const groupLabel = el => {
    const box = el.closest('fieldset, [role="radiogroup"], [class*="question"], [class*="field"]');
    if (!box) return '';
    const head = box.getAttribute('aria-label') || textOf(box.getAttribute('aria-labelledby'))
      || box.querySelector('legend')?.innerText
      || [...box.querySelectorAll('label')].find(l => !l.control || l.control.type !== 'radio')?.innerText || '';
    return head.trim().slice(0, 200);
  };
  const SECTION = [['experience', /experience|employment|work ?history|job ?history/], ['education', /education|academic|school/]];
  // Which repeating section a field sits in, from its own name or the nearest section around it that says so.
  function blockOf(el) {
    let node = el;
    for (let depth = 0; node && depth < 12; depth++, node = node.parentElement) {
      const own = [node.id, node.getAttribute?.('name'), node.getAttribute?.('data-automation-id'), node.getAttribute?.('aria-label'),
        typeof node.className === 'string' ? node.className : '', node !== el ? node.querySelector?.(':scope > h2, :scope > h3, :scope > h4, :scope > legend')?.innerText : '']
        .filter(Boolean).join(' ').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase();
      const hit = SECTION.find(([, re]) => re.test(own));
      if (hit) return { kind: hit[0] };
    }
    return undefined;
  }
  // Pickers built from buttons and lists need a click to choose: left for the user and named in the report.
  const isWidget = el => el.tagName !== 'SELECT' && (el.getAttribute('role') === 'combobox' || el.getAttribute('aria-autocomplete') === 'list');
  function describe(el) {
    const tag = el.tagName.toLowerCase();
    const d = { tag, type: isWidget(el) ? 'widget' : el.type, name: el.name, id: el.id, autocomplete: el.getAttribute('autocomplete'), placeholder: el.placeholder, label: labelOf(el) };
    if (el.type === 'file') { d.value = ''; d.hasFile = el.files?.length > 0; }
    else if (tag === 'select') {
      d.options = [...el.options].map(o => ({ text: o.text.trim(), value: o.value }));
      d.value = PLACEHOLDER.test(norm(el.selectedOptions[0]?.text)) ? '' : el.value;
    } else if (el.type === 'radio') {
      d.label = groupLabel(el) || d.label;
      d.option = ([...(el.labels || [])].map(l => l.innerText).join(' ') || el.value).trim();
      d.group = el.name || d.label;
      d.value = el.value;
      d.checked = el.checked;
    } else d.value = el.value;
    const block = blockOf(el);
    if (block) d.block = block;
    return d;
  }
  // C18d (review V4): only controls the user can see. Every box around a control must be shown: not inside [hidden] or
  // [aria-hidden="true"], not display:none or visibility:hidden, and not moved off the page. A radio or file input often
  // hides only itself behind a styled label, so for those the input's own style is excused when every box around it is
  // shown; a radio then also needs one of its own labels shown (security review of 0769d5e: a visible fieldset around a
  // hidden box is not proof). A transparent box, or a zero-size box that clips, hides what is inside it (second review).
  // Not done: requiring a shown label for a file input, since many forms open a hidden file input from a plain button;
  // transform scale(0), the old clip rect and a hit-test at the centre (it would skip fields under sticky headers).
  const boxShown = (el, from) => {
    if (el.closest('[hidden], [aria-hidden="true"]')) return false;
    if (from.checkVisibility && !from.checkVisibility({ visibilityProperty: true })) return false;
    // Layout sizes exist only where the page is laid out (not in a test DOM): then a zero-size box that clips is hidden too.
    const laidOut = document.documentElement.getBoundingClientRect().width > 0;
    let opacity = 1;   // multiplied down the boxes: nearly transparent (under 0.1) counts as hidden (third review)
    for (let n = from; n && n.nodeType === 1; n = n.parentElement) {
      const st = getComputedStyle(n);
      opacity *= Number.isFinite(parseFloat(st.opacity)) ? parseFloat(st.opacity) : 1;
      if (st.display === 'none' || st.visibility === 'hidden' || opacity < 0.1) return false;
      if (/absolute|fixed/.test(st.position) && (parseFloat(st.left) < -999 || parseFloat(st.top) < -999)) return false;
      if (laidOut && n !== el && /hidden|clip/.test(st.overflow + st.overflowX + st.overflowY) || laidOut && n !== el && st.clipPath && st.clipPath !== 'none') {
        const r = n.getBoundingClientRect();
        if (r.width < 2 || r.height < 2) return false;
      }
    }
    const r = from.getBoundingClientRect();
    if (laidOut && from === el && /^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName) && (r.width < 2 || r.height < 2)) return false;   // a field shrunk to nothing
    return !(r.width && (r.right <= 0 || r.bottom <= 0));
  };
  const shown = el => boxShown(el, el);
  const visible = el => {
    if (shown(el)) return true;
    if (el.type !== 'radio' && el.type !== 'file') return false;
    if (!el.parentElement || !boxShown(el, el.parentElement)) return false;
    return el.type === 'file' || [...(el.labels || [])].some(shown);
  };
  const controls = () => [...document.querySelectorAll('input, textarea, select')].filter(el => el.type !== 'hidden' && !el.disabled && !el.readOnly && visible(el));

  // Sets a value the way typing would, so React and other frameworks see it (the native setter, then input and change).
  const fire = el => { el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); };
  function setValue(el, value) {
    const proto = { TEXTAREA: HTMLTextAreaElement, SELECT: HTMLSelectElement }[el.tagName] || HTMLInputElement;
    Object.getOwnPropertyDescriptor(proto.prototype, 'value').set.call(el, value);
    fire(el);
  }
  function setChecked(el) { Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'checked').set.call(el, true); fire(el); }
  function attach(el, pdf) {
    const bytes = Uint8Array.from(atob(pdf.base64), c => c.charCodeAt(0));
    const dt = new DataTransfer();
    dt.items.add(new File([bytes], pdf.name || 'resume.pdf', { type: 'application/pdf' }));
    el.files = dt.files;
    fire(el);
  }
  const mark = el => {
    const box = el.type === 'file' || el.type === 'radio' ? el.closest('label, fieldset, [class*="field"]') || el : el;
    box.style.outline = '2px solid #e8492a'; box.style.outlineOffset = '2px';
  };

  // C7e: what was filled, every field left for the user by its label, required fields still empty, and click-only pickers.
  function fill(rec, origin) {
    // C18m (review V13): the side panel checked one site; if the tab has moved since, nothing is filled.
    if (origin && location.origin !== origin) return { moved: location.href, filled: [], left: [], widgets: [], required: 0, url: location.href };
    const els = controls(), descs = els.map(describe);
    const steps = plan(descs, rec);
    const filled = [], touched = new Set();
    for (const s of steps) {
      const el = els[s.i];
      if (s.key === 'resume') attach(el, rec.pdf);
      else if (s.radio) setChecked(el);
      else if ('option' in s) setValue(el, el.options[s.option].value);
      else setValue(el, s.value);
      mark(el);
      touched.add(s.radio ? `r:${el.name}` : s.i);
      filled.push({ key: s.key, label: descs[s.i].label || s.key });
    }
    const answered = el => el.type === 'file' ? el.files?.length > 0 : el.type === 'checkbox' ? el.checked
      : el.type === 'radio' ? !!el.form?.querySelector(`input[type="radio"][name="${CSS.escape(el.name)}"]:checked`) || el.checked
      : el.tagName === 'SELECT' ? !PLACEHOLDER.test(norm(el.selectedOptions[0]?.text)) : !!String(el.value).trim();
    const left = new Set(), widgets = new Set();
    els.forEach((el, i) => {
      const id = el.type === 'radio' ? `r:${el.name}` : i;
      if (touched.has(id) || answered(el) || !descs[i].label) return;
      (descs[i].type === 'widget' ? widgets : left).add(descs[i].label);
    });
    for (const w of document.querySelectorAll('[role="combobox"]:not(input):not(select), button[aria-haspopup="listbox"]')) {
      const label = (w.getAttribute('aria-label') || textOf(w.getAttribute('aria-labelledby')) || labelOf(w)).trim();
      if (label) widgets.add(label.slice(0, 200));
    }
    const required = new Set(els.filter(el => (el.required || el.getAttribute('aria-required') === 'true') && !answered(el)).map((el, i) => el.type === 'radio' ? `r:${el.name}` : i)).size;
    return { filled, left: [...left], required, widgets: [...widgets], url: location.href };
  }

  // For the side panel: the page's name (sameCompany), and the questions on it that still need an answer.
  const page = () => ({ title: document.title, url: location.href, heading: (document.querySelector('h1')?.innerText || '').trim().slice(0, 200) });
  const questions = () => {
    const els = controls();
    return [...new Set(els.map(describe).filter((d, i) => classify(d) === 'question' && !String(els[i].value).trim()).map(d => d.label).filter(Boolean))];
  };

  Object.assign(globalThis, { proxaClassify: classify, proxaPlan: plan, proxaChoose: choose, proxaQuestionKey: questionKey,
    proxaSameForm: sameForm, proxaSameCompany: sameCompany, proxaFill: fill, proxaPage: page, proxaQuestions: questions });
})();
