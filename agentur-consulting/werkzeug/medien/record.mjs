// Deterministic "screen recording" of a real web page.
// Real page, real Chrome rendering, captured frame by frame at 2x pixel density under virtual time,
// with a human-like cursor (min-jerk paths) and inertial scrolling. Output: JPEG sequence + meta.json.
//
// usage: node record.mjs <script.json> <outDir>
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';

const SHELL = 'C:/Users/<nutzer>/.cache/puppeteer/chrome-headless-shell/win64-155.0.8059.39/chrome-headless-shell-win64/chrome-headless-shell.exe';
const [, , scriptPath, outDir] = process.argv;
const cfg = JSON.parse(fs.readFileSync(scriptPath, 'utf8'));
const FPS = cfg.fps ?? 50, W = cfg.width ?? 1440, H = cfg.height ?? 900, DPR = cfg.dpr ?? 2;
fs.mkdirSync(outDir, { recursive: true });

// ---------- easing ----------
const minJerk = (t) => t * t * t * (10 - 15 * t + 6 * t * t);
function bezier(x1, y1, x2, y2) {            // css cubic-bezier solver
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
  const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const fx = (t) => ((ax * t + bx) * t + cx) * t, fy = (t) => ((ay * t + by) * t + cy) * t;
  return (x) => { let t = x; for (let i = 0; i < 8; i++) { const d = (3 * ax * t + 2 * bx) * t + cx; if (Math.abs(d) < 1e-6) break; t -= (fx(t) - x) / d; } return fy(Math.min(1, Math.max(0, t))); };
}
const EASE = {
  scroll: bezier(0.22, 0.61, 0.36, 1),      // quick start, long glide (trackpad flick)
  inout: bezier(0.45, 0, 0.25, 1),
  linear: (t) => t,
};

// ---------- cursor (macOS-style arrow / pointing hand, drawn as SVG so it stays crisp) ----------
const CURSOR_JS = `(() => {
  if (document.getElementById('__cur')) return;
  const c = document.createElement('div'); c.id = '__cur';
  c.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;will-change:transform;transform-origin:0 0;filter:drop-shadow(0 1.5px 2.5px rgba(0,0,0,.38))';
  c.innerHTML = \`
   <svg id="__arrow" width="24" height="34" viewBox="0 0 24 34" style="position:absolute;left:0;top:0;overflow:visible">
     <path d="M2 1.6 L2 26.2 L7.9 20.6 L12.2 30.6 L16.2 28.9 L11.9 19.1 L20.2 19.1 Z" fill="#111" stroke="#fff" stroke-width="1.7" stroke-linejoin="round"/>
   </svg>
   <svg id="__hand" width="30" height="34" viewBox="0 0 30 34" style="position:absolute;left:-9px;top:-2px;overflow:visible;display:none">
     <path d="M11 2.2c1.5 0 2.6 1.2 2.6 2.7v8.3c.4-.9 1.3-1.5 2.4-1.5 1.2 0 2.2.8 2.5 1.9.5-.6 1.2-1 2.1-1 1.2 0 2.2.8 2.5 2 .4-.4 1-.6 1.7-.6 1.5 0 2.7 1.2 2.7 2.7v6.2c0 5-3.6 8.9-8.6 8.9h-2.6c-3 0-5.300-1.300-7.100-3.900l-5.600-8.100c-.8-1.200-.5-2.800.6-3.700 1.100-.8 2.600-.7 3.600.3l2.100 2.200V4.900c0-1.500 1.200-2.700 2.700-2.700z" fill="#111" stroke="#fff" stroke-width="1.7" stroke-linejoin="round"/>
   </svg>\`;
  document.documentElement.appendChild(c);
  window.__setCur = (x, y, s, hand) => {
    c.style.transform = 'translate(' + x + 'px,' + y + 'px) scale(' + s + ')';
    c.querySelector('#__arrow').style.display = hand ? 'none' : 'block';
    c.querySelector('#__hand').style.display = hand ? 'block' : 'none';
  };
})()`;

const browser = await puppeteer.launch({
  executablePath: SHELL, headless: 'shell',
  args: [`--window-size=${W},${H}`, `--force-device-scale-factor=${DPR}`, '--hide-scrollbars', '--force-color-profile=srgb', '--disable-smooth-scrolling'].concat(cfg.extraArgs ?? []),
  defaultViewport: null,
});
const page = await browser.newPage();
await page.setUserAgent('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36');
const cdp = await page.createCDPSession();
await page.goto(cfg.url, { waitUntil: 'networkidle2', timeout: 90000 });

