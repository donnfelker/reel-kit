// `reelkit motion check`: mounts each graphic with its example, seeks it back and forth, and measures its text.
// library.py sets SPECS ([{spec, box}]) and ERR (load errors per graphic), then reads the JSON in #rk-result.
const RES = [], host = document.getElementById('rk-host');
const seen = e => { let o = 1; for (; e && e !== host; e = e.parentElement) { const c = getComputedStyle(e); if (c.display === 'none' || c.visibility === 'hidden') return 0; o *= +c.opacity } return o };
const look = f => f.innerHTML.replace(/rk\d+/g, 'rk');      // the drawn markup, without the per-copy ids from uid()
const stage = () => { const f = document.createElement('div'); f.className = 'stage'; host.append(f); return f };

function measure(a) {
  return [...a.querySelectorAll('.all *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) && !e.closest('style,[data-decor]') && seen(e) > .3).map(e => {
    const R = document.createRange(); R.selectNodeContents(e); const q = R.getBoundingClientRect(), m = e.getScreenCTM && e.getScreenCTM();
    return { e, s: e.textContent.trim().slice(0, 30), x: q.left, y: q.top, r: q.right, b: q.bottom, z: parseFloat(getComputedStyle(e).fontSize) * (m ? Math.hypot(m.a, m.b) : 1) } }).filter(q => q.r > q.x) }

function checkOne(spec, box, r) {
  const a = stage(), g = RKMotion.mount(a, spec), hold = Math.min(spec.dur - .31, Math.max(spec.land, ...(spec.items || []).map(x => x.at)) + .75), seenFrames = new Set();
  for (let k = 0; k <= 12; k++) { g.seek(spec.dur * k / 12); if (k < 10) seenFrames.add(look(a)) }
  if (seenFrames.size < 3) r.warnings.push('almost nothing moves');
  g.seek(hold); const once = look(a); g.seek(.2); g.seek(spec.dur); g.seek(hold);
  if (look(a) !== once) r.errors.push('draws a different frame when it is seeked back; seek(t) has to set everything from t alone');
  const b = stage(); RKMotion.mount(b, spec).seek(hold);
  if (look(b) !== once) r.errors.push('a fresh copy at the same time looks different; something carries over from earlier frames');
  b.remove();
  const T = measure(a), [x, y, w, h] = box, n = Math.round;
  for (const q of T) {
    if (q.x < x - 2 || q.r > x + w + 2 || q.y < y - 12 || q.b > y + h + 12) r.errors.push(`"${q.s}" runs outside the box (it spans x ${n(q.x)} to ${n(q.r)}, y ${n(q.y)} to ${n(q.b)})`);
    if (q.z < 30) r.warnings.push(`"${q.s}" is ${n(q.z)} px; under 30 is hard to read on a phone`) }
  const out = [...a.querySelectorAll('.all rect,.all path,.all circle,.all ellipse,.all line,.all polygon,.all image,.all .dom *')].filter(e => !e.closest('defs,clipPath,mask,[data-decor]') && seen(e) > .3)
    .map(e => ({ e, q: e.getBoundingClientRect() })).filter(({ q }) => q.width > 4 && (q.left < x - 12 || q.right > x + w + 12 || q.top < y - 40 || q.bottom > y + h + 40));
  for (const { e, q } of out.slice(0, 3)) r.warnings.push(`${e.tagName}${e.getAttribute('class') ? '.' + e.getAttribute('class').split(' ')[0] : ''} runs outside the box (it spans x ${n(q.left)} to ${n(q.right)}, y ${n(q.top)} to ${n(q.bottom)}); mark it data-decor if that is meant`);
  for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) { const p = T[i], q = T[j]; if (p.e.contains(q.e) || q.e.contains(p.e)) continue;
    const ox = Math.min(p.r, q.r) - Math.max(p.x, q.x), oy = Math.min(p.b, q.b) - Math.max(p.y, q.y);
    if (ox > 6 && oy > .35 * Math.min(p.b - p.y, q.b - q.y)) r.warnings.push(`"${p.s}" and "${q.s}" overlap`) } }

(async () => {
  await Promise.all(['Display', 'Body', 'Mono'].map(f => document.fonts.load('700 60px ' + f))); await document.fonts.ready;
  for (const { spec, box } of SPECS) {
    const id = spec.graphic, r = { id, errors: [], warnings: [] }; RES.push(r); host.innerHTML = '';
    if (ERR[id]) r.errors.push('does not load: ' + ERR[id]);
    else if (!RKMotion.has(id)) r.errors.push(`does not load: no RKMotion.add('${id}', ...) ran`);
    else try { checkOne(spec, box, r) } catch (e) { r.errors.push('stops with: ' + e.message) } }
  if (ERR['base.js']) RES.push({ id: 'base.js', errors: ['does not load: ' + ERR['base.js']], warnings: [] });
  host.remove(); const o = document.createElement('pre'); o.id = 'rk-result'; o.textContent = JSON.stringify(RES); document.body.append(o) })();
