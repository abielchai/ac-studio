// Checks the rule "eyes on the upper third, captions never on the face" on the real composition:
// loads index.html in headless Chrome, reads the camera (window.__cam.camAt) and compares, every 0.1 s, the tracked face box
// (raw track, not the smoothed one) on screen with the caption boxes that are visible at that moment.
// usage: node capcheck.mjs <project dir>      (run from the screenrec folder, where puppeteer-core is installed)
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const SHELL = 'C:/Users/<nutzer>/.cache/puppeteer/chrome-headless-shell/win64-155.0.8059.39/chrome-headless-shell-win64/chrome-headless-shell.exe';
const proj = process.argv[2];
const A5 = 'G:/Agentur Consulting/02. Ads/Ad01 - Terminkalender/Arbeitsdateien/A5';
const track = JSON.parse(fs.readFileSync(path.join(A5, 'face_track.json'), 'utf8'));
const browser = await puppeteer.launch({ executablePath: SHELL, headless: 'shell', args: ['--window-size=1080,1920', '--allow-file-access-from-files'] });
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)));
await page.goto(pathToFileURL(path.join(proj, 'index.html')).href, { waitUntil: 'load', timeout: 60000 });
await new Promise((r) => setTimeout(r, 1500));
const res = await page.evaluate((track) => {
  const { camAt, CAM } = window.__cam;
  const caps = Array.from(document.querySelectorAll('.cl')).map((c) => {
    const xs = JSON.parse(c.dataset.x), fs = parseFloat(c.style.fontSize), top = parseFloat(c.style.top);
    return { id: c.id, a: +c.dataset.start, b: +c.dataset.start + +c.dataset.duration, t0: xs[0][0], half: -xs[xs.length - 1][1], top, bottom: top + 1.2 * fs };
  });
  const rowAt = (t) => { let i = CAM.length - 1; while (i > 0 && t < CAM[i][0]) i--; return i; };
  const rows = CAM.map((r) => ({ start: r[0], shot: r[1], eye: [], gap: 1e9, hits: [] }));
  track.t.forEach((t, k) => {
    const c = camAt(t), [ex, ey, bw, bt, bb] = track.raw[k], row = rows[rowAt(t)];
    const X = (x) => 540 + (x - 540) * c.scale + c.x, Y = (y) => 600 + (y - 600) * c.scale + c.y;
    const face = { l: X(ex - bw * 0.42), r: X(ex + bw * 0.42), t: Y(bt - 0.05 * (bb - bt)), b: Y(bb + 0.04 * (bb - bt)) };   // forehead to chin
    row.eye.push(Y(ey));
    if (row.shot.startsWith('lap')) return;
    caps.filter((q) => t >= q.t0 && t < q.b).forEach((q) => {
      const ox = Math.min(face.r, 540 + q.half) - Math.max(face.l, 540 - q.half);
      if (ox <= 0) return;
      const gap = q.top >= face.b ? q.top - face.b : (q.bottom <= face.t ? face.t - q.bottom : -Math.min(face.b - q.top, q.bottom - face.t));
      if (gap < row.gap) row.gap = gap;
      if (gap < 0) row.hits.push(`${q.id}@${t.toFixed(1)}s (${Math.round(gap)} px)`);
    });
  });
  return rows.map((r) => ({ start: r.start, shot: r.shot, eyeMin: Math.round(Math.min(...r.eye)), eyeMax: Math.round(Math.max(...r.eye)),
    eyeMed: Math.round(r.eye.slice().sort((a, b) => a - b)[r.eye.length >> 1]), gap: r.gap > 1e8 ? null : Math.round(r.gap), hits: r.hits.slice(0, 6), nHits: r.hits.length }));
}, track);
console.log('page errors:', errors.length ? errors : 'none');
console.log('start   shot    eye line on screen (min / median / max)   smallest distance caption <-> face   overlaps');
for (const r of res) console.log(`${String(r.start).padEnd(8)}${r.shot.padEnd(8)}${String(r.eyeMin).padStart(6)} /${String(r.eyeMed).padStart(5)} /${String(r.eyeMax).padStart(5)}${String(r.gap ?? '-').padStart(28)} px      ${r.nHits ? r.nHits + ': ' + r.hits.join(', ') : 'none'}`);
await browser.close();