// consent banner: always the privacy-preserving choice
// (the banner can show up late, so this is tried for a while now and again after the preroll and the settle time)
async function dismiss(waitMs) {
  for (const label of cfg.dismiss ?? ['Ablehnen']) {
    const t0 = Date.now();
    for (;;) {
      const clicked = await page.evaluate((label) => {
        const b = [...document.querySelectorAll('button, a')].find((e) => (e.innerText || '').trim() === label && e.offsetParent !== null);
        if (b) { b.click(); return true; } return false;
      }, label);
      if (clicked) { await new Promise((r) => setTimeout(r, 700)); break; }
      if (Date.now() - t0 > waitMs) break;
      await new Promise((r) => setTimeout(r, 250));
    }
  }
}
await dismiss(4000);
if (cfg.preroll !== false) {
  const total = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < total; y += 600) { await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), y); await new Promise((r) => setTimeout(r, 250)); }
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
  try { await page.waitForNetworkIdle({ idleTime: 800, timeout: 20000 }); } catch {}
}
if (cfg.prepare) await page.evaluate(cfg.prepare);
if (!cfg.noCursor) await page.evaluate(CURSOR_JS); else await page.evaluate(() => { window.__setCur = () => {}; });
await dismiss(1500);
await new Promise((r) => setTimeout(r, cfg.settleMs ?? 1500));
await dismiss(0);

const guard = (p, name, ms = 15000) => Promise.race([p, new Promise((_, rej) => setTimeout(() => rej(new Error('STALL at ' + name + ' frame ' + frame)), ms))]);
// ---------- state ----------
let cur = { x: cfg.cursor?.[0] ?? W * 0.62, y: cfg.cursor?.[1] ?? H * 0.58, s: cfg.cursorScale ?? 1.5, hand: false };
let scrollY = await page.evaluate(() => window.scrollY);
let frame = 0; const meta = { fps: FPS, width: W * DPR, height: H * DPR, dpr: DPR, frames: [], events: [] };
const vt = cfg.virtualTime !== false;
if (vt) await cdp.send('Emulation.setVirtualTimePolicy', { policy: 'pause' });

let vtLive = false;
async function tick() {
  if (vt && !vtLive) {
    const done = new Promise((res) => cdp.once('Emulation.virtualTimeBudgetExpired', res));
    await cdp.send('Emulation.setVirtualTimePolicy', { policy: 'advance', budget: 1000 / FPS });
    await done;
  } else {
    await new Promise((r) => setTimeout(r, 1000 / FPS));
  }
}
async function shoot() {
  await guard(page.evaluate((c) => window.__setCur(c.x, c.y, c.s * (c.press ? 0.86 : 1), c.hand), cur), 'setCur');
  const shotP = cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95 });
  let res = await Promise.race([shotP, new Promise((r) => setTimeout(() => r(null), vtLive ? 30000 : 4000))]);
  if (!res && vt && !vtLive) {
    vtLive = true; meta.events.push({ label: 'vt_fallback', f: frame, t: frame / FPS });
    await cdp.send('Emulation.setVirtualTimePolicy', { policy: 'continue' });
    await new Promise((r) => setTimeout(r, 400));
    res = await guard(cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95 }), 'screenshot-after-fallback', 30000);
  }
  if (!res) throw new Error('STALL at screenshot frame ' + frame);
  const { data } = res;
  fs.writeFileSync(path.join(outDir, `f_${String(frame).padStart(5, '0')}.jpg`), Buffer.from(data, 'base64'));
  meta.frames.push({ f: frame, x: +cur.x.toFixed(1), y: +cur.y.toFixed(1), scrollY: Math.round(scrollY), press: !!cur.press, hand: cur.hand });
  frame++;
}
async function hoverState() {
  if (cfg.noHover) return;
  cur.hand = await guard(page.evaluate(([x, y]) => {
    const e = document.elementFromPoint(x, y); if (!e) return false;
    let n = e; for (let i = 0; i < 6 && n; i++, n = n.parentElement) { if (getComputedStyle(n).cursor === 'pointer') return true; }
    return false;
  }, [cur.x, cur.y]), 'hoverState');
}
async function resolveTarget(to) {
  if (Array.isArray(to)) return { x: to[0], y: to[1] };
  const r = await page.evaluate((spec) => {
    let el = null;
    if (spec.text) el = [...document.querySelectorAll(spec.sel || 'a, button, h1, h2, h3, p, span, div')].filter((e) => (e.innerText || '').trim().startsWith(spec.text)).sort((a, b) => a.innerText.length - b.innerText.length)[spec.nth || 0];
    else el = document.querySelectorAll(spec.sel)[spec.nth || 0];
    if (!el) return null; const b = el.getBoundingClientRect();
    return { x: b.left + b.width * (spec.fx ?? 0.5), y: b.top + b.height * (spec.fy ?? 0.5), top: b.top + scrollY, h: b.height };
  }, to);
  if (!r) throw new Error('target not found: ' + JSON.stringify(to));
  return r;
}

