// Landing page. Without this file (or without motion) the page is complete: every animation here starts from states
// that landing.css applies only under html.motion, which boot.js sets when motion is allowed.
// Motion stack: GSAP + ScrollTrigger, and Lenis as the only smooth-scroll engine. No WebGL.
import { hydrateIcons, icon } from './icons.js';

hydrateIcons();

// ---- Theme button ----
const themeBtn = document.getElementById('theme');
const setTheme = t => { document.documentElement.dataset.theme = t; localStorage.setItem('proxa-theme', t); themeBtn.innerHTML = icon(t === 'dark' ? 'sun' : 'moon'); };
setTheme(document.documentElement.dataset.theme);
themeBtn.onclick = () => setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');

// ---- Top bar border once the page scrolls; the mobile menu closes after a choice or on Escape ----
const top = document.getElementById('top');
const onScroll = () => top.classList.toggle('scrolled', scrollY > 8);
addEventListener('scroll', onScroll, { passive: true }); onScroll();
const mnav = document.querySelector('.mnav');
mnav.querySelectorAll('a').forEach(a => a.addEventListener('click', () => { mnav.open = false; }));
addEventListener('keydown', e => { if (e.key === 'Escape' && mnav.open) { mnav.open = false; mnav.querySelector('summary').focus(); } });

// ---- Split a heading into words for the reveal. Screen readers get the sentence once, from a hidden copy; the
// visual words are aria-hidden. Non-text children (the vermilion full stop) ride inside the last word. ----
function splitWords(el) {
  const sr = document.createElement('span'); sr.className = 'sr-only'; sr.textContent = el.textContent.trim();
  const vis = document.createElement('span'); vis.setAttribute('aria-hidden', 'true');
  let last = null;
  for (const node of [...el.childNodes]) {
    if (node.nodeType === Node.TEXT_NODE) {
      for (const part of node.textContent.split(/(\s+)/)) {
        if (!part) continue;
        if (/^\s+$/.test(part)) { vis.append(' '); continue; }
        const w = document.createElement('span'); w.className = 'w';
        const inner = document.createElement('span'); inner.textContent = part;
        w.append(inner); vis.append(w); last = inner;
      }
    } else if (last) last.append(node); else vis.append(node);
  }
  el.replaceChildren(sr, vis);
  el.classList.add('split');
  return [...vis.querySelectorAll('.w > span')];
}

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const { gsap, ScrollTrigger, Lenis } = globalThis;

