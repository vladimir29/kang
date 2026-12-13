"""Paginile hărții orașului.

- /city/map      harta, de pus în aplicație (într-un WebView) sau deschisă în browser;
- /city          aceeași hartă, cu scris mare, pentru ecranul din sală;
                 `/city#CHEIA` (cheia echipei, după #) o arată cu toate punctele; fără cheie, doar cu numărătoarea;
- /city/control  pagina echipei: pornește simularea, o oprește, stinge harta. Cere cheia echipei.

Punctele vin de la /api/city: fanul își vede doar punctul lui (cu `user_id`), partenerul care deține misiunea le
vede pe toate (tot cu `user_id`), echipa pe toate (cheia din #, trimisă în antetul X-Admin-Key).

Harta e desenată cu MapLibre peste OpenFreeMap (fără chei). Dacă nu e internet, punctele se văd oricum,
pe fond simplu.
"""

import json
import re

MAPLIBRE = "/static/vendor/maplibre-gl-5.24.1"  # servit de noi, ca harta să nu depindă de un CDN în sală
MAP_STYLE = "https://tiles.openfreemap.org/styles/dark"

_MAP_PAGE = r"""<!doctype html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>Aprinde orașul</title>
<link rel="stylesheet" href="__MAPLIBRE__.css">
<style>
  html, body { margin: 0; height: 100%; background: #0C0A1F; color: #F4F2FF; overflow: hidden;
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
  #map, #plain { position: absolute; inset: 0; }
  #plain { display: none; }
  #plain i { position: absolute; width: 10px; height: 10px; margin: -5px; border-radius: 50%;
    background: #5B5880; opacity: .7; }
  #plain i.lit { background: #C6FF3D; opacity: 1; box-shadow: 0 0 12px 4px rgba(198, 255, 61, .55); }
  #plain i.mine { background: #FF4FD8; opacity: 1; outline: 2px solid #fff;
    box-shadow: 0 0 12px 4px rgba(255, 79, 216, .6); }
  #hud { position: absolute; left: 10px; right: 10px; top: 10px; padding: 10px 12px; border-radius: 14px;
    background: rgba(12, 10, 31, .84); border: 1px solid #2E2A55; }
  #hud h1 { display: none; margin: 0 0 6px; font-weight: 900; color: #C6FF3D; }
  #count { font-size: 14px; font-weight: 700; }
  #bar { height: 6px; margin-top: 7px; border-radius: 3px; background: #2E2A55; overflow: hidden; }
  #bar i { display: block; height: 100%; width: 0; border-radius: 3px; background: #C6FF3D; transition: width .5s; }
  #ticker { position: absolute; left: 10px; bottom: 30px; max-width: 80%; display: flex; flex-direction: column;
    gap: 4px; pointer-events: none; }
  #ticker div { align-self: flex-start; padding: 5px 10px; border-radius: 999px; font-size: 13px;
    background: rgba(12, 10, 31, .84); border: 1px solid #2E2A55; animation: fade 4s forwards; }
  @keyframes fade { 0% { opacity: 0; transform: translateY(6px); } 10% { opacity: 1; transform: none; }
    80% { opacity: 1; } 100% { opacity: 0; } }
  #done { display: none; position: absolute; left: 0; right: 0; bottom: 34px; text-align: center;
    font-size: 24px; font-weight: 900; color: #C6FF3D; text-shadow: 0 0 18px rgba(198, 255, 61, .8);
    pointer-events: none; }
  #warn { display: none; position: absolute; left: 10px; right: 10px; bottom: 6px; text-align: center;
    font-size: 12px; color: #FFB4B4; pointer-events: none; }
  #plain svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  #plain img.art { position: absolute; max-width: none; pointer-events: none; opacity: 0; }
  #plain i.decoy { opacity: .12; }
  #plain i.eye { width: 22px; height: 22px; margin: -11px; background: #FFF6D6; opacity: 1;
    box-shadow: 0 0 30px 14px rgba(255, 226, 138, .8); }
  #fx { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
  #snd { display: none; position: absolute; left: 16px; bottom: 16px; z-index: 6; padding: 10px 16px; border-radius: 999px;
         border: 1px solid rgba(255, 255, 255, .35); background: rgba(10, 8, 30, .8); color: #fff; font: 600 15px system-ui;
         cursor: pointer; }
  body.big #snd { display: block; }
  #snd.on { opacity: .35; padding: 6px 10px; }
  #cd { display: none; position: absolute; inset: 0; align-items: center; justify-content: center;
    font-size: 44vmin; font-weight: 900; color: #fff; text-shadow: 0 0 40px rgba(198, 255, 61, .9);
    background: rgba(12, 10, 31, .35); pointer-events: none; }
  #cd.on { display: flex; }
  #cd span { animation: beat 1s ease-out both; }
  @keyframes beat { from { transform: scale(1.5); opacity: .2; } 25% { opacity: 1; } to { transform: scale(.9); opacity: .8; } }
  .pulse { width: 14px; height: 14px; border-radius: 50%; border: 2px solid #C6FF3D;
    animation: pulse 1.6s ease-out forwards; pointer-events: none; }
  @keyframes pulse { from { transform: scale(.6); opacity: 1; } to { transform: scale(6); opacity: 0; } }
  body.big #hud { left: 24px; right: auto; top: 24px; min-width: 360px; padding: 18px 22px; }
  body.big #hud h1 { display: block; font-size: 32px; }
  body.big #count { font-size: 22px; }
  body.big #bar { height: 10px; }
  body.big #ticker { left: 24px; bottom: 40px; }
  body.big #ticker div { font-size: 18px; padding: 8px 16px; }
  body.big #done { font-size: 56px; bottom: 44px; }
</style>
</head>
<body class="__MODE__">
<div id="map"></div>
<div id="plain"></div>
<canvas id="fx"></canvas>
<div id="hud"><h1 id="title"></h1><div id="count">…</div><div id="bar"><i></i></div></div>
<div id="ticker"></div>
<div id="done"></div>
<div id="cd"></div>
<button id="snd" type="button"></button>
<div id="warn"></div>
<script src="__MAPLIBRE__.js"></script>
<script>
const CFG = __CFG__;
const T = {
  ro: { title: 'Aprinde orașul', of: 'din', pts: 'puncte aprinse', goal: 'pragul', lit: 'a aprins un punct', someone: 'Cineva',
        done: 'Orașul e aprins!', offline: 'Fără legătură la server. Reîncerc…',
        nomap: 'Harta nu s-a încărcat (fără internet?). Punctele se văd oricum.' },
  en: { title: 'Light up the city', of: 'of', pts: 'points lit', goal: 'goal', lit: 'lit a point', someone: 'Someone',
        done: 'The city is lit!', offline: 'No connection to the server. Retrying…',
        nomap: 'The map did not load (no internet?). The points still show.' },
}[CFG.lang];
const $ = (id) => document.getElementById(id);
const BLANK = { version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#0C0A1F' } }] };
const big = document.body.classList.contains('big');
const KEY = decodeURIComponent(location.hash.slice(1));  // cheia echipei, dacă linkul o are (nu pleacă spre server în adresă)
let state = null, map = null, mapReady = false, usePlain = false, started = false, mapWarn = '';
// Unirea punctelor: `reveal` vine de la server când pornește numărătoarea. `stage`: 1 = cangurul, 2 = bufnița.
let reveal = null, stage = 0, timer = 0, fitted = false, lastKey = '', eyesShown = false, decoys = new Set(), late = new Set(), lastLines = null;
// Desenele ca imagini (forme cu `images`): opacitatea curentă a cangurului și a bufniței, imaginile din fondul simplu.
// `middle` e vederea intermediară (liniile comune celor două desene), dacă forma o are.
let artOp = { middle: 0, kangaroo: 0, owl: 0 }, artReady = false, plainArt = null, artKeys = [];
const artList = () => ['middle', 'kangaroo', 'owl'].filter((k) => reveal && reveal.images && reveal.images[k]);
// Stinse în timpul unirii: umplutura (mereu) și, cât se vede cangurul, punctele pe care le atinge doar bufnița.
const dimmed = (i) => stage > 0 && (decoys.has(i) || (stage === 1 && late.has(i)));
const PAD = big ? { top: 150, bottom: 150, left: 80, right: 80 } : { top: 84, bottom: 84, left: 28, right: 28 };
const GREEN = [198, 255, 61], GOLD = [255, 226, 138];
const EMPTY = { type: 'FeatureCollection', features: [] };

$('title').textContent = T.title;
$('done').textContent = T.done;

function warn(text) { $('warn').textContent = text; $('warn').style.display = text ? 'block' : 'none'; }

function bounds() {
  let w = 180, s = 90, e = -180, n = -90;
  for (const p of state.points) { w = Math.min(w, p.lng); e = Math.max(e, p.lng); s = Math.min(s, p.lat); n = Math.max(n, p.lat); }
  if (!state.points.length) {  // fără puncte (ecranul mare fără cheie): tot orașul în jurul centrului
    const [lat, lng] = state.center;
    return [[lng - 0.12, lat - 0.08], [lng + 0.12, lat + 0.08]];
  }
  // un punct singur (sau câteva apropiate): lăsăm loc în jur, ca harta să nu se lipească de el
  const padLng = Math.max(0, 0.006 - (e - w) / 2), padLat = Math.max(0, 0.004 - (n - s) / 2);
  // cu desenul ca imagine, lăsăm loc și pentru urechi și coadă, care ies puțin din puncte
  const ex = reveal && (reveal.images || reveal.traces) ? 0.12 : 0, exLng = (e - w) * ex, exLat = (n - s) * ex;
  return [[w - padLng - exLng, s - padLat - exLat], [e + padLng + exLng, n + padLat + exLat]];
}
const mineIdx = () => (state && state.my_point ? state.my_point.i : -1);
const pointAt = (i) => state.points.find((p) => p.i === i);

function geo() {
  return { type: 'FeatureCollection', features: state.points.map((p) => ({
    type: 'Feature', geometry: { type: 'Point', coordinates: [p.lng, p.lat] },
    properties: { lit: !dimmed(p.i) && (p.lit || stage > 0), mine: p.i === mineIdx(), decoy: dimmed(p.i) },
  })) };
}

function render() {
  if (!state) return;
  // Cu formă: bara se umple până la prag, nu până la toate punctele.
  const goal = state.shape ? state.threshold : state.total;
  $('count').textContent = state.shape
    ? state.lit + ' ' + T.pts + (reveal ? '' : ' · ' + T.goal + ' ' + goal)
    : state.lit + ' ' + T.of + ' ' + state.total + ' ' + T.pts;
  $('bar').firstElementChild.style.width = (goal ? Math.min(100, 100 * state.lit / goal) : 0) + '%';
  $('done').style.display = !state.shape && state.total && state.lit === state.total ? 'block' : 'none';
  if (usePlain) renderPlain();
  else if (mapReady) map.getSource('pts').setData(geo());
}

// Fără MapLibre sau fără WebGL: punctele, pe fond simplu.
function plainProj() {
  const box = $('plain');
  const [[w, s], [e, n]] = bounds();
  const k = Math.cos((s + n) / 2 * Math.PI / 180), gw = (e - w) * k || 1, gh = (n - s) || 1;
  // aceleași margini ca pe hartă, ca punctele să nu intre sub caseta cu titlul
  const W = box.clientWidth, H = box.clientHeight, top = PAD.top, bottom = Math.max(40, PAD.bottom / 2);
  const scale = Math.min((W - PAD.left - PAD.right) / gw, (H - top - bottom) / gh);
  const ox = (W - gw * scale) / 2, oy = top + ((H - top - bottom) - gh * scale) / 2;
  return (lng, lat) => [ox + (lng - w) * k * scale, oy + (n - lat) * scale];
}

function renderPlain() {
  const box = $('plain');
  box.style.display = 'block';
  const proj = plainProj();
  box.textContent = '';
  if (reveal && reveal.images) {
    if (!plainArt) plainArt = {};
    {
      for (const k of artList()) { if (plainArt[k]) continue; const im = new Image(); im.className = 'art'; im.src = reveal.images[k]; plainArt[k] = im; }
    }
    const c = reveal.images.corners, [x0, y0] = proj(c[0][0], c[0][1]), [x1, y1] = proj(c[2][0], c[2][1]);
    for (const k of Object.keys(plainArt)) {  // aceleași elemente de fiecare dată, ca imaginea să nu se reîncarce
      const im = plainArt[k];
      im.style.left = x0 + 'px'; im.style.top = y0 + 'px'; im.style.width = (x1 - x0) + 'px'; im.style.height = (y1 - y0) + 'px';
      im.style.opacity = artOp[k];
      box.appendChild(im);
    }
  }
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.id = 'plainLines';
  box.appendChild(svg);
  const put = (lng, lat, cls) => {
    const dot = document.createElement('i'), [x, y] = proj(lng, lat);
    dot.className = cls;
    dot.style.left = x + 'px';
    dot.style.top = y + 'px';
    box.appendChild(dot);
  };
  for (const p of state.points) {
    const decoy = dimmed(p.i);
    put(p.lng, p.lat, (decoy ? 'decoy ' : p.lit || stage > 0 ? 'lit ' : '') + (p.i === mineIdx() ? 'mine' : ''));
  }
  if (reveal && eyesShown) for (const e of reveal.eyes) put(e[0], e[1], 'eye');
  if (lastLines) plainLines(lastLines);
}

function plainLines(feats) {
  const svg = $('plainLines');
  if (!svg) return;
  const proj = plainProj();
  svg.textContent = '';
  for (const f of feats) {
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
    line.setAttribute('points', f.geometry.coordinates.map((c) => proj(c[0], c[1]).join(',')).join(' '));
    line.setAttribute('fill', 'none');
    line.setAttribute('stroke', f.properties.c);
    line.setAttribute('stroke-opacity', f.properties.a);
    line.setAttribute('stroke-width', big ? 4 : 2.5);
    line.setAttribute('stroke-linecap', 'round');
    line.setAttribute('stroke-linejoin', 'round');
    svg.appendChild(line);
  }
}

// Raza punctelor ține pasul cu harta: o fracțiune din distanța dintre două puncte vecine, la orice zoom.
function radius(fraction) {
  const a = state.points[0] || { lat: state.center[0] }, kx = Math.cos(a.lat * Math.PI / 180) * 111320;
  const nearest = state.points.map((p) => {  // punctele nu mai stau pe o grilă: luăm vecinul obișnuit (mediana)
    let best = Infinity;
    for (const q of state.points) if (q !== p) best = Math.min(best, Math.hypot((q.lng - p.lng) * kx, (q.lat - p.lat) * 111320));
    return best;
  }).sort((x, y) => x - y);
  const median = nearest[nearest.length >> 1];
  const spacing = Number.isFinite(median) && median > 0 ? median : 300;  // cu un singur punct nu avem vecini
  const mpp0 = 78271.5 * Math.cos(a.lat * Math.PI / 180);  // metri pe pixel la zoom 0
  const at = (zoom) => fraction * spacing / (mpp0 / Math.pow(2, zoom));
  return ['interpolate', ['exponential', 2], ['zoom'], 6, at(6), 20, at(20)];
}

async function loadStyle() {
  try {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), 6000);
    const res = await fetch(CFG.style, { signal: stop.signal });
    clearTimeout(timer);
    if (!res.ok) throw new Error('style');
    return await res.json();
  } catch (e) {
    mapWarn = T.nomap;
    return BLANK;
  }
}

async function start() {
  started = true;
  try {
    if (!window.maplibregl) throw new Error('no maplibre');
    // PAD lasă loc sus pentru numărătoare și jos pentru mesajul de la sfârșit
    map = new maplibregl.Map({
      container: 'map', style: await loadStyle(), bounds: bounds(), fitBoundsOptions: { padding: PAD, maxZoom: 15.5 },
      maxZoom: 17, attributionControl: { compact: true }, dragRotate: false, pitchWithRotate: false,
    });
    map.touchZoomRotate.disableRotation();
    map.on('load', () => {
      map.addSource('pts', { type: 'geojson', data: geo() });
      map.addSource('lines', { type: 'geojson', data: EMPTY });
      map.addSource('eyes', { type: 'geojson', data: EMPTY });
      const lineLook = { 'line-cap': 'round', 'line-join': 'round' };
      map.addLayer({ id: 'line-glow', type: 'line', source: 'lines', layout: lineLook,
        paint: { 'line-color': ['to-color', ['get', 'c']], 'line-width': big ? 16 : 10, 'line-blur': big ? 12 : 8,
                 'line-opacity': ['*', 0.55, ['get', 'a']] } });
      map.addLayer({ id: 'line-core', type: 'line', source: 'lines', layout: lineLook,
        paint: { 'line-color': ['to-color', ['get', 'c']], 'line-width': big ? 4 : 2.5, 'line-opacity': ['get', 'a'] } });
      map.addLayer({ id: 'glow', type: 'circle', source: 'pts',
        filter: ['all', ['==', ['get', 'lit'], true], ['!=', ['get', 'decoy'], true]],
        paint: { 'circle-radius': radius(0.8), 'circle-blur': 1, 'circle-opacity': 0.55,
                 'circle-color': ['case', ['get', 'mine'], '#FF4FD8', '#C6FF3D'] } });
      map.addLayer({ id: 'core', type: 'circle', source: 'pts',
        paint: { 'circle-radius': radius(0.26),
                 'circle-color': ['case', ['get', 'mine'], '#FF4FD8', ['get', 'lit'], '#C6FF3D', '#6A6696'],
                 'circle-opacity': ['case', ['get', 'decoy'], 0.12, ['get', 'lit'], 1, ['get', 'mine'], 1, 0.75],
                 'circle-stroke-color': '#FFFFFF', 'circle-stroke-width': ['case', ['get', 'mine'], 2, 0] } });
      map.addLayer({ id: 'eye-glow', type: 'circle', source: 'eyes',
        paint: { 'circle-radius': radius(2.2), 'circle-blur': 1, 'circle-color': '#FFE28A', 'circle-opacity': 0 } });
      map.addLayer({ id: 'eye-core', type: 'circle', source: 'eyes',
        paint: { 'circle-radius': radius(0.5), 'circle-color': '#FFFFFF', 'circle-opacity': 0 } });
      mapReady = true;
      map.on('move', redrawFx);  // pânza desenului stă peste hartă: se reașază când harta se mișcă
      render();
      if (!big) {  // pe telefon, creditele hărții pornesc strânse sub butonul „i”, ca să nu acopere punctele
        const credits = document.querySelector('.maplibregl-ctrl-attrib');
        if (credits) { credits.classList.remove('maplibregl-compact-show'); credits.removeAttribute('open'); }
      }
    });
  } catch (e) {
    usePlain = true;
    mapWarn = T.nomap;
    $('map').style.display = 'none';
  }
  warn(mapWarn);
  render();
}

// Desenele ca imagini: sursă de tip `image` cu cele patru colțuri, pusă sub linii și puncte. Se adaugă abia
// când serverul trimite adresele (la pornirea unirii); înainte, harta nu știe că există.
function ensureArt() {
  if (!mapReady || !reveal || !reveal.images) return;
  artReady = true;
  for (const k of artList()) {  // forma finală vine abia la a doua declanșare: o adăugăm când apare
    if (artKeys.includes(k)) continue;
    artKeys.push(k);
    map.addSource('art-' + k, { type: 'image', url: reveal.images[k], coordinates: reveal.images.corners });
    map.addLayer({ id: 'art-' + k, type: 'raster', source: 'art-' + k,
      paint: { 'raster-opacity': 0, 'raster-fade-duration': 0, 'raster-resampling': 'linear' } }, 'line-glow');
  }
}

// ---------- Unirea punctelor ----------
// Ordinea: numărătoare 10..1, liniile cangurului, pauză, liniile care închid bufnița, ochii la urmă.
// Timpul e al serverului (reveal.offset), ca toate ecranele să fie în aceeași clipă.

const ease = (p) => (p <= 0 ? 0 : p >= 1 ? 1 : p * p * (3 - 2 * p));
const mix = (f) => 'rgb(' + GREEN.map((v, i) => Math.round(v + (GOLD[i] - v) * f)).join(',') + ')';

function cut(path, p) {  // traseul, tăiat la fracțiunea p din lungimea lui
  if (p >= 1) return path;
  const kx = Math.cos(path[0][1] * Math.PI / 180);
  const len = (a, b) => Math.hypot((b[0] - a[0]) * kx, b[1] - a[1]);
  let left = 0;
  for (let i = 1; i < path.length; i++) left += len(path[i - 1], path[i]);
  left *= p;
  const out = [path[0]];
  for (let i = 1; i < path.length; i++) {
    const d = len(path[i - 1], path[i]);
    if (left >= d) { out.push(path[i]); left -= d; continue; }
    const f = d ? left / d : 0;
    out.push([path[i - 1][0] + (path[i][0] - path[i - 1][0]) * f, path[i - 1][1] + (path[i][1] - path[i - 1][1]) * f]);
    break;
  }
  return out;
}

function drawLines(kp, op, ep) {
  const feats = [];
  const add = (paths, p, c, a) => {
    if (p <= 0) return;
    for (const path of paths) feats.push({ type: 'Feature', properties: { c: c, a: a },
      geometry: { type: 'LineString', coordinates: cut(path, p) } });
  };
  if (reveal) {
    add(reveal.lines.kangaroo, kp, mix(op), 1);
    add(reveal.lines.fade, kp, mix(op), 1 - 0.88 * op);
    add(reveal.lines.owl, op, mix(1), 1);
  }
  lastLines = feats;
  // Imaginile: cangurul apare în prima etapă, apoi se topește în bufniță (încrucișare); la final rămâne bufnița.
  const hasArt = !!reveal && !!reveal.images;
  // Cu vedere intermediară: întâi apar liniile comune, apoi se topesc în cangur.
  const mid = hasArt && !!reveal.images.middle, SPLIT = 0.45;
  const mp = mid ? Math.min(1, kp / SPLIT) : 0, kk = mid ? Math.max(0, (kp - SPLIT) / (1 - SPLIT)) : kp;
  artOp = hasArt ? { middle: mp * (1 - kk) * (1 - op), kangaroo: kk * (1 - op), owl: op } : { middle: 0, kangaroo: 0, owl: 0 };
  if (hasArt && reveal.two_step) artOp = { middle: kp * (1 - op), kangaroo: 0, owl: op };  // fără cangur la mijloc
  const eyesOn = !!reveal && reveal.eyes.length > 0 && ep > 0;  // ochii doar pentru formele care îi au
  if (usePlain) {
    if (eyesOn !== eyesShown) { eyesShown = eyesOn; renderPlain(); }
    else {
      plainLines(feats);
      if (plainArt) for (const k of Object.keys(plainArt)) plainArt[k].style.opacity = artOp[k];
    }
    return;
  }
  if (!mapReady) return;
  if (hasArt) {
    ensureArt();
    for (const k of artKeys) map.setPaintProperty('art-' + k, 'raster-opacity', artOp[k]);
  } else if (artReady) {
    for (const k of artKeys) map.setPaintProperty('art-' + k, 'raster-opacity', 0);
  }
  map.getSource('lines').setData({ type: 'FeatureCollection', features: feats });
  if (eyesOn !== eyesShown) {
    eyesShown = eyesOn;
    map.getSource('eyes').setData(eyesOn ? { type: 'FeatureCollection', features: reveal.eyes.map((e) => ({
      type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: e } })) } : EMPTY);
  }
  map.setPaintProperty('eye-glow', 'circle-opacity', 0.8 * ep);
  map.setPaintProperty('eye-core', 'circle-opacity', ep);
}

// ---------- Desenul trasat (forme cu `traces`) ----------
// Liniile vin ca trasee în coordonatele formei (0..100) și se desenează albe pe o pânză peste hartă: întâi primele
// linii, apoi restul. Fiecare bucată se trasează de la un capăt la altul și pornește la întâmplare (aceeași ordine
// pe toate ecranele: sămânța e clipa pornirii). La sfârșit harta se stinge și un fascicul de lumină trece de la
// stânga la dreapta prin contur, ca și cum sursa ar fi în spatele lui.
let fxState = null, pieces = null, piecesKey = '', glowCanvas = null, glowKey = '', beamCanvas = null;

function rng(seed) {
  let s = (seed >>> 0) || 1;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}

function buildPieces() {
  const tr = reveal.traces, key = reveal.at + ':' + (tr.owl ? 1 : 0);
  if (piecesKey === key) return;
  piecesKey = key;
  const rand = rng(reveal.at % 2147483647);
  const chop = (paths, widths) => {  // bucăți de cel mult vreo 9 unități, fiecare cu clipa, sensul și grosimea ei
    const out = [];
    for (let pi = 0; pi < paths.length; pi++) {
      const path = paths[pi], w = widths && widths[pi];
      let cur = [path[0]], len = 0;
      for (let i = 1; i < path.length; i++) {
        cur.push(path[i]);
        len += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
        if (len >= 9 && i < path.length - 1) { out.push({ pts: cur, len: len, w: w }); cur = [path[i]]; len = 0; }
      }
      if (cur.length > 1) out.push({ pts: cur, len: len, w: w });
    }
    for (const p of out) {
      if (rand() < 0.5) p.pts = p.pts.slice().reverse();
      p.d = 0.2 + 0.2 * rand();
      p.t0 = rand() * (1 - p.d);
    }
    return out;
  };
  pieces = { middle: chop(tr.middle, tr.widths && tr.widths.middle),  // primele linii ies la fel și fără restul
             owl: tr.owl ? chop(tr.owl, tr.widths && tr.widths.owl) : [] };
}

function fxProj() {  // din coordonatele formei în pixelii ecranului, după cele trei colțuri ale pătratului
  const c = reveal.traces.corners;
  let tl, tr, bl;
  if (mapReady) {
    const q = (p) => { const s = map.project(p); return [s.x, s.y]; };
    tl = q(c[0]); tr = q(c[1]); bl = q(c[3]);
  } else {
    const proj = plainProj();
    tl = proj(c[0][0], c[0][1]); tr = proj(c[1][0], c[1][1]); bl = proj(c[3][0], c[3][1]);
  }
  return { ox: tl[0], oy: tl[1], ax: (tr[0] - tl[0]) / 100, ay: (tr[1] - tl[1]) / 100,
           bx: (bl[0] - tl[0]) / 100, by: (bl[1] - tl[1]) / 100, scale: Math.hypot(tr[0] - tl[0], tr[1] - tl[1]) / 100 };
}

function drawBeam(ctx, P, bp) {
  const S = 384, tr = reveal.traces;
  if (!glowCanvas || glowKey !== piecesKey) {  // conturul întreg, o dată, pe o pânză mică
    glowKey = piecesKey;
    glowCanvas = document.createElement('canvas'); glowCanvas.width = glowCanvas.height = S;
    beamCanvas = document.createElement('canvas'); beamCanvas.width = beamCanvas.height = S;
    const g = glowCanvas.getContext('2d'), k = S / 100, wsets = tr.widths || {};
    g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = '#fff'; g.fillStyle = '#fff';
    for (const key of ['middle', 'owl']) {  // fiecare traseu cu grosimea lui
      const ws = wsets[key] || [];
      (tr[key] || []).forEach((path, idx) => {
        g.lineWidth = Math.max(1, (ws[idx] || tr.stroke) * k);
        g.beginPath(); g.moveTo(path[0][0] * k, path[0][1] * k);
        for (let i = 1; i < path.length; i++) g.lineTo(path[i][0] * k, path[i][1] * k);
        g.stroke();
      });
    }
    for (const d of tr.dots || []) { g.beginPath(); g.arc(d[0] * k, d[1] * k, d[2] * k, 0, 2 * Math.PI); g.fill(); }
    const poly = (pts) => { g.beginPath(); g.moveTo(pts[0][0] * k, pts[0][1] * k);
      for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0] * k, pts[i][1] * k); g.closePath(); g.fill(); };
    for (const f of tr.fills || []) poly(f);
    if (tr.holes && tr.holes.length) {  // sclipirile: gauri in irisul plin
      g.globalCompositeOperation = 'destination-out';
      for (const h of tr.holes) poly(h);
      g.globalCompositeOperation = 'source-over';
    }
  }
  // sursa de lumină trece prin spatele desenului, de la stânga la dreapta; luminează doar ce e aproape de ea
  const u = -0.3 + 1.6 * bp, v = 0.52, env = Math.sin(Math.PI * Math.min(1, Math.max(0, bp)));
  const b = beamCanvas.getContext('2d');
  b.globalCompositeOperation = 'source-over';
  b.clearRect(0, 0, S, S);
  b.drawImage(glowCanvas, 0, 0);
  const grad = b.createRadialGradient(u * S, v * S, 0, u * S, v * S, 0.62 * S);
  grad.addColorStop(0, 'rgba(255,255,255,1)'); grad.addColorStop(0.45, 'rgba(255,255,255,.55)'); grad.addColorStop(1, 'rgba(255,255,255,0)');
  b.globalCompositeOperation = 'destination-in';
  b.fillStyle = grad;
  b.fillRect(0, 0, S, S);
  const sx = P.ox, sy = P.oy, sw = 100 * P.ax, sh = 100 * P.by, lx = sx + u * sw, ly = sy + v * sh, N = 46;
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.imageSmoothingEnabled = true;
  for (let i = 1; i <= N; i++) {  // copii din ce în ce mai mari în jurul sursei: razele care ies prin contur
    const s = 1 + i * 0.03;
    ctx.globalAlpha = 0.085 * env * (1 - i / (N + 1));
    ctx.drawImage(beamCanvas, lx + (sx - lx) * s, ly + (sy - ly) * s, sw * s, sh * s);
  }
  ctx.restore();
}

function drawFx(kp, op, fadeP, beamP) {
  fxState = [kp, op, fadeP, beamP];
  const cv = $('fx'), dpr = Math.min(window.devicePixelRatio || 1, 2), w = cv.clientWidth, h = cv.clientHeight;
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
  const ctx = cv.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  if (!reveal || !reveal.traces || !(mapReady || usePlain) || (kp <= 0 && op <= 0)) return;
  buildPieces();
  const P = fxProj(), X = (p) => P.ox + p[0] * P.ax + p[1] * P.bx, Y = (p) => P.oy + p[0] * P.ay + p[1] * P.by;
  const lw = Math.max(2, reveal.traces.stroke * P.scale);
  if (fadeP > 0) { ctx.fillStyle = 'rgba(6, 5, 16, ' + (0.94 * fadeP) + ')'; ctx.fillRect(0, 0, w, h); }
  if (beamP > 0 && beamP < 1 && reveal.traces.owl) drawBeam(ctx, P, beamP);
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = '#fff'; ctx.fillStyle = '#fff'; ctx.lineWidth = lw;
  ctx.shadowColor = 'rgba(255, 255, 255, .7)'; ctx.shadowBlur = lw * 1.5;
  const trace = (list, prog) => {
    for (const p of list) {
      const f = (prog - p.t0) / p.d;
      if (f <= 0) continue;
      const w = Math.max(2, (p.w || reveal.traces.stroke) * P.scale);  // detaliile fine rămân subțiri
      ctx.lineWidth = w; ctx.shadowBlur = w * 1.5;
      ctx.beginPath();
      ctx.moveTo(X(p.pts[0]), Y(p.pts[0]));
      for (let i = 1; i < p.pts.length; i++) ctx.lineTo(X(p.pts[i]), Y(p.pts[i]));
      ctx.setLineDash(f < 1 ? [f * p.len * P.scale, 1e5] : []);
      ctx.stroke();
    }
    ctx.setLineDash([]);
  };
  trace(pieces.middle, kp);
  trace(pieces.owl, op);
  const tr = reveal.traces;
  if (op > 0.8 && (tr.dots || tr.fills)) {  // petele pline si irisul, la urma
    ctx.lineWidth = lw; ctx.shadowBlur = lw * 1.5;
    ctx.globalAlpha = Math.min(1, (op - 0.8) / 0.2);
    for (const d of tr.dots || []) { ctx.beginPath(); ctx.arc(X(d), Y(d), d[2] * P.scale, 0, 2 * Math.PI); ctx.fill(); }
    const poly = (pts) => { ctx.beginPath(); ctx.moveTo(X(pts[0]), Y(pts[0]));
      for (let i = 1; i < pts.length; i++) ctx.lineTo(X(pts[i]), Y(pts[i])); ctx.closePath(); ctx.fill(); };
    for (const f of tr.fills || []) poly(f);
    if (tr.holes && tr.holes.length) {  // sclipirile: gauri in irisul plin
      ctx.shadowBlur = 0; ctx.fillStyle = '#060510';
      for (const h of tr.holes) poly(h);
      ctx.fillStyle = '#fff';
    }
    ctx.globalAlpha = 1;
  }
  ctx.shadowBlur = 0;
}
const redrawFx = () => { if (fxState) drawFx(fxState[0], fxState[1], fxState[2], fxState[3]); };

function onPhase(phase, n) {
  const cd = $('cd');
  // `count` = numărătoarea dinaintea primelor linii, `fcount` = cea dinaintea formei finale (liniile rămân pe ecran)
  if (phase === 'count' || phase === 'fcount') {
    cd.className = 'on';
    cd.innerHTML = '<span>' + n + '</span>';
  } else { cd.className = ''; cd.textContent = ''; }
  // harta se așază pe toată forma o singură dată, când începe ceva (numărătoarea sau, fără ea, primele linii)
  if (mapReady && !fitted && phase !== 'wait') { fitted = true; map.fitBounds(bounds(), { padding: PAD, duration: 1500 }); }
  stage = phase === 'wait' || phase === 'count' ? 0 : phase === 'kangaroo' || phase === 'hold' || phase === 'fcount' ? 1 : 2;
  render();
}

function frame() {
  clearTimeout(timer);
  timer = 0;
  if (!reveal || !state) return;
  const tl = reveal.timeline, cd = tl.countdown * 1000, k = tl.kangaroo * 1000, hold = tl.hold * 1000,
        o = tl.owl * 1000, end = cd + k + hold + o + tl.eyes_after * 1000;
  const t = Date.now() + reveal.offset - reveal.at;
  let phase = 'eyes', kp = 1, op = 1, n = 0;
  if (reveal.two_step) {
    // În doi pași: primele linii apar după numărătoare și rămân; forma finală vine la a doua declanșare.
    const tf = reveal.final_at ? t - (reveal.final_at - reveal.at) : -Infinity, fc = (tl.final_countdown || 0) * 1000;
    const fade = (tl.fade || 0) * 1000, beam = (tl.beam || 0) * 1000;  // doar la desenul trasat
    const endTwo = reveal.final_at ? reveal.final_at - reveal.at + o + (reveal.traces ? fade + beam : tl.eyes_after * 1000) : Infinity;
    if (t < 0) { phase = 'wait'; kp = op = 0; }
    else if (t < cd) { phase = 'count'; kp = op = 0; n = Math.ceil((cd - t) / 1000); }
    else if (tf < -fc) { kp = Math.min(1, (t - cd) / k); op = 0; phase = kp < 1 ? 'kangaroo' : 'hold'; }
    else if (tf < 0) { phase = 'fcount'; op = 0; n = Math.ceil(-tf / 1000); }
    else if (tf < o) { phase = 'owl'; op = tf / o; }
    else if (t < endTwo) phase = 'pause';
    if (phase + n !== lastKey) { lastKey = phase + n; onPhase(phase, n); }
    drawLines(ease(kp), ease(op), phase === 'eyes' ? Math.min(1, (t - endTwo) / 1500) : 0);
    if (reveal.traces) {  // trasare liniară, apoi harta se stinge și trece fasciculul (pornește puțin înainte de întuneric)
      const after = tf - o;
      drawFx(kp, op, fade ? Math.min(1, Math.max(0, after / fade)) : 0, beam ? (after - fade * 0.6) / beam : 0);
    }
    if (phase === 'hold') { timer = setTimeout(frame, 250); return; }  // așteaptă a doua declanșare, fără cadre dese
    if (t < endTwo + 4000 || !(mapReady || usePlain)) {
      const mine = timer = setTimeout(frame, 250);
      requestAnimationFrame(() => { if (timer === mine) frame(); });
    }
    return;
  }
  if (t < 0) { phase = 'wait'; kp = op = 0; }
  else if (t < cd) { phase = 'count'; kp = op = 0; n = Math.ceil((cd - t) / 1000); }
  else if (t < cd + k) { phase = 'kangaroo'; kp = (t - cd) / k; op = 0; }
  else if (t < cd + k + hold) { phase = 'hold'; op = 0; }
  else if (t < cd + k + hold + o) { phase = 'owl'; op = (t - cd - k - hold) / o; }
  else if (t < end) phase = 'pause';
  if (phase + n !== lastKey) { lastKey = phase + n; onPhase(phase, n); }
  drawLines(ease(kp), ease(op), phase === 'eyes' ? Math.min(1, (t - end) / 1500) : 0);
  // După ce s-au aprins ochii mai desenăm puțin (dacă harta abia se încarcă), apoi ne oprim.
  if (t < end + 4000 || !(mapReady || usePlain)) {
    // La fiecare cadru; iar dacă fereastra nu primește cadre (ascunsă, în fundal), măcar de patru ori pe secundă.
    const mine = timer = setTimeout(frame, 250);
    requestAnimationFrame(() => { if (timer === mine) frame(); });
  }
}

function setReveal(r) {
  if (!r) {
    if (!reveal) return;
    reveal = null; stage = 0; lastKey = ''; fitted = false; decoys = new Set(); late = new Set();
    drawFx(0, 0, 0, 0); fxState = null; piecesKey = '';
    $('cd').className = '';
    drawLines(0, 0, 0);
    render();
    syncSound();
    return;
  }
  if (reveal && reveal.at === r.at && reveal.final_at === r.final_at) return;
  if (!reveal || reveal.at !== r.at) fitted = false;
  reveal = Object.assign({}, r, { offset: r.now - Date.now() });
  clearTimeout(timer); timer = 0;  // și când vine doar a doua declanșare, pornim iar cadrele
  decoys = new Set(r.decoys);
  late = new Set(r.late);
  lastKey = '';
  if (!timer) frame();
  syncSound();
}

// ---------- Sunetul reveal-ului (doar pe ecranul mare) ----------
// O singură piesă (static/audio/, momentele ei în reveal-muzica.json): partea de pregătire cântă în buclă până la
// a doua declanșare; cât ține numărătoarea urcă un „riser" făcut pe loc, apoi dropul pornește exact în clipa
// formei finale (timpul serverului, programat pe ceasul audio). Browserul cere o apăsare pe pagină ca să dea sunet.
const snd = { ctx: null, on: false, muted: false, key: '', live: [] };

function loopBuffer(buf, a, b, xf) {  // bucla de pregătire, cu capetele topite unul în altul (fără pocnet la reluare)
  const sr = buf.sampleRate, i0 = Math.floor(a * sr), n = Math.floor((b - a) * sr), x = Math.floor(xf * sr), len = n - x;
  const out = snd.ctx.createBuffer(buf.numberOfChannels, len, sr);
  for (let ch = 0; ch < buf.numberOfChannels; ch++) {
    const src = buf.getChannelData(ch), dst = out.getChannelData(ch);
    for (let i = 0; i < len; i++) dst[i] = src[i0 + i];
    for (let i = 0; i < x; i++) dst[i] += src[i0 + len + i] * Math.cos(i / x * Math.PI / 2);  // coada sfârșitului, peste început
  }
  return out;
}

async function soundToggle() {
  const btn = $('snd');
  if (snd.on) {  // a doua apăsare: mut / cu sunet
    snd.muted = !snd.muted;
    snd.master.gain.setTargetAtTime(snd.muted ? 0 : 1, snd.ctx.currentTime, 0.05);
    btn.textContent = snd.muted ? '🔇' : '🔊';
    return;
  }
  btn.textContent = '…';
  try {
    if (!snd.ctx) {
      snd.ctx = new (window.AudioContext || window.webkitAudioContext)();
      const comp = snd.ctx.createDynamicsCompressor();  // să nu se spargă sunetul când se adună riserul cu piesa
      snd.master = snd.ctx.createGain();
      snd.master.connect(comp); comp.connect(snd.ctx.destination);
      snd.meta = await (await fetch('/static/audio/reveal-muzica.json', { cache: 'no-store' })).json();
      const raw = await (await fetch('/static/audio/' + snd.meta.file)).arrayBuffer();
      snd.buf = await snd.ctx.decodeAudioData(raw);
      snd.loop = loopBuffer(snd.buf, snd.meta.loop_start, snd.meta.loop_end, snd.meta.xfade);
      const nb = snd.ctx.createBuffer(1, snd.ctx.sampleRate * 2, snd.ctx.sampleRate), d = nb.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      snd.noise = nb;
    }
    await snd.ctx.resume();
  } catch (e) {
    btn.textContent = CFG.lang === 'en' ? '🔇 Sound failed, tap to retry' : '🔇 Sunetul nu a pornit, apasă din nou';
    snd.ctx = null;
    return;
  }
  snd.on = true; snd.key = '';
  btn.className = 'on'; btn.textContent = '🔊';
  syncSound();
}

function sndStop(list, at, fade) {  // oprește lin niște surse (fiecare cu volumul ei)
  for (const n of list) {
    try {
      n.g.gain.cancelScheduledValues(at); n.g.gain.setTargetAtTime(0, at, fade / 4);
      n.src.stop(at + fade + 0.05);
    } catch (e) { /* deja oprită */ }
  }
}

function sndPlay(buffer, when, offset, loop, vol) {
  const src = snd.ctx.createBufferSource(), g = snd.ctx.createGain();
  src.buffer = buffer; src.loop = !!loop;
  g.gain.value = vol === undefined ? 1 : vol;
  src.connect(g); g.connect(snd.master);
  src.start(when, offset || 0);
  return { src: src, g: g };
}

function sndRiser(t0, T) {  // urcarea dinaintea dropului: zgomot care se deschide, ton care urcă, tobă tot mai deasă
  const c = snd.ctx, out = [], end = T - 0.12, d = Math.max(0.2, end - t0);
  const n = sndPlay(snd.noise, t0, 0, true, 0), f = c.createBiquadFilter();
  n.src.disconnect(); f.type = 'bandpass'; f.Q.value = 0.9; n.src.connect(f); f.connect(n.g);
  f.frequency.setValueAtTime(250, t0); f.frequency.exponentialRampToValueAtTime(9000, end);
  n.g.gain.setValueAtTime(0.0001, t0); n.g.gain.exponentialRampToValueAtTime(0.5, end); n.g.gain.setValueAtTime(0, end);
  n.src.stop(end + 0.05); out.push(n);
  const o = c.createOscillator(), og = c.createGain();
  o.type = 'sawtooth'; o.frequency.setValueAtTime(73.4, t0); o.frequency.exponentialRampToValueAtTime(587.3, end);
  og.gain.setValueAtTime(0.0001, t0); og.gain.exponentialRampToValueAtTime(0.09, end); og.gain.setValueAtTime(0, end);
  o.connect(og); og.connect(snd.master); o.start(t0); o.stop(end + 0.05); out.push({ src: o, g: og });
  const beat = 60 / (snd.meta.bpm || 125), hits = [];
  let t = end;  // de la drop înapoi: treizecidoimi, șaisprezecimi, optimi, apoi pătrimi
  for (const [span, step] of [[beat, beat / 8], [beat * 2, beat / 4], [beat * 4, beat / 2], [1e9, beat]]) {
    const from = Math.max(t0, t - span);
    for (let h = t - step; h >= from - 1e-6; h -= step) hits.push(h);
    t = from;
    if (t <= t0) break;
  }
  for (const h of hits) {
    const vol = 0.12 + 0.5 * Math.pow((h - t0) / d, 1.6), s = sndPlay(snd.noise, h, Math.random(), false, 0), hp = c.createBiquadFilter();
    s.src.disconnect(); hp.type = 'highpass'; hp.frequency.value = 1400; s.src.connect(hp); hp.connect(s.g);
    s.g.gain.setValueAtTime(vol, h); s.g.gain.exponentialRampToValueAtTime(0.001, h + 0.09);
    s.src.stop(h + 0.1); out.push(s);
  }
  return out;
}

function syncSound() {
  if (!snd.on || !snd.buf) return;
  const c = snd.ctx, now = c.currentTime, key = reveal ? reveal.at + ':' + (reveal.final_at || 0) : 'none';
  if (key === snd.key) return;
  snd.key = key;
  sndStop(snd.live, now, 0.3); snd.live = [];  // ce era programat pentru o declanșare mai veche
  const until = reveal && reveal.final_at ? (reveal.final_at - (Date.now() + reveal.offset)) / 1000 : null;
  const dropLen = snd.buf.duration - snd.meta.drop_at;
  if (until === null || until > 0) {  // pregătirea, în buclă
    if (!snd.build) {
      snd.build = sndPlay(snd.loop, now, 0, true, 0);
      snd.build.g.gain.setTargetAtTime(snd.meta.build_gain || 1, now, 0.4);
    }
  }
  if (until === null) return;
  if (until > 0) {  // riser cât ține numărătoarea, o clipă de liniște, apoi dropul exact la forma finală
    // Dacă e timp, piesa intră cu lovitura ei de dinaintea dropului (lead_at), așezată ca dropul să cadă exact la T.
    const T = now + until, lead = snd.meta.lead_at === undefined ? 0 : snd.meta.drop_at - snd.meta.lead_at;
    const pre = lead > 0 && until > lead + 0.4 ? lead : 0;
    snd.live = sndRiser(now, T);
    if (snd.build) { sndStop([snd.build], Math.max(now, T - pre - 0.45), 0.3); snd.build = null; }
    snd.live.push(sndPlay(snd.buf, T - pre, snd.meta.drop_at - pre, false, snd.meta.drop_gain || 1));
    snd.plan = { T: T, pre: pre };
  } else {
    if (snd.build) { sndStop([snd.build], now, 0.3); snd.build = null; }
    if (-until < dropLen - 1) snd.live.push(sndPlay(snd.buf, now, snd.meta.drop_at - until, false, snd.meta.drop_gain || 1));  // ecran deschis târziu
  }
}

if (document.body.classList.contains('big')) {
  $('snd').textContent = CFG.lang === 'en' ? '🔊 Turn sound on' : '🔊 Pornește sunetul';
  $('snd').addEventListener('click', soundToggle);
}

function pulse(p) {
  if (!mapReady || document.hidden) return;
  const el = document.createElement('div');
  el.innerHTML = '<div class="pulse"></div>';
  const marker = new maplibregl.Marker({ element: el }).setLngLat([p.lng, p.lat]).addTo(map);
  setTimeout(() => marker.remove(), 1700);
}

function tick(m) {
  const row = document.createElement('div');
  row.textContent = (m.by ? (m.avatar || '') + ' ' + m.by : T.someone) + ' ' + T.lit;
  const box = $('ticker');
  box.appendChild(row);
  while (box.children.length > (big ? 6 : 3)) box.firstElementChild.remove();
  setTimeout(() => row.remove(), 4000);
}

async function refresh() {
  try {
    const res = await fetch('/api/city' + (CFG.userId ? '?user_id=' + CFG.userId : ''), KEY ? { headers: { 'X-Admin-Key': KEY } } : {});
    if (!res.ok) throw new Error('state');
    const before = state ? state.points.length : 0;
    state = await res.json();
    if (!started) await start(); else render();
    // după ce pornește unirea, cine vedea doar un punct primește toate: harta se ajustează la ele
    if (mapReady && before && state.points.length > before) map.fitBounds(bounds(), { padding: PAD, duration: 1500, maxZoom: 15.5 });
    setReveal(state.reveal);
  } catch (e) { /* rămâne ce era; reîncercăm la următorul eveniment sau la 15 secunde */ }
}
window.refreshCity = refresh;
window.addEventListener('message', (e) => { if (e.data === 'refresh') refresh(); });

function listen() {
  const ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws/city');
  ws.onopen = () => { warn(mapWarn); refresh(); };
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.t === 'reset') { refresh(); return; }
    if (m.t === 'reveal') { setReveal(m.reveal); refresh(); return; }  // refresh: acum vin toate punctele
    if (m.t !== 'lit' || !state) return;
    const p = pointAt(m.i);  // fanul are doar punctul lui: pentru celelalte aflăm doar numărul
    if (p && !p.lit) { p.lit = true; pulse(p); tick(m); }
    state.lit = m.lit;
    render();
  };
  ws.onclose = () => { warn(T.offline); setTimeout(listen, 1500); };
}

refresh();
listen();
setInterval(refresh, 15000);  // plasă de siguranță, dacă s-a pierdut un mesaj
window.addEventListener('resize', () => { if (usePlain) render(); redrawFx(); });
</script>
</body>
</html>
"""