const saveMeta = () => fs.writeFileSync(path.join(outDir, 'meta.json'), JSON.stringify(meta));
process.on('uncaughtException', (e) => { meta.error = String(e && e.message); saveMeta(); console.error(e); process.exit(1); });
process.on('unhandledRejection', (e) => { meta.error = String(e && e.message); saveMeta(); console.error(e); process.exit(1); });
for (const a of cfg.actions) {
  const n = Math.max(1, Math.round((a.d ?? 0.02) * FPS));
  if (a.label) meta.events.push({ label: a.label, f: frame, t: frame / FPS });
  if (a.type === 'wait') {
    for (let i = 0; i < n; i++) { await tick(); await shoot(); }
  } else if (a.type === 'move') {
    const tgt = await resolveTarget(a.to); const x0 = cur.x, y0 = cur.y, dx = tgt.x - x0, dy = tgt.y - y0, dist = Math.hypot(dx, dy) || 1;
    const bow = (a.bow ?? 0.07) * dist * (a.side ?? 1); const nx = -dy / dist, ny = dx / dist;
    // a hand, not a robot: fast start and long approach, a small overshoot that is corrected at the end, a trace of tremor
    const human = cfg.human !== false && a.human !== false;
    const over = human && dist > 160 ? Math.min(9, dist * (a.over ?? 0.018)) : 0;
    const split = over ? 0.8 : 1;
    for (let i = 1; i <= n; i++) {
      const t = i / n; let px, py;
      if (t <= split) {
        const u = minJerk(Math.pow(t / split, human ? 0.82 : 1)), arc = Math.sin(Math.PI * u) * bow, k = u * (dist + over) / dist;
        px = x0 + dx * k + nx * arc; py = y0 + dy * k + ny * arc;
      } else {
        const u = minJerk((t - split) / (1 - split)), k = (dist + over * (1 - u)) / dist;
        px = x0 + dx * k; py = y0 + dy * k;
      }
      if (human) { const w = Math.sin(Math.PI * t) * 0.7; px += w * Math.sin(frame * 0.9 + 1.3); py += w * Math.sin(frame * 1.31 + 0.4); }
      cur.x = px; cur.y = py;
      await page.mouse.move(cur.x, cur.y); await hoverState(); await tick(); await shoot();
    }
  } else if (a.type === 'click') {
    meta.events.push({ label: 'click', f: frame, t: frame / FPS, x: cur.x, y: cur.y });
    cur.press = true; await page.mouse.down(); for (let i = 0; i < Math.max(2, Math.round(0.09 * FPS)); i++) { await tick(); await shoot(); }
    cur.press = false; await page.mouse.up(); await hoverState();
    for (let i = 0; i < n; i++) { await tick(); await hoverState(); await shoot(); }
  } else if (a.type === 'live') {             // leave virtual time (needed where paused time cannot draw, e.g. the quiz section)
    if (vt && !vtLive) { vtLive = true; await cdp.send('Emulation.setVirtualTimePolicy', { policy: 'continue' }); await new Promise((r) => setTimeout(r, 300)); }
  } else if (a.type === 'press') {            // visual click only (no real click is sent to the page)
    meta.events.push({ label: 'click', f: frame, t: frame / FPS, x: cur.x, y: cur.y });
    cur.press = true; for (let i = 0; i < Math.max(2, Math.round(0.09 * FPS)); i++) { await tick(); await shoot(); }
    cur.press = false; for (let i = 0; i < n; i++) { await tick(); await shoot(); }
  } else if (a.type === 'scroll') {
    let by = a.by; if (a.toTarget) { const tgt = await resolveTarget(a.toTarget); by = tgt.top - scrollY - (a.offset ?? 120); }
    const y0 = scrollY, ease = EASE[a.ease ?? 'scroll'];
    for (let i = 1; i <= n; i++) {
      scrollY = y0 + by * ease(i / n);
      await guard(page.evaluate((y) => { window.scrollTo({ top: y, behavior: 'instant' }); }, scrollY), 'scrollTo');
      if (!cfg.noMouseInScroll) await guard(page.mouse.move(cur.x, cur.y), 'mouseMoveInScroll'); await hoverState(); await guard(tick(), 'tick'); await shoot();
    }
  } else if (a.type === 'eval') {
    await page.evaluate(a.js); for (let i = 0; i < n; i++) { await tick(); await shoot(); }
  }
  process.stdout.write(`\r${a.type.padEnd(7)} frame ${frame}   `);
}
fs.writeFileSync(path.join(outDir, 'meta.json'), JSON.stringify(meta));
console.log(`\ndone: ${frame} frames (${(frame / FPS).toFixed(2)} s) -> ${outDir}`);
await browser.close();