if (!reduce && gsap && ScrollTrigger) {
  globalThis.proxaMotion = true;
  gsap.registerPlugin(ScrollTrigger);

  // One smooth-scroll engine, driven by GSAP's ticker so ScrollTrigger and Lenis share a frame.
  const lenis = Lenis ? new Lenis({ autoRaf: false, anchors: { offset: -80 } }) : null;
  const raf = t => lenis.raf(t * 1000);
  if (lenis) { lenis.on('scroll', ScrollTrigger.update); gsap.ticker.add(raf); gsap.ticker.lagSmoothing(0); }

  const words = new Map([...document.querySelectorAll('[data-split]')].map(el => [el, splitWords(el)]));
  words.forEach(ws => gsap.set(ws, { yPercent: 112 }));

  // ---- Hero: the ring appears, the disc comes back from ahead with the work, the words rise, the trace lands. ----
  const hero = document.querySelector('.hero');
  const intro = gsap.timeline({ defaults: { ease: 'expo.out' } });
  intro.fromTo('.stage-mark .ring', { opacity: 0, scale: .9, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, duration: 1.1 }, 0)
    .fromTo('#hero-disc', { x: 170 }, { x: 0, duration: 1.5, ease: 'power3.inOut' }, .05)
    .to(words.get(hero.querySelector('h1')), { yPercent: 0, duration: 1.05, stagger: .05 }, .15)
    .to(hero.querySelectorAll('[data-rise]'), { opacity: 1, y: 0, duration: .9, stagger: .08 }, .55)
    .to('.trace', { opacity: 1, y: 0, duration: 1 }, 1.05);

  // ---- Pointer: the disc leans toward the pointer, a few units at most. Fine pointers only; resets on leave/blur. ----
  const stage = document.querySelector('.hero-stage');
  if (matchMedia('(pointer: fine)').matches) {
    const lean = document.querySelector('.lean');
    const lx = gsap.quickTo(lean, 'x', { duration: .6, ease: 'power3.out' }), ly = gsap.quickTo(lean, 'y', { duration: .6, ease: 'power3.out' });
    let pending = null;
    const move = e => {
      if (pending) return;
      pending = requestAnimationFrame(() => {
        pending = null;
        const r = stage.getBoundingClientRect();
        lx(gsap.utils.clamp(-1, 1, (e.clientX - r.left - r.width / 2) / (r.width / 2)) * 12);
        ly(gsap.utils.clamp(-1, 1, (e.clientY - r.top - r.height / 2) / (r.height / 2)) * 9);
      });
    };
    const rest = () => { lx(0); ly(0); };
    stage.addEventListener('pointermove', move);
    stage.addEventListener('pointerleave', rest);
    addEventListener('blur', rest);
    document.addEventListener('visibilitychange', () => document.hidden && rest());
  }

  // ---- Section headings: word by word as they arrive. ----
  words.forEach((ws, el) => {
    if (hero.contains(el)) return;
    gsap.to(ws, { yPercent: 0, duration: 1, stagger: .045, ease: 'expo.out', scrollTrigger: { trigger: el, start: 'top 86%', once: true } });
  });

  // ---- Supporting blocks rise in once, in small batches. ----
  const blocks = '.facts dl > div, .check-copy p, .limits > div, .gate-cols > div, .arch li, .caveat, .sc, .faq-list details, .final p, .final .ctas, .foot-in > *';
  gsap.set(blocks, { opacity: 0, y: 28 });
  ScrollTrigger.batch(blocks, { start: 'top 90%', once: true, onEnter: b => gsap.to(b, { opacity: 1, y: 0, duration: .9, ease: 'expo.out', stagger: .08 }) });

  // ---- The loop (desktop): one pinned stage, four states. The disc runs down the rail; the last stop is the ring. ----
  const loop = document.querySelector('.loop');
  const mm = gsap.matchMedia();
  mm.add('(min-width: 1081px)', () => {
    loop.classList.add('pinned');
    const steps = [...loop.querySelectorAll('.st')];
    const show = i => steps.forEach((s, j) => s.classList.toggle('on', j === i));
    show(0);
    const railH = () => loop.querySelector('.rail').offsetHeight;
    gsap.fromTo('.rail-disc', { y: 0 }, {
      y: () => railH(), ease: 'none', immediateRender: false,
      scrollTrigger: {
        trigger: loop, start: 'top top', end: () => '+=' + innerHeight * 2.2, pin: true, scrub: .6, invalidateOnRefresh: true,
        snap: { snapTo: [0, 1 / 3, 2 / 3, 1], directional: false, delay: .15, duration: { min: .2, max: .6 }, ease: 'power2.inOut' },
        onUpdate: st => show(Math.round(st.progress * 3)),
      },
    });
    return () => { loop.classList.remove('pinned'); steps.forEach(s => s.classList.remove('on')); };
  });
  mm.add('(max-width: 1080px)', () => {
    gsap.set('.st', { opacity: 0, y: 40 });
    ScrollTrigger.batch('.st', { start: 'top 88%', once: true, onEnter: b => gsap.to(b, { opacity: 1, y: 0, duration: .9, ease: 'expo.out' }) });
  });

  // ---- The check: the invented tool is struck through, then flagged, then the repair passes (CSS, class .in). ----
  ScrollTrigger.create({ trigger: '.specimen', start: 'top 72%', once: true, onEnter: () => document.querySelector('.specimen').classList.add('in') });

  // ---- The gate: the disc rolls along the line and stops at your approval. ----
  const track = document.querySelector('.gate-track'), gtDisc = track.querySelector('.gt-disc');
  gsap.fromTo(gtDisc, { x: () => -gtDisc.offsetLeft }, {
    x: 0, ease: 'power2.out', immediateRender: true,
    scrollTrigger: { trigger: track, start: 'top 88%', end: 'top 38%', scrub: .7, invalidateOnRefresh: true },
  });

  // ---- Final: the disc comes home to the ring. ----
  gsap.from('.final-mark .disc', { x: 90, duration: 1.4, ease: 'power3.inOut', scrollTrigger: { trigger: '.final', start: 'top 70%', once: true } });

  // Measurements change when the fonts and the lazy screenshots arrive.
  document.fonts?.ready.then(() => ScrollTrigger.refresh());
  addEventListener('load', () => ScrollTrigger.refresh(), { once: true });

  addEventListener('pagehide', () => {
    mm.revert(); ScrollTrigger.getAll().forEach(t => t.kill()); intro.kill();
    if (lenis) { gsap.ticker.remove(raf); lenis.destroy(); }
  }, { once: true });
} else {
  // Reduced motion or no GSAP: final states, no smooth scrolling, no pinning.
  document.documentElement.classList.remove('motion');
  document.querySelector('.specimen')?.classList.add('in');
}