_CONTROL_PAGE = r"""<!doctype html>
<html lang="ro">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Harta orașului: pagina echipei</title>
<style>
  body { margin: 0; background: #0C0A1F; color: #F4F2FF; font-family: system-ui, "Segoe UI", sans-serif; }
  main { max-width: 900px; margin: 0 auto; padding: 18px; display: grid; gap: 14px; }
  h1 { margin: 0; font-size: 22px; color: #C6FF3D; }
  .row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
  label { font-size: 14px; color: #A9A5CC; }
  select, button { font: inherit; padding: 10px 14px; border-radius: 10px; border: 1px solid #2E2A55;
    background: #1A1738; color: #F4F2FF; }
  button { cursor: pointer; font-weight: 700; }
  button.go { background: #C6FF3D; color: #0C0A1F; border-color: #C6FF3D; }
  button.danger { color: #FFB4B4; }
  #status { font-size: 15px; min-height: 22px; }
  iframe { width: 100%; height: 62vh; border: 1px solid #2E2A55; border-radius: 14px; }
  a { color: #C6FF3D; }
</style>
</head>
<body>
<main>
  <h1>Harta orașului: pagina echipei</h1>
  <div class="row" id="keyrow">
    <label>Cheia echipei <input id="key" type="password" autocomplete="off" placeholder="din server/data/admin_key.txt"
      style="font: inherit; padding: 10px 14px; border-radius: 10px; border: 1px solid #2E2A55; background: #15122E; color: inherit; width: 260px"></label>
    <button id="savekey">Folosește cheia</button>
    <label id="keystate"></label>
  </div>
  <div class="row">
    <label>Durata <select id="seconds">
      <option value="20">20 de secunde</option><option value="60" selected>un minut</option>
      <option value="120">două minute</option><option value="300">cinci minute</option></select></label>
    <label>Până la <select id="until">
      <option value="50">50%</option><option value="70">70%</option><option value="90" selected>90%</option>
      <option value="100">100%</option></select></label>
    <button class="go" id="start">Pornește simularea</button>
    <button id="stop">Oprește</button>
    <button class="danger" id="reset">Stinge tot</button>
  </div>
  <div class="row">
    <button class="go" id="reveal">1. Unește punctele (primele linii)</button>
    <button class="go" id="final">2. Arată forma finală</button>
    <button id="clear">Șterge desenul</button>
    <label>Forma o declanșează partenerul care deține misiunea (sau echipa, de aici), oricând, chiar și pentru repetiții.</label>
  </div>
  <div id="status"></div>
  <iframe id="map" title="Harta"></iframe>
  <div class="row"><a id="big" href="/city" target="_blank">Deschide harta pentru ecranul mare</a></div>
</main>
<script>
// Cheia vine din partea de după # a linkului, din ce s-a scris în câmp sau din ce a ținut minte browserul.
const $ = (id) => document.getElementById(id);
const KEEP = 'kang_team_key';
let key = decodeURIComponent(location.hash.slice(1));
try { if (key) localStorage.setItem(KEEP, key); else key = localStorage.getItem(KEEP) || ''; } catch (e) {}
function say(text) { $('status').textContent = text; }
async function call(path, body) {
  const res = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Admin-Key': key },
    body: JSON.stringify(body || {}) });
  if (res.status === 403) { $('keystate').textContent = 'Cheia nu e bună.'; $('key').focus();
    throw new Error('Cheia echipei lipsește sau e greșită. Scrie-o în câmpul de sus și apasă „Folosește cheia”.'); }
  if (!res.ok) throw new Error('Serverul a refuzat (' + res.status + ').');
  return res.json();
}
$('start').onclick = async () => {
  try {
    const r = await call('/api/city/sim/start', { seconds: Number($('seconds').value), until_percent: Number($('until').value) });
    say(r.will_light ? 'Simularea a pornit: aprinde ' + r.will_light + ' puncte.' : 'Nimic de aprins: harta e deja la procentul ales.');
  } catch (e) { say(e.message); }
};
$('stop').onclick = async () => { try { await call('/api/city/sim/stop'); say('Simularea e oprită.'); } catch (e) { say(e.message); } };
$('reset').onclick = async () => {
  if (!confirm('Sting toate punctele? Cei care au aprins unul pot aprinde din nou, iar punctele primite pe el se scad.')) return;
  try { await call('/api/city/reset'); say('Toate punctele sunt stinse.'); } catch (e) { say(e.message); }
};
$('reveal').onclick = async () => {
  try { await call('/api/city/reveal'); say('Apar primele linii, fără numărătoare. Când vrei bufnița, apasă „2. Arată forma finală”.'); }
  catch (e) { say(e.message.includes('409') ? 'Harta scrie un cuvânt, nu are formă de unit.' : e.message); }
};
$('final').onclick = async () => {
  try { await call('/api/city/reveal/final'); say('A pornit numărătoarea de la 5. După ea apare forma finală pe toate hărțile.'); }
  catch (e) { say(e.message.includes('409') ? 'Apasă întâi „1. Unește punctele”. Forma finală vine după primele linii.' : e.message); }
};
$('clear').onclick = async () => { try { await call('/api/city/reveal/clear'); say('Desenul e șters. Punctele au rămas cum erau.'); } catch (e) { say(e.message); } };
// cheia merge în harta de dedesubt prin partea de după #, ca să vadă toate punctele
function useKey() {
  $('key').value = key;
  $('map').src = '/city/map?mode=embed&k=' + Date.now() + '#' + encodeURIComponent(key);
  $('big').href = '/city#' + encodeURIComponent(key);
  if (!key) { $('keystate').textContent = ''; say('Lipsește cheia echipei. Scrie-o în câmpul de sus.'); return; }
  // o cerere care nu schimbă nimic, doar ca să se vadă pe loc dacă cheia e bună
  fetch('/api/city', { headers: { 'X-Admin-Key': key } }).then((r) => r.json()).then((c) => {
    const ok = Array.isArray(c.points) && c.points.length > 0 && c.points[0].assigned !== undefined;  // doar echipa primește câmpul
    $('keystate').textContent = ok ? 'Cheia e bună.' : 'Cheia nu e bună.';
    say(ok ? c.lit + ' din ' + c.total + ' puncte aprinse. Pragul e ' + c.threshold + '.' : 'Cheia echipei e greșită. Scrie-o din nou în câmpul de sus.');
  }).catch(() => say('Serverul nu răspunde.'));
}
$('savekey').onclick = () => { key = $('key').value.trim(); try { localStorage.setItem(KEEP, key); } catch (e) {} useKey(); };
$('key').onkeydown = (e) => { if (e.key === 'Enter') $('savekey').onclick(); };
useKey();
</script>
</body>
</html>
"""


def city_map_page(mode: str = "embed", lang: str = "ro", user_id: str | None = None) -> str:
    cfg = {
        "lang": lang if lang in ("ro", "en") else "ro",
        # id-urile sunt hexazecimale; orice altceva e aruncat, ca să nu ajungă text străin în pagină
        "userId": user_id if user_id and re.fullmatch(r"[0-9a-f]{1,64}", user_id) else None,
        "style": MAP_STYLE,
    }
    return (
        _MAP_PAGE.replace("__MAPLIBRE__", MAPLIBRE)
        .replace("__LANG__", cfg["lang"])
        .replace("__MODE__", "big" if mode == "big" else "embed")
        .replace("__CFG__", json.dumps(cfg))
    )


def city_control_page() -> str:
    return _CONTROL_PAGE
