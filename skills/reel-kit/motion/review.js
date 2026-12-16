// The motion graphics review page (library.py page). Set before this runs: SPECS {graphic: spec}, TOP (px cut off the top of
// the frame on each tile), LOOK ({fonts, palette, background}: [{name, note, vars}]) on the look page, else null.
const $1 = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const still = matchMedia('(prefers-reduced-motion: reduce)').matches, TILES = [], out = $1('#out');
const hold = s => Math.min(s.dur - .31, Math.max(s.land, ...(s.items || []).map(x => x.at)) + .75);      // everything has landed
const eye = new IntersectionObserver(L => L.forEach(x => { x.target._on = x.isIntersecting }), { rootMargin: '80px' });

// at: null plays in a loop, a number shows that second, -1 the settled frame
function tile(frame, at) {
  const st = frame.querySelector('.stage'), T = { frame, at, vid: frame.parentElement.querySelector('video'), set(spec) {
    T.spec = spec; T.g = RKMotion.mount(st, spec); T.t0 = null; if (at != null || still) T.g.seek(at == null || at < 0 ? hold(spec) : at) } };
  const size = () => { const k = frame.clientWidth / 1080; st.style.transform = `translateY(${-TOP * k}px) scale(${k})` };
  size(); new ResizeObserver(size).observe(frame); if (at == null) eye.observe(frame); TILES.push(T); return T }

function step(now) {
  for (const T of TILES) { if (T.at != null) continue;
    if (!T.frame._on) { T.t0 = null; if (T.vid) T.vid.pause(); continue }
    if (T.t0 == null || now - T.t0 > (T.spec.dur + .7) * 1000) { T.t0 = now; if (T.vid) { T.vid.currentTime = 0; T.vid.play().catch(() => {}) } }
    T.g.seek(Math.min(T.spec.dur, (now - T.t0) / 1000)) }
  requestAnimationFrame(step) }

function copy(s) { out.value = s; out.select(); if (navigator.clipboard) navigator.clipboard.writeText(s).catch(() => document.execCommand('copy')); else document.execCommand('copy') }

if (LOOK) {
  const pick = {}, L = []; let G = Object.keys(SPECS)[0];
  const line = () => 'look: ' + Object.entries(pick).map(([k, v]) => k + '=' + v).join(' ');
  const draw = () => {
    for (const { k, o, b, T } of L) { const want = { ...pick, [k]: o.name }, on = pick[k] === o.name, s = { ...SPECS[G] }, key = JSON.stringify([G, want]);
      b.classList.toggle('on', on); b.textContent = on ? 'Picked' : 'Use this'; b.setAttribute('aria-pressed', on);
      if (T.key === key) continue; T.key = key;
      for (const j of ['fonts', 'palette']) { const v = LOOK[j].find(x => x.name === want[j]).vars; for (const n in v) T.frame.style.setProperty(n, v[n]) }
      if (want.background === 'none') delete s.background; else if (want.background) s.background = want.background; T.set(s) }
    $$('#which button').forEach(b => b.classList.toggle('on', b.dataset.k === G)); out.value = line() };
  for (const k in LOOK) { if (LOOK[k].length) pick[k] = LOOK[k][0].name;
    for (const o of LOOK[k]) { const f = document.createElement('figure'); f.className = 't'; f.innerHTML = '<div class=f><div class=stage></div></div><div class=n></div><div class=d></div><button class=pick></button>';
      f.querySelector('.n').textContent = o.name; f.querySelector('.d').textContent = o.note; $1('#' + k).append(f);
      const b = f.querySelector('button'); b.onclick = () => { pick[k] = o.name; draw() }; L.push({ k, o, b, T: tile(f.firstChild, null) }) } }
  $$('#which button').forEach(b => b.onclick = () => { G = b.dataset.k; draw() }); $1('#go').onclick = () => copy(line()); draw();
} else {
  $$('[data-g]').forEach(f => tile(f, f.dataset.at == null ? null : +f.dataset.at).set(SPECS[f.dataset.g]));
  if (out) $1('#go').onclick = () => { const N = $$('.note').map(n => ({ k: n.dataset.k, s: n.value.trim(), on: $1(`.keep input[data-k="${n.dataset.k}"]`).checked }));
    const keep = N.filter(n => n.on && !n.s), drop = N.filter(n => !n.on && !n.s), change = N.filter(n => n.s), ks = A => A.map(n => n.k).join(', ');
    copy('graphics: keep ' + (keep.length === N.length ? 'all' : ks(keep) || 'none') + (drop.length ? '; drop ' + ks(drop) : '') + change.map(n => `; change ${n.k}: ${n.s}`).join('')) };
}
if (!still) requestAnimationFrame(step);
