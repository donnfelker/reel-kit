// The motion graphics behind the `motion` plate. One engine for the contact sheet (one seek) and the build (the timeline seeks it),
// so the approved frame is the rendered frame. Every graphic is a pure function of time on a 1080x1920 stage.
//   const g = RKMotion.mount(el, spec); g.seek(t)        t in seconds from the plate's start
// spec: the plate's fields plus "dur", "land" and one "at" per item, all in seconds from the plate's start (motion.py fills them).
// Colors and fonts come only from the theme: --paper --ink --accent --muted, "Display", "Body". Catalog: catalog.json.
// A user's own library adds graphics with RKMotion.add(id, make) and draws with the helpers in RKMotion.h (reelkit/library.py).
// Animation attributes: data-p="at" pop | data-u slide up | data-l slide from the left | data-o fade | data-d="from,to" draw a path
(function (root) {
if (root.RKMotion) return;
const G = {}, X = [];      // X: CSS added by a library
let nid = 0;
const c1 = k => Math.max(0, Math.min(1, k)), lin = c1, eo = k => 1 - Math.pow(1 - c1(k), 3), eio = k => { k = c1(k); return k * k * (3 - 2 * k) },
      bk = k => { k = c1(k) - 1; return 1 + 2.4 * k * k * k + 1.4 * k * k };
const at = (t, a, b, e = eo) => e((t - a) / Math.max(.001, b - a)), lerp = (a, b, k) => a + (b - a) * k, TAU = Math.PI * 2;
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const dec = v => { const m = String(v).split('.')[1]; return m ? Math.min(3, m.length) : 0 };
// a number as the plate writes it: prefix, thousands commas, the target's decimals, suffix
const num = (p, v, like = v) => (p.prefix || '') + Number(v).toLocaleString('en-US', { minimumFractionDigits: dec(like), maximumFractionDigits: dec(like) }) + (p.suffix || '');
// text. w: widest it may get (it shrinks to fit); l: 2 lets it wrap to two lines first
const tx = (x, y, s, z = 48, c = 'ink', { o = '', a = 'start', f = 'fb', w = 832, l = 1, k = '' } = {}) =>
  `<text x="${x}" y="${y}" class="${f} c-${c} ${k}" font-size="${z}" text-anchor="${a}" data-z="${z}" data-w="${w}" data-lines="${l}" data-s="${esc(s)}" ${o}>${esc(s)}</text>`;
const pan = (y = 400, h = 810) => `<rect class="f-paper" x="70" y="${y}" width="940" height="${h}" rx="34" data-u="0"/>`;
const head = (p, y = 494) => p.title ? tx(124, y, p.title, 62, 'ink', { o: 'data-u=".15"', f: 'fd' }) : '';
const headW = (p, y = 486) => p.title ? tx(540, y, p.title, 78, 'w', { o: 'data-u=".15"', a: 'middle', f: 'fd', w: 900 }) : '';
// a rounded label that hugs its text: cx, cy center; a: 'start' pins the left edge at cx
const pill = (cx, cy, h, s, { o = '', c = 'paper', t = 'ink', z = 48, max = 860, min = 0, pad = 36, a = 'middle', f = 'fb', l = 1 } = {}) =>
  `<g ${o}><g class="pill" data-cx="${cx}" data-min="${min}" data-pad="${pad}" data-a="${a}"><rect class="f-${c}" x="${cx}" y="${cy - h / 2}" width="${min || 10}" height="${h}" rx="${Math.min(28, h / 2)}"/>` +
  tx(a === 'start' ? cx + pad : cx, cy + z * .35, s, z, t, { a, f, w: max - 2 * pad, l }) + '</g></g>';
const tick = (x, y, s = 1, c = 'on') => `<path d="M${x - 18 * s} ${y}L${x - 5 * s} ${y + 14 * s}L${x + 20 * s} ${y - 16 * s}" class="s-${c}" stroke-width="${9 * s}"/>`;
const line = (d, c, w, o = '') => `<path d="${d}" class="s-${c}" stroke-width="${w}" ${o}/>`;
const hotIndex = (I, d) => { const i = I.findIndex(x => x.hot); return i < 0 ? d : i };
const maxIndex = I => I.reduce((b, x, i) => x.value > I[b].value ? i : b, 0);
// how far along a list of cues t is: 2.5 = halfway from cue 2 to cue 3
const along = (t, C, smooth) => { const n = C.length - 1; if (smooth) return n * at(t, C[0], C[n], eio); if (t <= C[0]) return 0;
  for (let i = 0; i < n; i++) if (t < C[i + 1]) return i + c1((t - C[i]) / Math.max(.001, C[i + 1] - C[i])); return n };
const partial = (P, u) => { const i = Math.min(P.length - 1, Math.floor(u)), q = i >= P.length - 1 ? P[P.length - 1] : [lerp(P[i][0], P[i + 1][0], u - i), lerp(P[i][1], P[i + 1][1], u - i)];
  return { d: 'M' + [...P.slice(0, i + 1), q].map(a => a[0].toFixed(1) + ' ' + a[1].toFixed(1)).join('L'), q } };
const pop = (el, k) => { el.style.transform = `scale(${Math.max(.001, k)})`; el.style.opacity = k > 0 ? 1 : 0 };

/* ---------- charts ---------- */

G['bars-grow'] = p => { const I = p.items, n = I.length, sl = 832 / n, bw = sl * .78, top = p.title ? 620 : 520, mx = Math.max(...I.map(x => x.value)) || 1, hot = hotIndex(I, maxIndex(I));
  return { html: pan() + head(p) + line('M124 1096H956', 'ink', 5, 'data-d=".2,.7"') + I.map((x, i) => { const cx = 124 + sl * (i + .5);
      return `<rect class="b f-${i === hot ? 'accent' : 'soft'}" x="${cx - bw / 2}" width="${bw}" rx="14" height="0" y="1094"/>` + tx(cx, 0, num(p, x.value), 50, 'ink', { a: 'middle', f: 'fd', w: sl - 8, k: 'v' }) +
        tx(cx, 1158, x.label, 42, 'muted', { o: `data-o="${.3 + i * .08}"`, a: 'middle', w: sl - 10 }) }).join(''),
    seek: (t, $) => I.forEach((x, i) => { const k = at(t, x.at, x.at + .8, bk), h = Math.max(0, x.value / mx * (1094 - top) * k), b = $('.b')[i], v = $('.v')[i];
      b.setAttribute('y', 1094 - h); b.setAttribute('height', h); v.setAttribute('y', 1072 - h); v.textContent = num(p, x.value * at(t, x.at, x.at + .8), x.value); v.style.opacity = at(t, x.at, x.at + .2) }) } };

G['bars-race'] = p => { const I = p.items, n = I.length, y0 = p.title ? 550 : 460, rh = Math.min(152, (1180 - y0) / n), bh = rh * .74, mx = Math.max(...I.flatMap(x => [x.from, x.value])) || 1,
    hot = hotIndex(I, maxIndex(I)), gap = mx * .05;
  return { html: pan() + head(p) + I.map((x, i) => `<g class="r">${tx(124, bh / 2 + 17, x.label, 48, 'ink', { w: 236 })}<rect class="b f-${i === hot ? 'accent' : 'soft'}" x="380" height="${bh}" rx="16"/>${tx(0, bh / 2 + 18, num(p, x.value), 50, 'ink', { f: 'fd', w: 150, k: 'v' })}</g>`).join(''),
    seek: (t, $) => { const k = at(t, Math.min(.9, p.land - .6), p.land, eio), v = I.map(x => lerp(x.from, x.value, k)), g = at(t, .25, .85), off = (1180 - y0 - n * rh) / 2;
      I.forEach((x, i) => { const y = v.reduce((s, a, j) => j === i ? s : s + c1((a - v[i]) / gap / 2 + .5 + (a === v[i] ? (j < i ? .5 : -.5) : 0)), 0), w = Math.max(6, v[i] / mx * 410 * g), r = $('.r')[i];
        r.setAttribute('transform', `translate(0 ${y0 + off + y * rh})`); r.style.opacity = g; $('.b')[i].setAttribute('width', w); const e = $('.v')[i]; e.setAttribute('x', 398 + w); e.textContent = num(p, v[i], x.value) }) } } };

G['line-climb'] = p => { const I = p.items, n = I.length, lo = p.min ?? 0, hi = Math.max(...I.map(x => x.value)), nt = p.title ? 600 : 530, P = I.map((x, i) => [150 + i * 780 / (n - 1), 1080 - (x.value - lo) / ((hi - lo) || 1) * 370]), C = I.map(x => x.at);
  return { html: pan() + head(p) + tx(124, nt, num(p, I.reduce((a, b) => num(p, b.value).length > num(p, a).length ? b.value : a, I[0].value)), 100, 'accent', { f: 'fd', k: 'v' }) +
      [0, 1, 2, 3].map(i => line(`M124 ${699 + i * 127}H956`, 'line', 3, `data-d="${.2 + i * .08},.9"`)).join('') + '<path class="ar f-accent" opacity=".16"/><path class="ln s-accent" stroke-width="14" stroke-linejoin="round"/><circle class="dt f-accent" r="26" stroke="var(--paper)" stroke-width="9"/>' +
      I.map((x, i) => x.label ? tx(150 + i * 780 / (n - 1), 1156, x.label, 40, 'muted', { o: `data-o="${.3 + i * .06}"`, a: 'middle', w: Math.min(150, 780 / (n - 1) - 10) }) : '').join(''),
    seek: (t, $) => { const u = along(t, C, p.auto), { d, q } = partial(P, u), i = Math.min(n - 2, Math.floor(u)), on = t >= C[0] - .1 ? 1 : 0;
      $('.ln')[0].setAttribute('d', d); $('.ln')[0].style.opacity = on; $('.ar')[0].setAttribute('d', `${d}L${q[0]} 1080L150 1080Z`); $('.ar')[0].style.opacity = on * .16;
      $('.dt')[0].setAttribute('transform', `translate(${q[0]} ${q[1]}) scale(${at(t, C[0] - .2, C[0] + .1, bk)})`); $('.v')[0].style.opacity = at(t, C[0] - .2, C[0]); $('.v')[0].textContent = num(p, lerp(I[i].value, I[i + 1].value, u - i), u >= n - 1 ? I[n - 1].value : Math.max(...I.map(x => dec(x.value))) ? 1.1 : 1) } } };

G['lines-cross'] = p => { const N = 41, curve = f => Array.from({ length: N }, (_, i) => f(i / (N - 1))), I = p.items, V = I.map((x, j) => x.values || curve(u => j ? 8 + 84 * Math.pow(u, 1.7) : 82 - 70 * Math.pow(u, 1.6)));
  const lo = Math.min(0, ...V.flat()), hi = Math.max(...V.flat()), P = V.map(v => v.map((y, i) => [140 + i * 760 / (v.length - 1), 1030 - (y - lo) / ((hi - lo) || 1) * 380])), m = V[0].length;
  let u = m - 1; for (let i = 0; i < m - 1; i++) { const a = V[0][i] - V[1][i], b = V[0][i + 1] - V[1][i + 1]; if (a * b <= 0 && a !== b) { u = i + a / (a - b); break } }
  const X = partial(P[0], u).q, up = P[1][m - 1][1] <= P[0][m - 1][1], hot = hotIndex(I, 1);
  return { html: pan() + head(p) + line('M124 1110H956M124 1110V590', 'ink', 5, 'data-d=".2,.8"') + [0, 1].map(j => `<path class="l s-${j === hot ? 'accent' : 'muted'}" stroke-width="14" stroke-linejoin="round"/>`).join('') +
      [0, 1].map(j => { const above = j ? up : !up; return tx(944, P[j][m - 1][1] + (above ? -36 : 62), I[j].label, 50, j === hot ? 'accent' : 'muted', { a: 'end', f: j === hot ? 'fd' : 'fb', w: 420, o: `data-o="${p.land + .6}"` }) }).join('') +
      `<circle cx="${X[0]}" cy="${X[1]}" r="38" class="s-ink" stroke-width="8" data-p="${p.land}"/>` + (p.mark ? pill(X[0] > 720 ? X[0] - 190 : Math.min(700, Math.max(330, X[0])), X[0] > 720 ? Math.min(1040, X[1] + 130) : Math.max(620, X[1] - 140), 90, p.mark, { o: `data-p="${p.land + .12}"`, c: 'ink', t: 'paper', z: 46, max: 480 }) : ''),
    seek: (t, $) => { const k = t < p.land ? u * at(t, .6, p.land, lin) : lerp(u, m - 1, at(t, p.land, p.land + .8, eo)); $('.l').forEach((e, j) => { e.setAttribute('d', partial(P[j], k).d); e.style.opacity = t > .6 ? 1 : 0 }) } } };

const SEG = ['accent', 'ink', 'muted', 'soft', 'tint'];
// segment colors: the highlighted part is accent, the rest take the other theme tones in order
const tones = (I, hot) => { let k = 1; return I.map((x, i) => i === hot ? 'accent' : SEG[k++]) };

G['donut-split'] = p => { const I = p.items, n = I.length, sum = I.reduce((a, x) => a + x.value, 0) || 1, C = TAU * 170, hot = hotIndex(I, maxIndex(I)), tn = tones(I, hot), cy = p.title ? 860 : 805, pc = v => Math.round(v / sum * 100) + '%'; let o = 0;
  const A = I.map(x => { const a = o; o += x.value / sum; return a });
  return { html: pan() + head(p) + I.map((x, i) => `<circle class="sg s-${tn[i]}" style="stroke-linecap:butt" cx="350" cy="${cy}" r="170" stroke-width="92" transform="rotate(${A[i] * 360 - 90} 350 ${cy})"/>`).join('') + tx(350, cy + 27, pc(I[hot].value), 80, 'ink', { a: 'middle', f: 'fd', w: 220, k: 'v' }) +
      I.map((x, i) => { const y = cy + (i - (n - 1) / 2) * Math.min(120, 580 / n); return `<g data-l="${x.at}"><rect x="610" y="${y - 38}" width="50" height="50" rx="12" class="f-${tn[i]}"/>${tx(682, y, x.label, 46, 'ink', { w: 274 })}${tx(682, y + 40, p.suffix || p.prefix ? num(p, x.value) : pc(x.value), 34, 'muted', { w: 274 })}</g>` }).join(''),
    seek: (t, $) => { I.forEach((x, i) => { const k = at(t, x.at, x.at + .7, eio), s = $('.sg')[i]; s.style.strokeDasharray = `${C * x.value / sum * k} ${C}`; s.style.opacity = k ? 1 : 0 });
      const k = at(t, I[hot].at, I[hot].at + .8); $('.v')[0].textContent = Math.round(I[hot].value / sum * 100 * k) + '%'; $('.v')[0].style.opacity = k ? 1 : 0 } } };

G['ring-progress'] = p => { const C = TAU * 248, f = c1(p.value / (p.of || 100)), q = p.suffix == null && !p.of ? { ...p, suffix: '%' } : p;
  return { html: '<circle cx="540" cy="805" r="315" class="f-paper" data-p="0"/><circle cx="540" cy="805" r="248" class="s-soft" stroke-width="56" data-o=".3"/><circle class="rg s-accent" cx="540" cy="805" r="248" stroke-width="56" transform="rotate(-90 540 805)"/>' +
      tx(540, p.sub ? 845 : 865, num(q, p.value), 170, 'ink', { a: 'middle', f: 'fd', w: 400, k: 'v' }) + (p.sub ? tx(540, 925, p.sub, 50, 'muted', { o: 'data-o=".6"', a: 'middle', w: 330 }) : ''),
    seek: (t, $) => { const k = at(t, .4, p.land), r = $('.rg')[0], v = $('.v')[0]; r.style.strokeDasharray = `${C * f * k} ${C}`; r.style.opacity = k * f > .002 ? 1 : 0; v.textContent = num(q, p.value * k, p.value); v.style.opacity = at(t, .25, .45) } } };

G['stack-shift'] = p => { const I = p.items, n = I.length, S = k => { const s = I.reduce((a, x) => a + x[k], 0) || 1; return I.map(x => x[k] / s) }, a = S('from'), b = S('value'), hot = hotIndex(I, b.map((x, i) => x - a[i]).reduce((m, x, i, A) => x > A[m] ? i : m, 0)), tn = tones(I, hot), on = { accent: 'on', ink: 'paper', muted: 'paper', soft: 'ink', tint: 'ink' }, y0 = p.title ? 590 : 500, t1 = Math.min(1.3, p.land * .45);
  return { html: pan() + head(p) + [p.before || 'Before', p.after || 'After'].map((s, r) => tx(124, y0 + 52 + r * 280, s, 50, 'ink', { o: `data-o="${.2 + r * t1}"` }) + I.map((x, i) => `<g class="q"><rect class="f-${tn[i]}" height="136" rx="14"/>${tx(0, 84, x.label, 44, on[tn[i]], { a: 'middle', k: 'ql', w: Math.max(70, 832 * Math.max(r ? b[i] : 0, a[i]) - 26) })}</g>`).join('')).join(''),
    seek: (t, $) => { const k = at(t, Math.max(t1 + .6, p.land - 1.1), p.land, eio); [0, 1].forEach(r => { const g = at(t, .35 + r * t1, 1 + r * t1); let x = 124; I.forEach((_, i) => { const W = 832 * (r ? lerp(a[i], b[i], k) : a[i]) * g, q = $('.q')[r * n + i], l = q.children[1];
      q.setAttribute('transform', `translate(${x} ${y0 + 82 + r * 280})`); q.children[0].setAttribute('width', Math.max(0, W - 8)); l.setAttribute('x', (W - 8) / 2); l.style.opacity = c1((W - 22 - (l._w || 120)) / 3); x += W }) }) } } };

G['funnel-drop'] = p => { const I = p.items, n = I.length, y0 = p.title ? 550 : 420, H = Math.min(190, (1210 - y0) / n), W = i => lerp(900, 330, i / (n - 1 || 1)), hot = hotIndex(I, n - 1), z = Math.min(60, H * .38), off = (1210 - y0 - H * n) / 2;
  return { html: headW(p) + I.map((x, i) => { const y = y0 + off + i * H, w = W(i), b = i < n - 1 ? W(i + 1) + 26 : w - 40, c = i === hot ? 'on' : 'ink'; return `<g data-u="${x.at}"><path d="M${540 - w / 2} ${y}H${540 + w / 2}L${540 + b / 2} ${y + H - 18}H${540 - b / 2}Z" class="f-${i === hot ? 'accent' : 'paper'}"/>${tx(540, y + (H - 18) * .5, num(p, x.value), z, c, { a: 'middle', f: 'fd', w: b - 40 })}${tx(540, y + (H - 18) * .82, x.label, z * .66, c, { a: 'middle', w: b - 40 })}</g>` }).join('') } };

G['dots-share'] = p => { const N = p.of, v = p.value, R = N <= 5 ? 1 : N <= 10 ? 2 : 3, cols = Math.ceil(N / R), w = Math.min(170, 850 / cols), s = Math.min(1, w / 160, 1.15 / (R > 2 ? 1.5 : 1)), rh = 205 * s, yb = p.sub ? 1060 : 1110, yc = (620 + yb) / 2, o0 = .4, st = Math.min(.09, .8 / N), T0 = Math.max(o0 + N * st + .15, p.land - v * .16), dt = Math.max(.01, (p.land - T0) / v);
  return { html: pan() + `<text class="fd c-ink" x="540" y="560" font-size="110" text-anchor="middle" data-u=".15"><tspan class="c-accent">${v}</tspan> out of ${N}</text>` + Array.from({ length: N }, (_, i) => { const r = Math.floor(i / cols), inRow = Math.min(cols, N - r * cols), x = 540 + (i % cols - (inRow - 1) / 2) * w, y = yc + (r - (R - 1) / 2) * rh; return `<g transform="translate(${x} ${y}) scale(${s})"><g data-p="${o0 + i * st}"><circle class="h" r="36" cy="-56"/><path class="h" d="M-56 62V44A56 52 0 0 1 56 44V62Z"/></g></g>` }).join('') + (p.sub ? tx(540, 1156, p.sub, 54, 'muted', { o: 'data-o=".5"', a: 'middle' }) : ''),
    seek: (t, $) => $('.h').forEach((h, i) => h.style.fill = (i >> 1) < v && t >= T0 + (i >> 1) * dt ? 'var(--accent)' : 'var(--rk-soft)') } };

G['scatter-trend'] = p => { const J = [-.04, .06, -.05, .07, -.06, .03, -.04, .06, -.07, .05, -.03, .06], dn = p.trend === 'down', D = p.points || J.map((j, i) => [(i + .5) / 12, c1((dn ? 1 - (i + .5) / 12 : (i + .5) / 12) * .84 + .08 + j)]), n = D.length;
  const X = D.map(a => a[0]), Y = D.map(a => a[1]), sc = (A, v) => p.points ? .04 + .92 * (v - Math.min(...A)) / ((Math.max(...A) - Math.min(...A)) || 1) : v, P = D.map(([x, y]) => [160 + sc(X, x) * 770, 1060 - sc(Y, y) * 460]);
  const mx = P.reduce((a, q) => a + q[0], 0) / n, my = P.reduce((a, q) => a + q[1], 0) / n, m = P.reduce((a, q) => a + (q[0] - mx) * (q[1] - my), 0) / (P.reduce((a, q) => a + (q[0] - mx) ** 2, 0) || 1), F = x => Math.max(580, Math.min(1070, my + m * (x - mx))), e = Math.max(.8, p.land - .9);
  return { html: pan() + head(p) + line('M130 1090H950M130 1090V560', 'ink', 5, 'data-d=".2,.8"') + P.map((q, i) => `<circle cx="${q[0]}" cy="${q[1]}" r="${n > 18 ? 17 : 23}" class="f-muted" data-p="${.5 + i / n * (e - .5)}"/>`).join('') + line(`M150 ${F(150)}L930 ${F(930)}`, 'accent', 14, `data-d="${p.land - .8},${p.land}"`) +
      (p.x ? tx(950, 1156, p.x, 44, 'muted', { o: 'data-o=".5"', a: 'end', w: 500 }) : '') + (p.y_label ? `<g transform="translate(108 1085) rotate(-90)">${tx(0, 0, p.y_label, 38, 'muted', { o: 'data-o=".5"', w: 480 })}</g>` : '') } };

G['gauge-needle'] = p => { const lo = p.min ?? 0, hi = p.max ?? 100, f = c1((p.value - lo) / ((hi - lo) || 1)), P = d => [540 + 300 * Math.cos(d * Math.PI / 180), 970 + 300 * Math.sin(d * Math.PI / 180)].map(v => v.toFixed(1)).join(' '), tone = p.good === 'low' ? ['accent', 'muted', 'soft'] : ['soft', 'muted', 'accent'];
  return { html: pan() + head(p) + [[180, 238], [242, 298], [302, 360]].map(([a, b], i) => `<path d="M${P(a)}A300 300 0 0 1 ${P(b)}" class="s-${tone[i]}" style="stroke-linecap:butt" stroke-width="76" data-d="${.2 + i * .2},${.6 + i * .2}"/>`).join('') + '<g class="nd"><path d="M524 970L540 714L556 970Z" class="f-ink"/></g><circle cx="540" cy="970" r="40" class="f-ink" data-p=".4"/>' + tx(540, 1120, num(p, p.value), 100, 'ink', { a: 'middle', f: 'fd', w: 400, k: 'v' }) +
      (p.low ? tx(240, 1040, p.low, 40, 'muted', { o: 'data-o=".5"', a: 'middle', w: 200 }) : '') + (p.high ? tx(840, 1040, p.high, 40, 'muted', { o: 'data-o=".5"', a: 'middle', w: 200 }) : '') + (p.sub ? tx(540, 1180, p.sub, 42, 'muted', { o: 'data-o=".6"', a: 'middle' }) : ''),
    seek: (t, $) => { const a = Math.min(.8, p.land * .4), k = at(t, a, p.land, bk), g = $('.nd')[0]; g.setAttribute('transform', `rotate(${Math.max(-92, Math.min(92, -90 + 180 * f * k)) + (t > p.land ? Math.sin((t - p.land) * 9) * 1.2 * Math.exp(-(t - p.land) * .8) : 0)} 540 970)`); g.style.opacity = at(t, .4, .6); const v = $('.v')[0]; v.textContent = num(p, lerp(lo, p.value, at(t, a, p.land)), p.value); v.style.opacity = at(t, a, a + .2) } } };

G['streak-grid'] = p => { const v = p.value, N = Math.max(v, p.of || Math.ceil(v / 7) * 7), R = Math.ceil(N / 7), y0 = 560, S = Math.min(121, 630 / R), c = S * .88, x0 = 540 - (S * 7 - (S - c)) / 2, st = (p.land - .6) / v, pos = i => [x0 + (i % 7) * S, y0 + Math.floor(i / 7) * S + (630 - R * S) / 2];
  return { html: pan() + tx(124, 494, p.title || 'Days in a row', 62, 'ink', { o: 'data-u=".15"', f: 'fd', w: 620 }) + tx(956, 502, num(p, v), 90, 'accent', { a: 'end', f: 'fd', w: 190, k: 'v' }) + Array.from({ length: N }, (_, i) => { const [x, y] = pos(i); return `<rect x="${x}" y="${y}" width="${c}" height="${c}" rx="${c * .19}" class="f-soft" data-p="${.05 + i * .4 / N}"/>` }).join('') +
      Array.from({ length: v }, (_, i) => { const [x, y] = pos(i); return `<g data-p="${.6 + i * st}"><rect x="${x}" y="${y}" width="${c}" height="${c}" rx="${c * .19}" class="f-accent"/>${tick(x + c / 2, y + c / 2, c / 106)}</g>` }).join(''),
    seek: (t, $) => { const k = t < .6 ? 0 : Math.min(v, Math.floor((t - .6) / st) + 1), e = $('.v')[0]; e.textContent = num(p, k); e.style.opacity = at(t, .3, .5) } } };

/* ---------- bullets and lists ---------- */

G['bullets-focus'] = p => { const I = p.items, n = I.length, y0 = p.title ? 555 : 420, H = Math.min(156, (1215 - y0) / n), h = H * .82, off = (1215 - y0 - H * n) / 2;
  return { html: headW(p) + I.map((x, i) => { const y = y0 + off + i * H; return `<g class="b"><rect class="bg" x="90" y="${y}" width="900" height="${h}" rx="26"/><circle class="dot" cx="${164}" cy="${y + h / 2}" r="20"/>${tx(220, y + h / 2 + 19, x.label, 54, 'ink', { w: 730, l: h > 110 ? 2 : 1, k: 'lb' })}</g>` }).join(''),
    seek: (t, $) => I.forEach((x, i) => { const k = at(t, x.at, x.at + .4), on = t >= x.at && (i === n - 1 || t < I[i + 1].at), b = $('.b')[i]; b.style.opacity = k * (on ? 1 : .78); b.style.transform = `translateX(${-90 * (1 - k)}px) scale(${on ? 1.03 : 1})`; $('.bg')[i].style.fill = on ? 'var(--accent)' : 'var(--paper)'; $('.dot')[i].style.fill = on ? 'var(--rk-on)' : 'var(--accent)'; $('.lb')[i].style.fill = on ? 'var(--rk-on)' : 'var(--ink)' }) } };

G['checklist-tick'] = p => { const I = p.items, n = I.length, y0 = p.title ? 550 : 440, H = Math.min(150, (1190 - y0) / n), b = Math.min(86, H * .62), off = (1190 - y0 - H * n) / 2;
  return { html: pan() + head(p) + I.map((x, i) => { const y = y0 + off + i * H + (H - b) / 2; return `<g data-l="${.2 + i * .1}"><rect x="124" y="${y}" width="${b}" height="${b}" rx="20" class="s-ink" stroke-width="7"/>${tx(124 + b + 36, y + b / 2 + 19, x.label, 54, 'ink', { w: 796 - b, l: H > 110 ? 2 : 1 })}</g><g data-p="${x.at}"><rect x="${120.5}" y="${y - 3.5}" width="${b + 7}" height="${b + 7}" rx="22" class="f-accent"/>${tick(124 + b / 2, y + b / 2, b / 72)}</g>` }).join('') } };

G['cards-numbered'] = p => { const I = p.items, n = I.length, hot = hotIndex(I, n - 1), st = Math.min(62, 124 / Math.max(1, n - 1));
  return { html: I.map((x, i) => { const c = i === hot ? 'on' : 'ink'; return `<g class="cd"><rect x="110" y="560" width="860" height="560" rx="40" class="f-${i === hot ? 'accent' : 'paper'}" stroke="rgba(0,0,0,.14)" stroke-width="3"/>${tx(310, 960, x.n ?? i + 1, 340, i === hot ? 'on' : 'accent', { a: 'middle', f: 'fd', w: 290 })}${tx(490, x.sub ? 822 : 868, x.label, 84, c, { f: 'fd', w: 440, l: 2 })}${x.sub ? tx(490, 944, x.sub, 50, c, { w: 440, l: 2 }) : ''}</g>` }).join(''),
    seek: (t, $) => I.forEach((x, i) => { const k = at(t, x.at, x.at + .5), b = I.slice(i + 1).reduce((a, y) => a + at(t, y.at, y.at + .5), 0), g = $('.cd')[i]; g.style.opacity = k ? 1 : 0; g.style.transform = `translateY(${900 * (1 - k) - b * (st + 12)}px) scale(${1 - b * .05}) rotate(${(1 - k) * 8}deg)` }) } };

G['countdown-three'] = p => { const I = p.items, n = I.length, hot = hotIndex(I, n - 1), C = TAU * 282;
  return { html: I.map((x, i) => `<g class="n3"><circle cx="540" cy="715" r="250" class="f-${i === hot ? 'accent' : 'paper'}"/>${tx(540, 845, n - i, 370, i === hot ? 'on' : 'ink', { a: 'middle', f: 'fd', w: 400 })}${pill(540, 1110, 150, x.label, { z: 72, max: 900, min: 480, f: 'fd', l: 2 })}</g>`).join('') + '<circle class="sw s-accent" cx="540" cy="715" r="282" stroke-width="20" transform="rotate(-90 540 715)"/>',
    seek: (t, $) => { let cur = -1; I.forEach((x, i) => { if (t >= x.at) cur = i; const o = i < n - 1 ? at(t, I[i + 1].at - .2, I[i + 1].at) : 0, k = at(t, x.at, x.at + .35, bk), g = $('.n3')[i]; g.style.opacity = k > 0 && o < 1 ? 1 - o : 0; g.style.transform = `scale(${Math.max(.001, k * (1 + o * .4))})` });
      const s = $('.sw')[0]; s.style.opacity = cur < 0 ? 0 : 1; s.style.strokeDasharray = `${C * (cur < 0 ? 0 : cur === n - 1 ? at(t, I[cur].at, I[cur].at + .7) : c1((t - I[cur].at) / (I[cur + 1].at - I[cur].at)))} ${C}` } } };

G['strike-swap'] = p => { const I = p.items, n = I.length, y0 = p.title ? 560 : 440, H = Math.min(214, (1215 - y0) / n), off = (1215 - y0 - H * n) / 2;
  return { html: headW(p) + I.map((x, i) => { const y = y0 + off + i * H; return `<g data-l="${.2 + i * .12}"><rect x="90" y="${y}" width="900" height="86" rx="20" class="f-paper"/>${tx(130, y + 60, x.out, 50, 'muted', { w: 820, k: 'ot' })}</g><path class="st s-accent" stroke-width="12"/>` + pill(150, y + 124, 96, x.label, { o: `data-l="${x.at + .3}"`, c: 'accent', t: 'on', z: 54, max: 840, a: 'start', f: 'fd' }) }).join(''),
    seek: (t, $) => I.forEach((x, i) => { const k = at(t, x.at, x.at + .35, eio), e = $('.st')[i], y = y0 + off + i * H + 45; e.setAttribute('d', `M116 ${y}H${116 + ((($('.ot')[i]._w) || 400) + 28) * k}`); e.style.opacity = k ? 1 : 0 }) } };

G['pills-unroll'] = p => { const I = p.items, n = I.length, y0 = p.title ? 560 : 420, H = Math.min(156, (1215 - y0) / n), h = H * .8, r = h / 2, off = (1215 - y0 - H * n) / 2;
  return { html: headW(p) + I.map((x, i) => { const y = y0 + off + i * H + h / 2; return `<g class="pi"><rect class="f-paper" y="${y - r}" height="${h}" rx="${r}"/><circle class="f-accent" cy="${y}" r="${r}"/>${tx(0, y + h * .17, x.n ?? i + 1, h * .48, 'on', { a: 'middle', f: 'fd', w: h * .8 })}${tx(0, y + 19, x.label, 56, 'ink', { w: 730 })}</g>` }).join(''),
    seek: (t, $) => I.forEach((x, i) => { const g = $('.pi')[i], [R, c, N, w] = g.children, W = h + 28 + (w._w || 400) + 56, k = at(t, x.at + .2, x.at + .7, eio), X = lerp(540 - r, 540 - W / 2, k); R.setAttribute('x', X); R.setAttribute('width', lerp(h, W, k)); c.setAttribute('cx', X + r); N.setAttribute('x', X + r); w.setAttribute('x', X + h + 28); w.style.opacity = at(t, x.at + .4, x.at + .7);
      pop(g, at(t, x.at, x.at + .3, bk)) }) } };

G['do-dont'] = p => { const col = (side, x, head, c, o) => { const L = p.items.filter(i => (i.side || 'right') === side), m = L.length, H = Math.min(150, 520 / Math.max(m, 1)); return `<g data-u="${side === 'left' ? .05 : .2}"><rect x="${x}" y="430" width="460" height="770" rx="34" class="f-${c}"/>${tx(x + 44, 548, head, 84, o, { f: 'fd', w: 380 })}</g>` +
      L.map((i, j) => { const y = 660 + j * H; return `<g data-l="${i.at}">${side === 'right' ? tick(x + 62, y, 1.1) : line(`M${x + 44} ${y - 18}l36 36m0 -36l-36 36`, 'accent', 11)}${tx(x + 104, y + 16, i.label, 46, o, { w: 330, l: 2 })}</g>` }).join('') };
  return { html: col('left', 70, p.left || 'Don’t', 'paper', 'ink') + col('right', 550, p.right || 'Do', 'accent', 'on') } };

/* ---------- numbers ---------- */

G['count-up'] = p => ({ html: `<g class="bg0"><rect x="110" y="590" width="860" height="${p.sub ? 440 : 360}" rx="44" class="f-paper"/>${tx(540, p.sub ? 820 : 850, num(p, p.value), 240, 'accent', { a: 'middle', f: 'fd', w: 780, k: 'v' })}${p.sub ? tx(540, 940, p.sub, 70, 'ink', { a: 'middle', w: 780 }) : ''}</g>` + Array.from({ length: 16 }, (_, i) => `<rect class="cf f-${i % 3 ? 'accent' : 'paper'}" x="-13" y="-30" width="26" height="60" rx="13"/>`).join(''),
  seek: (t, $) => { const h = t > p.land ? 1 + .08 * Math.sin(Math.PI * c1((t - p.land) / .35)) : 1; pop($('.bg0')[0], at(t, 0, .4, bk) * h); $('.v')[0].textContent = num(p, p.value * at(t, .2, p.land), p.value);
    $('.cf').forEach((c, i) => { const a = i / 16 * TAU, k = p.burst === false ? 0 : at(t, p.land, p.land + .8); c.setAttribute('transform', `translate(${540 + Math.cos(a) * (300 + k * 190)} ${808 + Math.sin(a) * (160 + k * 230)}) rotate(${a * 57.3 + 90})`); c.style.opacity = k > 0 && k < 1 ? 1 - k * k : 0 }) } });

G['odometer-roll'] = p => { const S = [...num(p, p.value)], wide = c => /\d/.test(c) ? 184 : /[.,]/.test(c) ? 56 : 130, tot = S.reduce((a, c) => a + wide(c), 0), k = Math.min(1, 940 / tot), H = 300 * k, y0 = 780 - H / 2, D = S.filter(c => /\d/.test(c)).length; let x = 540 - tot * k / 2, d = 0; const O = [];
  const body = S.map(c => { const w = wide(c) * k, x0 = x; x += w; if (!/\d/.test(c)) return tx(x0 + w / 2, y0 + H * .755, c, 220 * k, 'w', { a: 'middle', f: 'fd', w, o: 'data-o=".2"' }); const j = d++; O.push(+c);
    return `<rect x="${x0 + 8 * k}" y="${y0}" width="${w - 16 * k}" height="${H}" rx="${26 * k}" class="f-paper" data-u="${j * .05}"/><g clip-path="url(#${p.id}-odo)"><g class="od">${Array.from({ length: 11 + +c }, (_, n) => `<text class="fd c-${j < (p.lead ?? 0) ? 'accent' : 'ink'}" x="${x0 + w / 2}" y="${y0 + H * .755 + n * H}" font-size="${220 * k}" text-anchor="middle">${n % 10}</text>`).join('')}</g></g>` }).join('');
  return { html: (p.title ? tx(540, y0 - 70, p.title, 78, 'w', { o: 'data-u=".1"', a: 'middle', f: 'fd', w: 900 }) : '') + `<defs><clipPath id="${p.id}-odo"><rect x="0" y="${y0}" width="1080" height="${H}"/></clipPath></defs>` + body + (p.sub ? tx(540, y0 + H + 90, p.sub, 60, 'w', { o: 'data-o=".5"', a: 'middle', w: 900 }) : ''),
    // a wide display font: shrink every digit to fit its card
    fit: $ => { const T = $('.od text'), z = 220 * k; T.forEach(e => e.setAttribute('font-size', z)); const q = Math.min(1, 148 * k / Math.max(1, ...T.slice(0, 40).map(e => e.getComputedTextLength()))); T.forEach(e => { e.setAttribute('font-size', z * q); e.setAttribute('dy', -z * (1 - q) * .36) }) },
    seek: (t, $) => $('.od').forEach((g, j) => { g.setAttribute('transform', `translate(0 ${-H * (10 + O[j]) * at(t, .25 + j * .06, p.land - (D - 1 - j) * Math.min(.18, p.land * .5 / D))})`); g.style.opacity = at(t, .15, .35) }) } };

G['before-after-num'] = p => { const [a, b] = p.items, s = Math.max(a.at + .5, b.at - .75);
  return { html: `<g data-l="${a.at}"><rect x="70" y="450" width="720" height="280" rx="36" class="f-paper"/>${tx(120, 530, a.label || 'Before', 48, 'muted', { w: 620 })}${tx(120, 676, a.text, 136, 'ink', { f: 'fd', w: 620, k: 'ot' })}</g><path class="st s-accent" stroke-width="16"/>` + line('M300 762C300 872 380 892 450 892', 'w', 16, `data-d="${b.at - .4},${b.at - .05}"`) + line('M412 848L460 892L412 936', 'w', 16, `data-d="${b.at - .12},${b.at + .1}"`) +
      `<g data-p="${b.at}"><rect x="490" y="800" width="520" height="340" rx="36" class="f-accent"/>${tx(540, 886, b.label || 'After', 48, 'on', { w: 420 })}${tx(540, 1060, b.text, 140, 'on', { f: 'fd', w: 420 })}</g>`,
    seek: (t, $) => { const k = at(t, s, s + .35, eio), e = $('.st')[0]; e.setAttribute('d', `M112 636H${112 + (($('.ot')[0]._w || 400) + 18) * k}`); e.style.opacity = k ? 1 : 0 } } };

/* ---------- steps and flows ---------- */

G['timeline-steps'] = p => { const I = p.items, n = I.length, T = p.title ? 1 : 0, sp = Math.min(202, (T ? 540 : 640) / (n - 1)), y0 = (T ? 850 : 805) - sp * (n - 1) / 2, r = Math.min(44, sp * .3), z = Math.min(68, sp * .42);
  return { html: pan() + head(p) + line(`M190 ${y0}V${y0 + sp * (n - 1)}`, 'soft', 14, 'data-d=".1,.5"') + '<path class="tl s-accent" stroke-width="14"/>' + I.map((x, i) => { const y = y0 + i * sp; return `<g data-p="${x.at}"><circle cx="190" cy="${y}" r="${r}" class="f-accent"/>${tx(190, y + r * .4, x.n ?? i + 1, r * 1.14, 'on', { a: 'middle', f: 'fd', w: r * 1.7 })}</g><g data-l="${x.at + .08}">${x.sub ? tx(280, y - z * .28, x.sub, Math.max(32, z * .6), 'muted', { w: 676 }) : ''}${tx(280, x.sub ? y + z * .72 : y + z * .36, x.label, z, 'ink', { f: 'fd', w: 676 })}</g>` }).join(''),
    seek: (t, $) => { const u = along(t, I.map(x => x.at)), e = $('.tl')[0]; e.setAttribute('d', `M190 ${y0}V${y0 + sp * u}`); e.style.opacity = t >= I[0].at ? 1 : 0 } } };

G['loop-cycle'] = p => { const I = p.items, n = I.length, C = TAU * 270, cy = n === 3 ? 850 : 805, P = I.map((x, i) => { const a = TAU * i / n - Math.PI / 2; return [540 + 270 * Math.cos(a), cy + 270 * Math.sin(a)] }), end = I[n - 1].at + .5, w2 = String(p.center || '').split(/\s+/);
  return { html: `<circle class="lp s-w" cx="540" cy="${cy}" r="270" stroke-width="14" transform="rotate(-90 540 ${cy})"/><circle class="tr f-accent" r="30" stroke="#fff" stroke-width="8"/>` + I.map((x, i) => `<g data-p="${x.at}"><rect class="bx" x="${P[i][0] - 145}" y="${P[i][1] - 70}" width="290" height="140" rx="70"/>${tx(P[i][0], P[i][1] + 22, x.label, 62, 'ink', { a: 'middle', f: 'fd', w: 236, k: 'bt' })}</g>`).join('') + (p.center ? tx(540, cy + 18, p.center, 54, 'w', { o: `data-o="${end}"`, a: 'middle', w: n === 4 ? 230 : 280, l: 2 }) : ''),
    seek: (t, $) => { const u = along(t, [...I.map(x => x.at), end]) / n, l = $('.lp')[0]; l.style.strokeDasharray = `${C * u} ${C}`; l.style.opacity = u ? 1 : 0; const a = (t - end) / 2.4, r = a * TAU - Math.PI / 2, d = $('.tr')[0]; d.style.opacity = t > end ? 1 : 0; d.setAttribute('transform', `translate(${540 + 270 * Math.cos(r)} ${cy + 270 * Math.sin(r)})`);
      const on = t > end ? Math.floor(a * n + .5) % n : -1; $('.bx').forEach((b, i) => { b.style.fill = i === on ? 'var(--accent)' : 'var(--paper)'; $('.bt')[i].style.fill = i === on ? 'var(--rk-on)' : 'var(--ink)' }) } } };

G['decision-tree'] = p => { const I = p.items, hot = hotIndex(I, 1), X = [290, 790];
  return { html: I.map((x, i) => line(`M540 650V730H${X[i]}V830`, 'w', 12, `stroke-linejoin="round" data-d="${x.at},${x.at + .5}"`)).join('') + `<g data-p="0"><rect x="130" y="470" width="820" height="184" rx="28" class="f-paper"/>${tx(540, 586, p.title, 70, 'ink', { a: 'middle', f: 'fd', w: 750, l: 2 })}</g>` +
      I.map((x, i) => pill(X[i], 742, 84, x.when || ['No', 'Yes'][i], { o: `data-p="${x.at + .3}"`, c: 'ink', t: 'paper', max: 400, min: 170 }) + `<g data-p="${x.at + .5}"><rect x="${X[i] - 215}" y="830" width="430" height="200" rx="28" class="f-${i === hot ? 'accent' : 'paper'}"/>${tx(X[i], 956, x.label, 70, i === hot ? 'on' : 'ink', { a: 'middle', f: 'fd', w: 370, l: 2 })}</g>`).join('') } };

G['gantt-plan'] = p => { const K = p.columns, m = K.length, cw = 832 / m, I = p.items, n = I.length, y0 = p.title ? 624 : 530, H = Math.min(140, (1180 - y0) / n), h = H * .78, hot = hotIndex(I, n - 1), tn = I.map((x, i) => i === hot ? ['accent', 'on'] : (i % 2 ? ['soft', 'ink'] : ['ink', 'paper'])), hy = p.title ? 580 : 486, a0 = I[0].at, a1 = I[n - 1].at + .8;
  return { html: pan() + head(p) + K.map((w, i) => tx(124 + cw * (i + .5), hy, w, 42, 'muted', { o: `data-o="${.2 + i * .06}"`, a: 'middle', w: cw - 12 }) + (i ? line(`M${124 + i * cw} ${hy + 26}V1176`, 'line', 3, 'data-d=".2,.8"') : '')).join('') + I.map((x, i) => `<rect class="gb f-${tn[i][0]}" x="${124 + x.from * cw}" y="${y0 + i * H}" height="${h}" rx="20" width="0"/>` + tx(150 + x.from * cw, y0 + i * H + h / 2 + 17, x.label, 48, tn[i][1], { o: `data-o="${x.at + .3}"`, w: Math.max(60, (x.to - x.from) * cw - 48) })).join('') + `<path class="td s-accent" d="M0 ${hy + 20}V1182" stroke-width="8"/>`,
    seek: (t, $) => { I.forEach((x, i) => $('.gb')[i].setAttribute('width', Math.max(.01, (x.to - x.from) * cw * at(t, x.at, x.at + .6)))); const d = $('.td')[0]; d.style.opacity = at(t, a0 - .2, a0) * (1 - at(t, a1, a1 + .3)); d.setAttribute('transform', `translate(${lerp(124, 956, at(t, a0, a1, lin))} 0)`) } } };

G['pyramid-build'] = p => { const I = p.items, n = I.length, H = Math.min(190, 790 / n), st = 800 / n, hot = hotIndex(I, n - 1), bot = 805 + H * n / 2;
  return { html: I.map((x, i) => { const w = 960 - i * st, b = w - st + 14, y = bot - (i + 1) * H, h = H - 16; return `<g class="py"><path d="M${540 - w / 2} ${y + h}L${540 - b / 2} ${y}H${540 + b / 2}L${540 + w / 2} ${y + h}Z" class="f-${i === hot ? 'accent' : 'paper'}"/>${tx(540, y + h * .66, x.label, Math.min(64, H * .42), i === hot ? 'on' : 'ink', { a: 'middle', f: 'fd', w: (w + b) / 2 - 50 })}</g>` }).join(''),
    seek: (t, $) => I.forEach((x, i) => { const a = x.at - .3, k = c1((t - a) / .4), g = $('.py')[i]; g.style.opacity = k ? 1 : 0; g.style.transform = `translateY(${-420 * (1 - k * k)}px) scale(1,${k >= 1 ? 1 - .12 * Math.sin(Math.PI * c1((t - a - .4) / .22)) : 1})` }) } };

/* ---------- compare and words ---------- */

G['scale-tip'] = p => { const win = p.wins || 'right', sg = win === 'right' ? 1 : -1, side = s => p.items.filter(i => (i.side || 'left') === s), lose = side(win === 'right' ? 'left' : 'right'), won = side(win), big = won.length === 1;
  const stack = (L, c, o, an) => L.map((x, i) => `<g ${an ? `data-u="${x.at}"` : ''}><rect x="-170" y="${80 - i * 80}" width="340" height="72" rx="16" class="f-${c}"/>${tx(0, 131 - i * 80, x.label, 44, o, { a: 'middle', w: 300 })}</g>`).join(''), pl = line('M-170 162H170', 'w', 14), bx = 310;
  return { html: line('M540 640V1100M400 1120H680', 'w', 22, 'data-d="0,.5"') + `<g class="bm">${line('M230 640H850', 'w', 22)}<circle cx="540" cy="640" r="34" class="f-accent"/></g><g class="pa">${stack(lose, 'paper', 'ink', 1)}${pl}</g><g class="pb"><g class="hv">${big ? `<rect x="-170" y="-50" width="340" height="202" rx="26" class="f-accent"/>${tx(0, 74, won[0].label, 68, 'on', { a: 'middle', f: 'fd', w: 296, l: 2 })}` : stack(won, 'accent', 'on', 0)}</g>${pl}</g>`,
    seek: (t, $) => { const a0 = p.land - .35, d = at(t, a0, p.land, k => c1(k) ** 2), s = t > p.land ? 1 - Math.exp(-(t - p.land) * 3) * Math.cos((t - p.land) * 9) : 0, f = lose[0].at, g = sg * (-11 * at(t, f, f + .9) * (1 - c1((t - p.land) * 8)) + 13 * s) * Math.PI / 180, o = at(t, .1, .5);
      $('.bm')[0].setAttribute('transform', `rotate(${g * 57.2958} 540 640)`); const L = -sg * bx, R = sg * bx; $('.pa')[0].setAttribute('transform', `translate(${540 + L * Math.cos(g)} ${680 + L * Math.sin(g)})`); $('.pb')[0].setAttribute('transform', `translate(${540 + R * Math.cos(g)} ${680 + R * Math.sin(g)})`); ['.bm', '.pa', '.pb'].forEach(q => $(q)[0].style.opacity = o); $('.hv')[0].style.opacity = d ? 1 : 0; $('.hv')[0].style.transform = `translateY(${-460 * (1 - d)}px)` } } };

G['quote-marker'] = p => { let L = [];
  return { html: pan(440, 740) + `<path d="M124 570Q124 510 184 500V530Q164 540 164 566H196V630H124ZM216 570Q216 510 276 500V530Q256 540 256 566H288V630H216Z" class="f-accent" data-p=".15"/><g class="ql"></g>` + (p.by ? tx(124, 1140, p.by, 44, 'muted', { o: 'data-o=".9"' }) : ''),
    fit: ($, svg) => { const g = $('.ql')[0], words = String(p.text).trim().split(/\s+/), bot = p.by ? 1070 : 1130, mk = (s, z) => { g.innerHTML = `<text class="fd" font-size="${z}">${esc(s)}</text>`; return g.firstChild.getComputedTextLength() }; let z = 96, lines;
      for (; z >= 48; z -= 4) { lines = []; let cur = ''; for (const w of words) { const n = cur ? cur + ' ' + w : w; if (cur && mk(n, z) > 832) { lines.push(cur); cur = w } else cur = n } lines.push(cur); if (lines.length * z * 1.32 <= bot - 670 && lines.every(s => mk(s, z) <= 836)) break }
      const full = lines.join(' '), m = p.mark ? full.toLowerCase().indexOf(p.mark.toLowerCase()) : -1, M = m < 0 ? [1e9, 1e9] : [m, m + p.mark.length], lh = z * 1.32, y0 = 670 + (bot - 670 - lines.length * lh) / 2 + z * .92; let o = 0;
      g.innerHTML = lines.map((s, i) => { const a = Math.max(0, Math.min(s.length, M[0] - o)), b = Math.max(0, Math.min(s.length, M[1] - o)); o += s.length + 1; L[i] = [a, b]; return `<g class="qg">${b > a ? `<rect class="mk f-accent" height="${z * 1.16}" y="${y0 + i * lh - z * .9}" rx="12"/>` : ''}<text class="fd c-ink" xml:space="preserve" x="124" y="${y0 + i * lh}" font-size="${z}">${esc(s.slice(0, a))}${b > a ? `<tspan class="hi">${esc(s.slice(a, b))}</tspan>` : ''}${esc(s.slice(b))}</text></g>` }).join('');
      L = [...g.children].map((q, i) => { const [a, b] = L[i], T = q.querySelector('text'); return b > a ? { r: q.querySelector('rect'), h: q.querySelector('.hi'), x: T.getStartPositionOfChar(a).x - 12, w: T.getSubStringLength(a, b - a) + 24, q } : { q } }) },
    seek: t => { const H = L.filter(l => l.r), st = Math.min(.4, Math.max(.05, (p.land - .9) / Math.max(1, L.length))); L.forEach((l, i) => { const k = at(t, .3 + i * st, .75 + i * st); l.q.style.opacity = k; l.q.style.transform = `translateY(${60 * (1 - k)}px)` });
      H.forEach((l, i) => { const k = at(t, p.land + i * .3, p.land + .5 + i * .3, eio); l.r.setAttribute('x', l.x); l.r.setAttribute('width', Math.max(.01, l.w * k)); l.h.style.fill = k > .5 ? 'var(--rk-on)' : 'var(--ink)' }) } } };

G['matrix-place'] = p => { const [x0, x1] = p.x || [], [y0, y1] = p.y_axis || [], cells = { 'top-left': [365, 605], 'top-right': [770, 605], 'bottom-left': [365, 935], 'bottom-right': [770, 935] }, cor = p.corner || 'top-left', cnt = {}, [hx, hy] = cells[cor];
  return { html: pan() + `<rect class="hl f-accent" x="${hx - 192}" y="${hy - 155}" width="384" height="310" rx="20"/>` + line('M567 440V1100M160 770H970', 'ink', 7, 'data-d=".1,.7"') + (x0 ? tx(172, 1170, x0, 46, 'muted', { o: 'data-o=".4"', w: 370 }) : '') + (x1 ? tx(960, 1170, x1, 46, 'muted', { o: 'data-o=".4"', a: 'end', w: 370 }) : '') +
      (y1 ? `<g transform="translate(136 450) rotate(-90)">${tx(0, 0, y1, 42, 'muted', { o: 'data-o=".4"', a: 'end', w: 300 })}</g>` : '') + (y0 ? `<g transform="translate(136 1090) rotate(-90)">${tx(0, 0, y0, 42, 'muted', { o: 'data-o=".4"', w: 300 })}</g>` : '') +
      p.items.map(x => { const n = p.items.filter(y => y.cell === x.cell).length, k = cnt[x.cell] = (cnt[x.cell] ?? -1) + 1, [cx, cy] = cells[x.cell], h = x.cell === cor; return pill(cx, cy + (k - (n - 1) / 2) * 98, 86, x.label, { o: `class="${h ? 'cp' : ''}" data-p="${x.at}"`, c: 'ink', t: 'paper', z: 44, max: 360, min: 300, pad: 24 }) }).join(''),
    seek: (t, $) => { const b = $('.hl')[0]; b.style.opacity = at(t, p.land, p.land + .4); const on = t > p.land + .1;
      $('.cp').forEach(g => { g.querySelector('rect').style.fill = on ? 'var(--paper)' : 'var(--ink)'; g.querySelector('text').style.fill = on ? 'var(--ink)' : 'var(--paper)' }) } } };

/* ---------- engine ---------- */

const CSS = `.rkm{position:absolute;inset:0;width:100%;height:100%;overflow:visible;--rk-soft:color-mix(in srgb,var(--ink) 17%,var(--paper));--rk-tint:color-mix(in srgb,var(--accent) 45%,var(--paper))}
.rkm .fd{font-family:var(--rk-display,"Display");font-weight:var(--display-weight,800);letter-spacing:-.02em}.rkm .fb{font-family:var(--rk-body,"Body");font-weight:700}.rkm .fm{font-family:var(--rk-mono,"Mono");font-weight:500}
.rkm .dom{position:relative;width:1080px;height:1920px;box-sizing:border-box}.rkm .dom *{box-sizing:border-box}
${['paper', 'ink', 'accent', 'muted'].map(c => [c, `var(--${c})`]).concat([['soft', 'var(--rk-soft)'], ['tint', 'var(--rk-tint)'], ['on', 'var(--rk-on,var(--paper))'], ['w', '#fff'], ['line', 'color-mix(in srgb,var(--ink) 16%,transparent)']]).map(([c, v]) => `.rkm .f-${c},.rkm .c-${c}{fill:${v}}.rkm .s-${c}{fill:none;stroke:${v};stroke-linecap:round}`).join('')}
.rkm .c-w{filter:drop-shadow(0 3px 10px rgba(0,0,0,.45))}
.rkm [data-p],.rkm .b,.rkm .bg0,.rkm .cd,.rkm .n3,.rkm .pi{transform-box:fill-box;transform-origin:50% 50%}.rkm .py{transform-box:fill-box;transform-origin:50% 100%}`;

// white-on-accent or paper-on-accent: the theme's paper unless it can't be read there, then the best of ink, white and near-black
function onAccent(svg) {
  const cs = getComputedStyle(svg), read = c => { svg.style.color = c; const m = getComputedStyle(svg).color, n = (m.match(/-?[\d.]+(?:e-?\d+)?/g) || [0, 0, 0]).slice(0, 3).map(Number), k = /^color\(/.test(m) ? 1 : 255; return n.map(v => { v /= k; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4 }).reduce((a, v, i) => a + v * [.2126, .7152, .0722][i], 0) };
  const A = read('var(--accent)'), ratio = c => { const L = read(c); return (Math.max(A, L) + .05) / (Math.min(A, L) + .05) }, C = ['var(--paper)', '#fff', 'var(--ink)', '#111'], best = ratio(C[0]) >= 3 ? C[0] : C.reduce((a, b) => ratio(b) > ratio(a) ? b : a);
  svg.style.color = ''; svg.style.setProperty('--rk-on', best); return cs }

function fitText(e) {
  const s = e.dataset.s, z = +e.dataset.z, w = +e.dataset.w, y = e._y ?? (e._y = e.getAttribute('y')), set = (q, n) => { e.textContent = q; e.setAttribute('font-size', n); return e.getComputedTextLength() };
  const W = set(s, z); e._w = W; if (W <= w || !W) return;
  const z1 = z * w / W, parts = s.split(/\s+/);
  if (+e.dataset.lines > 1 && parts.length > 1 && z1 < z * .9) {
    let best = [1e9]; for (let i = 1; i < parts.length; i++) { const a = parts.slice(0, i).join(' '), b = parts.slice(i).join(' '), m = Math.max(set(a, z), set(b, z)); if (m < best[0]) best = [m, a, b] }
    const z2 = Math.min(z * .84, z * w / best[0]);
    if (z2 > z1) { const x = e.getAttribute('x'); e.setAttribute('font-size', z2); e.setAttribute('y', y - z2 * .56 - (z - z2) * .35); e.innerHTML = `<tspan x="${x}">${esc(best[1])}</tspan><tspan x="${x}" dy="${z2 * 1.06}">${esc(best[2])}</tspan>`; e._w = best[0] * z2 / z; return }
  }
  set(s, z1); e._w = w; e.setAttribute('y', y - (z - z1) * .3) }

function mount(el, spec) {
  const make = G[spec.graphic]; if (!make) throw new Error('no motion graphic ' + spec.graphic);
  const g = make(spec); el.innerHTML = `<svg class="rkm" viewBox="0 0 1080 1920"><style>${CSS}${X.join('\n')}</style><g class="all">${g.html}</g><g opacity="0"><text class="fd pr" font-size="60">Hamburgefonstiv 0123</text><text class="fb pr" font-size="60">Hamburgefonstiv 0123</text></g></svg>`;
  const svg = el.firstChild, all = svg.querySelector('.all'), q = {}, $ = s => q[s] || (q[s] = [...all.querySelectorAll(s)]);
  const A = ['p', 'u', 'l', 'o', 'd'].map(k => [k, [...all.querySelectorAll('[data-' + k + ']')].map(e => [e, e.dataset[k].split(',').map(Number)])]);
  // fonts can finish loading after the first layout: when the probe text changes width, measure everything again
  let last = 0, seen = ''; const probe = [...svg.querySelectorAll('.pr')], width = () => probe.map(e => e.getComputedTextLength().toFixed(1)).join();
  // not on screen yet: nothing to measure. The first seek after it shows measures it
  // measure at full size: Chrome rounds text widths inside a group scaled near 0. Every seek sets the transforms again
  const fit = () => { seen = width(); if (!parseFloat(seen)) return; onAccent(svg); all.querySelectorAll('[style*=transform]').forEach(e => e.style.transform = 'none'); all.querySelectorAll('text[data-s]').forEach(fitText);
    all.querySelectorAll('.pill').forEach(b => { const [r, t] = b.children, d = b.dataset, w = Math.max(+d.min, t._w + 2 * d.pad); r.setAttribute('width', w); r.setAttribute('x', d.a === 'start' ? d.cx : d.cx - w / 2) }); g.fit && g.fit($, svg) };
  const seek = t => { last = t; if (width() !== seen) fit(); for (const [k, L] of A) for (const [e, v] of L) { const a = v[0];
      if (k === 'p') { e.style.transform = `scale(${Math.max(.001, .55 + .45 * at(t, a, a + .38, bk))})`; e.style.opacity = at(t, a, a + .12) }
      else if (k === 'u' || k === 'l') { const x = at(t, a, a + .45); e.style.transform = k === 'u' ? `translateY(${70 * (1 - x)}px)` : `translateX(${-110 * (1 - x)}px)`; e.style.opacity = x }
      else if (k === 'o') e.style.opacity = at(t, a, a + .3);
      else { const l = e._l || (e._l = e.getTotalLength()), x = at(t, a, v[1], eio); e.style.strokeDasharray = `${l * x} ${l + 99}`; e.style.opacity = x > 0 ? 1 : 0 } }
    g.seek && g.seek(t, $); const out = at(t, spec.dur - .3, spec.dur - .02, g.exit ? lin : eio), o = g.exit ? 0 : out; if (g.exit) g.exit(out, $); all.style.opacity = t < 0 ? 0 : 1 - o; all.style.transformOrigin = '540px 805px'; all.style.transform = `scale(${1 - .06 * o})` };
  fit(); seek(0);
  if (document.fonts) document.fonts.ready.then(() => { fit(); seek(last) });
  return { seek, fit: () => { fit(); seek(last) }, svg } }

// the build: a linear tween whose target is the graphic's clock, so any seek of the timeline draws the exact frame
function bind(tl, sel, stage, spec, s, e) { const g = mount(document.querySelector(stage), spec), clock = { _t: 0, get t() { return this._t }, set t(v) { this._t = v; g.seek(v) } };
  tl.set(sel, { opacity: 1 }, s); tl.fromTo(clock, { t: 0 }, { t: e - s, duration: e - s, ease: 'none', immediateRender: false }, s); tl.set(sel, { opacity: 0 }, e) }

// HTML inside a graphic (device frames, app screens): wrap it once. #root of the page is untouched
const dom = html => `<foreignObject x="0" y="0" width="1080" height="1920" style="overflow:visible"><div class="dom">${html}</div></foreignObject>`;
const uid = () => 'rk' + (++nid);      // an id for a gradient, mask or clip-path, never the same twice on a page

root.RKMotion = { mount, bind, get names() { return Object.keys(G) }, has: id => id in G,
  add: (id, make) => { G[id] = make }, css: s => { if (!X.includes(s)) X.push(s) },
  h: { c1, lin, eo, eio, bk, at, lerp, TAU, esc, dec, num, tx, pan, head, headW, pill, tick, line, hotIndex, maxIndex, along, partial, pop, tones, dom, uid } };
})(typeof window === 'undefined' ? globalThis : window);
