// overlay.js — what the video shows on top of the app while the replay acts: a caption banner
// (what we are doing, in the guide's language) and a mouse cursor that travels to the element and
// clicks. Used only by replay-screencast.sh; screenshots never carry it (they show the click frame
// of mark.js instead).
//
// ONE JavaScript function expression; the replay calls (OVERLAY)(args) with page.evaluate:
//   { op: 'caption', text: 'Обираємо емодзі для категорії', step: '4' | null, avoid: {x, y, width, height} | null }
//       a bright banner across the top of the app — amber (not red: red reads as an error), the step
//       number in a white badge, large bold text — sliding in when the step changes; moved to the bottom while
//       `avoid` (the element acted on) sits under it; text null/'' removes it
//   { op: 'cursor', x, y, ms }   move the cursor to (x, y) over `ms` milliseconds
//   { op: 'click' }              a short press ring at the cursor
// The cursor's last position is kept in sessionStorage, so after a page load it starts where the
// previous page left it instead of jumping. Nothing here takes pointer events.
(args) => {
  const Z = '2147483646';
  const phone = window.innerWidth < 600;
  const get = (id) => document.getElementById(id);
  if (args.op === 'caption') {
    let el = get('docgen-caption');
    if (!args.text) { if (el) el.remove(); return 'caption-off'; }
    const key = String(args.step ?? '') + '|' + String(args.text);
    const fresh = !el || el.dataset.key !== key;
    if (!el) {
      el = document.createElement('div');
      el.id = 'docgen-caption';
      document.documentElement.appendChild(el);
    }
    el.dataset.key = key;
    el.textContent = '';
    if (args.step !== undefined && args.step !== null && String(args.step) !== '') {
      const n = document.createElement('span');
      n.textContent = String(args.step);
      Object.assign(n.style, {
        display: 'inline-block', minWidth: phone ? '28px' : '34px', height: phone ? '28px' : '34px',
        lineHeight: phone ? '28px' : '34px', borderRadius: '50%', background: '#fff', color: '#1c1c1e', boxShadow: '0 1px 3px rgba(0,0,0,.25)',
        textAlign: 'center', fontWeight: '800', marginRight: phone ? '10px' : '14px', flex: '0 0 auto',
      });
      el.appendChild(n);
    }
    const t = document.createElement('span');
    t.textContent = String(args.text);
    el.appendChild(t);
    Object.assign(el.style, {
      position: 'fixed', left: '0', right: '0', zIndex: Z, pointerEvents: 'none',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      padding: phone ? '16px 14px' : '18px 24px', textAlign: 'left',
      background: '#FFB020', color: '#1c1c1e',
      font: (phone ? '700 19px/1.3' : '700 24px/1.3') + ' -apple-system, "Segoe UI", Roboto, sans-serif',
      boxShadow: '0 4px 14px rgba(0,0,0,.35)', top: '0', bottom: 'auto',
    });
    const r = args.avoid;
    const atBottom = r && r.y < el.offsetHeight + 8;
    if (atBottom) { el.style.top = 'auto'; el.style.bottom = '0'; }
    if (fresh) {  // slide in from the edge it sits on, so a new step is noticed
      el.style.transition = 'none';
      el.style.transform = atBottom ? 'translateY(100%)' : 'translateY(-100%)';
      el.getBoundingClientRect();
      el.style.transition = 'transform 320ms ease-out';
      el.style.transform = 'translateY(0)';
    }
    return 'caption-on';
  }
  let cur = get('docgen-cursor');
  if (!cur) {
    cur = document.createElement('div');
    cur.id = 'docgen-cursor';
    cur.innerHTML =
      '<svg width="26" height="26" viewBox="0 0 24 24" style="display:block;filter:drop-shadow(0 1px 2px rgba(0,0,0,.45))">' +
      '<path d="M3 2 L3 19 L7.5 14.8 L10.6 21.5 L13.6 20.2 L10.6 13.6 L16.8 13.6 Z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    let start = null;
    try { start = JSON.parse(sessionStorage.getItem('docgen-cursor') || 'null'); } catch (e) { start = null; }
    const sx = start ? start.x : window.innerWidth / 2, sy = start ? start.y : window.innerHeight * 0.75;
    Object.assign(cur.style, {
      position: 'fixed', left: '0', top: '0', zIndex: '2147483647', pointerEvents: 'none',
      transform: 'translate(' + sx + 'px,' + sy + 'px)', transition: 'none',
    });
    document.documentElement.appendChild(cur);
    cur.getBoundingClientRect();
  }
  if (args.op === 'cursor') {
    cur.style.transition = 'transform ' + (args.ms || 600) + 'ms ease-in-out';
    cur.style.transform = 'translate(' + args.x + 'px,' + args.y + 'px)';
    try { sessionStorage.setItem('docgen-cursor', JSON.stringify({ x: args.x, y: args.y })); } catch (e) { /* private mode */ }
    return 'moved';
  }
  if (args.op === 'click') {
    const m = /translate\(([-\d.]+)px,\s*([-\d.]+)px\)/.exec(cur.style.transform) || [0, 0, 0];
    const ring = document.createElement('div');
    Object.assign(ring.style, {
      position: 'fixed', left: (+m[1] - 14) + 'px', top: (+m[2] - 14) + 'px', width: '28px', height: '28px',
      borderRadius: '50%', border: '3px solid #e5262b', zIndex: Z, pointerEvents: 'none',
      transition: 'transform 380ms ease-out, opacity 380ms ease-out', opacity: '1', transform: 'scale(0.4)',
    });
    document.documentElement.appendChild(ring);
    ring.getBoundingClientRect();
    ring.style.transform = 'scale(1.5)';
    ring.style.opacity = '0';
    setTimeout(() => ring.remove(), 450);
    return 'clicked';
  }
  return 'unknown-op';
}
