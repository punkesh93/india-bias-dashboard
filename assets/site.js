(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('[data-year]').forEach(e => e.textContent = new Date().getFullYear());
  const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: .2 }) : null;
  document.querySelectorAll('.ledger').forEach(t => (reduce || !io) ? t.classList.add('in') : io.observe(t));
  document.querySelectorAll('.video button').forEach(b => b.addEventListener('click', () => {
    const f = document.createElement('iframe');
    f.src = `https://www.youtube-nocookie.com/embed/${b.dataset.id}?autoplay=1&rel=0`; f.title = b.getAttribute('aria-label');
    f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen = true; b.replaceWith(f);
  }));
  const svg = document.getElementById('lens'); if (!svg) return;
  const NS = 'http://www.w3.org/2000/svg', W = 640, H = 440, X0 = 26, X1 = 520, Y0 = 46, Y1 = 404;
  const el = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); (p || svg).appendChild(e); return e; };
  let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const C = []; let p = 100;
  for (let i = 0; i < 30; i++) { p += (rnd() - .4) * 2.6; C.push(p); }
  const bars = []; let o = C[0] - 1;
  for (let i = 0; i < 30; i++) { const c = C[i]; bars.push({ o, c, h: Math.max(o, c) + rnd() * 1.4, l: Math.min(o, c) - rnd() * 1.4 }); o = c; }
  const yH = Math.max(...bars.map(b => b.h)), yL = Math.min(...bars.map(b => b.l));
  const start = C[29] - 1.5, top = yH - 1.2, end = yL - 1.6;
  for (let k = 0; k < 34; k++) {
    let c = k < 14 ? start + (top - start) * k / 13 + (rnd() - .5) * 1.2 : k === 14 ? yH - 1.4 : top + (end - top) * (k - 14) / 19 + (rnd() - .5) * 1.4;
    const b = { o, c, h: Math.max(o, c) + rnd() * 1.2, l: Math.min(o, c) - rnd() * 1.2 };
    if (k === 14) b.h = yH + 3.2; bars.push(b); o = c;
  }
  const lo = Math.min(...bars.map(b => b.l)) - 3, hi = Math.max(...bars.map(b => b.h)) + 3;
  const Y = v => Y1 - (v - lo) / (hi - lo) * (Y1 - Y0), step = (X1 - X0) / bars.length, X = i => X0 + step * (i + .5);
  const defs = el('defs', {});
  const flt = el('filter', { id: 'soft', x: '-5%', y: '-5%', width: '110%', height: '110%' }, defs); el('feGaussianBlur', { stdDeviation: '2.4' }, flt);
  const cp = el('clipPath', { id: 'lensclip' }, defs); const cc = el('circle', { r: 104 }, cp);
  const drawCandles = g => bars.forEach((b, i) => {
    const col = b.c >= b.o ? '#2e9e4f' : '#1c1f1b';
    el('line', { x1: X(i), x2: X(i), y1: Y(b.h), y2: Y(b.l), stroke: col, 'stroke-width': 1.3 }, g);
    el('rect', { x: X(i) - step * .32, y: Y(Math.max(b.o, b.c)), width: step * .64, height: Math.max(Math.abs(Y(b.o) - Y(b.c)), 1.2), fill: col }, g);
  });
  const label = (g, x, y, txt, col, size, anchor) => { const t = el('text', { x, y, fill: col, 'font-size': size || 13, 'font-family': 'Mukta, sans-serif', 'font-weight': 600, 'text-anchor': anchor || 'start' }, g); t.textContent = txt; return t; };
  const blur = el('g', { filter: 'url(#soft)', opacity: .62 });
  drawCandles(blur);
  [['Smart money trap!!', 70, 110, -6, '#b3261e'], ['OTE 0.705 sniper entry', 300, 90, 4, '#c47f12'], ['Order block = banks', 120, 360, 3, '#b3261e'],
   ['NWOG magnet', 410, 330, -5, '#c47f12'], ['FVG must fill', 230, 250, -3, '#b3261e']].forEach(([t, x, y, r, c]) => { const e = label(blur, x, y, t, c, 18); e.setAttribute('transform', `rotate(${r} ${x} ${y})`); e.setAttribute('font-style', 'italic'); });
  const sharp = el('g', { 'clip-path': 'url(#lensclip)' });
  el('rect', { x: 0, y: 0, width: W, height: H, fill: '#f8f9f6' }, sharp);
  const kS = 44, kE = bars.length - 1;
  el('rect', { x: X(30) - step / 2, y: Y(Math.max(...bars.slice(30, 42).map(b => b.h))), width: step * 12, height: Y(Math.min(...bars.slice(30, 42).map(b => b.l))) - Y(Math.max(...bars.slice(30, 42).map(b => b.h))), fill: 'none', stroke: '#e8a33d', 'stroke-width': 2 }, sharp);
  el('line', { x1: X0, x2: W - 8, y1: Y(yH), y2: Y(yH), stroke: '#1f5fbf', 'stroke-width': 1.6, 'stroke-dasharray': '6 5' }, sharp);
  el('line', { x1: X0, x2: W - 8, y1: Y(yL), y2: Y(yL), stroke: '#b3261e', 'stroke-width': 1.6, 'stroke-dasharray': '6 5' }, sharp);
  drawCandles(sharp);
  label(sharp, X1 + 8, Y(yH) + 4, "Yesterday's high", '#1f5fbf', 13); label(sharp, X1 + 8, Y(yL) + 4, "Yesterday's low", '#b3261e', 13);
  label(sharp, X(30), Y(Math.max(...bars.slice(30, 42).map(b => b.h))) - 8, '1st Hour', '#b07400', 12.5);
  el('circle', { cx: X(kS), cy: Y(bars[kS].h), r: 7, fill: 'none', stroke: '#1c1f1b', 'stroke-width': 2 }, sharp);
  label(sharp, X(kS) + 12, Y(bars[kS].h) - 16, 'Taken, then back inside', '#1c1f1b', 13.5); label(sharp, X(kS) + 12, Y(bars[kS].h) - 1, 'within 15 minutes', '#1c1f1b', 13.5);
  label(sharp, X(kE) - 4, Y(yL) + 30, "Today's low is taken next on", '#1c1f1b', 13.5, 'end'); label(sharp, X(kE) - 4, Y(yL) + 46, '48 of 100 such days (28 when', '#1c1f1b', 13.5, 'end');
  label(sharp, X(kE) - 4, Y(yL) + 62, 'the break holds)', '#1c1f1b', 13.5, 'end');
  const ring = el('g', {}); const r1 = el('circle', { r: 104, fill: 'none', stroke: '#1c1f1b', 'stroke-width': 3.2 }, ring); const r2 = el('circle', { r: 111, fill: 'none', stroke: '#e8a33d', 'stroke-width': 1.6 }, ring);
  const hd = el('line', { stroke: '#1c1f1b', 'stroke-width': 11, 'stroke-linecap': 'round' }, ring);
  const set = (x, y) => {
    x = Math.max(60, Math.min(W - 60, x)); y = Math.max(60, Math.min(H - 60, y));
    [cc, r1, r2].forEach(c => { c.setAttribute('cx', x); c.setAttribute('cy', y); });
    hd.setAttribute('x1', x + 82); hd.setAttribute('y1', y + 82); hd.setAttribute('x2', x + 122); hd.setAttribute('y2', y + 122);
  };
  const home = [X(kS) + 40, Y(bars[kS].h) + 40]; set(...home);
  let user = 0, t0 = performance.now();
  const pt = e => { const m = svg.getScreenCTM().inverse(); const q = new DOMPoint(e.clientX, e.clientY).matrixTransform(m); return [q.x, q.y]; };
  svg.addEventListener('pointermove', e => { if (e.pointerType === 'mouse' || e.buttons) { user = performance.now(); set(...pt(e)); } });
  svg.addEventListener('pointerdown', e => { user = performance.now(); svg.setPointerCapture(e.pointerId); set(...pt(e)); });
  svg.addEventListener('keydown', e => { const d = { ArrowLeft: [-20, 0], ArrowRight: [20, 0], ArrowUp: [0, -20], ArrowDown: [0, 20] }[e.key]; if (!d) return; e.preventDefault(); user = performance.now();
    const c = [+cc.getAttribute('cx') + d[0], +cc.getAttribute('cy') + d[1]]; set(...c); });
  if (!reduce) (function loop(t) {
    if (t - user > 4000) { const s = (t - t0) / 1000; set(320 + 190 * Math.sin(s / 3.1), 225 + 95 * Math.sin(s / 2.2)); }
    requestAnimationFrame(loop);
  })(performance.now());
})();
