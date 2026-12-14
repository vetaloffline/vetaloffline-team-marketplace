// mark.js — the click marker drawn on a screenshot: a red frame around the element the next step
// acts on, plus a round badge with the step number. Used by shot.sh (walk screenshots) and by
// replay-screencast.sh (the same marker flashes in the video before each action).
//
// It is ONE JavaScript function expression; the callers wrap it:
//   draw:  (MARK)({ rect: {x, y, width, height}, label: "3" })
//   clear: (MARK)({ clear: true })
// Coordinates are viewport (CSS) pixels — what getBoundingClientRect() and Playwright's
// boundingBox() return. On a desktop capture (1280px, published at 780px = 0.61×) the frame is 4px
// and the badge 30px, so they stay visible after the scale-down; on a phone (narrower than 600px,
// published as captured) 3px and 24px, so the badge does not cover the controls next to it.
// Every node it adds carries data-docgen-mark, so clear removes exactly what draw added and a
// screenshot never keeps a marker from an earlier step.
(args) => {
  const ATTR = 'data-docgen-mark';
  document.querySelectorAll('[' + ATTR + ']').forEach((n) => n.remove());
  if (!args || args.clear) return 'cleared';
  const r = args.rect;
  if (!r || !(r.width > 0) || !(r.height > 0)) return 'no-rect';
  const vw = window.innerWidth, vh = window.innerHeight;
  const phone = vw < 600;
  const pad = phone ? 4 : 6, badge = phone ? 24 : 30, line = phone ? 3 : 4, red = '#e5262b';
  const top = Math.max(2, r.y - pad), left = Math.max(2, r.x - pad);
  const width = Math.min(vw - left - 2, r.width + 2 * pad);
  const height = Math.min(vh - top - 2, r.height + 2 * pad);
  const frame = document.createElement('div');
  frame.setAttribute(ATTR, '');
  Object.assign(frame.style, {
    position: 'fixed', left: left + 'px', top: top + 'px', width: width + 'px', height: height + 'px',
    border: line + 'px solid ' + red, borderRadius: '10px', boxSizing: 'border-box',
    boxShadow: '0 0 0 3px rgba(255,255,255,.85)', zIndex: '2147483647', pointerEvents: 'none',
  });
  document.documentElement.appendChild(frame);
  if (args.label !== undefined && args.label !== null && String(args.label) !== '') {
    // Badge at the frame's top-right corner, pulled inside the viewport when the element sits at an edge.
    const bl = Math.min(vw - badge - 2, Math.max(2, left + width - badge / 2));
    const bt = Math.min(vh - badge - 2, Math.max(2, top - badge / 2));
    const b = document.createElement('div');
    b.setAttribute(ATTR, '');
    b.textContent = String(args.label);
    Object.assign(b.style, {
      position: 'fixed', left: bl + 'px', top: bt + 'px', width: badge + 'px', height: badge + 'px',
      borderRadius: '50%', background: red, color: '#fff', textAlign: 'center',
      font: 'bold ' + (phone ? 14 : 17) + 'px/' + badge + 'px -apple-system, "Segoe UI", Roboto, sans-serif',
      boxShadow: '0 0 0 3px rgba(255,255,255,.85)', zIndex: '2147483647', pointerEvents: 'none',
    });
    document.documentElement.appendChild(b);
  }
  return 'marked';
}
