// Shared by every graphic in this library: the style's own panel, entrance and backgrounds, so 50 graphics look like one set.
// Change these to match the approved graphics, then call them from graphics/<id>.js. Helpers: RKMotion.h (motion/motion.js).
// Colors are theme variables only: --paper --ink --accent --line --muted --dark, plus any extra color in the theme (--accent2).
(function () {
const { uid } = RKMotion.h;
const FULL = 'x="-1500" y="-1500" width="4080" height="4920"';      // past the frame's edges at any scale, so no gap shows
const fill = c => `<rect ${FULL} style="fill:var(--${c})"/>`;
const tiled = (size, shape) => { const i = uid(); return `<defs><pattern id="${i}" width="${size}" height="${size}" patternUnits="userSpaceOnUse">${shape}</pattern></defs>${fill('paper')}<rect ${FULL} fill="url(#${i})"/>` };

// Full-frame backgrounds, picked by the plate's "background", else library.json "background". With none, the blurred video shows.
const BG = {
  solid: () => fill('paper'),
  dark: () => fill('dark'),
  dots: () => tiled(54, '<circle cx="27" cy="27" r="4" style="fill:var(--line)"/>'),
  grid: () => tiled(90, '<path d="M90 0H0V90" style="fill:none;stroke:var(--line);stroke-width:3"/>'),
};

// LIB.bg(p) goes first in every graphic's html
window.LIB = { bg: p => BG[p.background] ? `<g class="bg" data-decor>${BG[p.background]()}</g>` : '' };
})();
