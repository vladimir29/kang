"""Paginile Momentului 2: telefonul fanului (/c), peretele de pe ecranul mare (/wall), pagina artistului (/artist#CHEIE).

Toate citesc starea din API-ul din clips.py și o recitesc la fiecare eveniment de pe /ws (plus o dată la 3 secunde).
Textul venit de la oameni se pune doar cu textContent, niciodată ca HTML.
"""

import html

_CSS = """
*{box-sizing:border-box}html,body{margin:0;background:#0C0A1F;color:#F2F0FF;font:16px/1.4 system-ui,'Segoe UI',Roboto,sans-serif}
h1{font-size:1.5em;margin:0}h2{font-size:1.05em;margin:0 0 .4em}p{margin:.3em 0}
.dim{color:#9A96C0}.neon{color:#C6FF3D}.pink{color:#FF4FD8}.err{color:#FF6B81}
.wrap{max-width:560px;margin:0 auto;padding:18px}
.card{background:#17143A;border:1px solid #2B2760;border-radius:16px;padding:14px;margin:12px 0}
textarea,input[type=text]{width:100%;background:#0C0A1F;color:#F2F0FF;border:1px solid #3A3580;border-radius:12px;padding:10px;font:inherit}
textarea{min-height:92px;resize:vertical}
button{background:#C6FF3D;color:#0C0A1F;border:0;border-radius:12px;padding:10px 14px;font:600 1em system-ui;cursor:pointer;margin:4px 6px 4px 0}
button.sec{background:transparent;color:#F2F0FF;border:1px solid #3A3580}button.bad{background:#FF4FD8}
button:disabled{opacity:.4;cursor:default}
.steps{display:flex;gap:6px;margin:8px 0}.steps span{flex:1;height:6px;border-radius:3px;background:#2B2760}
.steps span.on{background:#C6FF3D}.steps span.now{background:#FF4FD8;animation:p 1s infinite alternate}
@keyframes p{from{opacity:.35}to{opacity:1}}
.tag{display:inline-block;font-size:.75em;padding:2px 8px;border-radius:99px;border:1px solid #3A3580;color:#9A96C0;margin-right:6px}
video{width:100%;border-radius:12px;background:#000;display:block}
.vid{position:relative}.vid .ai{position:absolute;left:8px;bottom:8px;background:#000A;color:#fff;font-size:.72em;padding:2px 8px;border-radius:99px}
"""

_JS = """
const TRACK = "__TRACK__";
const $ = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
async function j(url, opt) {
  const r = await fetch(url, opt); const d = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(String(d.detail || r.status)), {code: d.detail, status: r.status});
  return d;
}
// Playerul piesei și creditul cerut de licență. Sursa se pune o singură dată, ca piesa să nu o ia de la capăt.
function player(t) {
  const a = document.getElementById("song"), c = document.getElementById("credit");
  if (a && t.audio && a.dataset.src !== t.audio) { a.dataset.src = t.audio; a.src = t.audio; a.style.display = "block"; }
  if (c) c.textContent = t.credit || "";
}
function live(fn) {
  const run = () => fn().catch(() => {});
  run(); setInterval(run, 3000);
  const open = () => { try {
    const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");
    ws.onmessage = run; ws.onclose = () => setTimeout(open, 2000);
  } catch (e) {} };
  open();
}
const STEP = {received: 0, judging: 0, review: 0, accepted: 1, directing: 1, queued: 2, rendering: 2, rendered: 3, approved: 4};
const LABEL = {received: "Filtrul 1: aprobarea", judging: "Filtrul 1: aprobarea", accepted: "Filtrul 2: regizorul",
  directing: "Filtrul 2: regizorul", queued: "Trecut de regizor. Așteaptă filmarea", rendering: "Se filmează",
  rendered: "Clip gata. Așteaptă aprobarea artistului", approved: "Aprobat de artist", rejected: "Respins",
  review: "Filtrul 1 nu e sigur. Îl verifică un om"};
const BY = {filter1: "la filtrul 1", filter2: "de regizor", human: "de echipă"};
function label(c) { return c.status === "rejected" ? "Respins " + (BY[c.rejected_by] || "") : LABEL[c.status] || c.status; }
function steps(c) {
  const box = $("div", "steps"), at = STEP[c.status];
  for (let i = 0; i < 4; i++) { const s = $("span"); if (at != null) { if (i < at) s.className = "on"; else if (i === at) s.className = "now"; } box.append(s); }
  return box;
}
function clipBox(clip, controls) {
  const box = $("div", "vid"), v = $("video");
  v.src = clip.url; v.loop = true; v.muted = true; v.playsInline = true; v.autoplay = true; v.controls = !!controls;
  box.append(v, $("span", "ai", "Generat cu AI")); return box;
}
// Reface doar cardurile ale căror date s-au schimbat, ca un clip care rulează să nu o ia de la capăt.
function sync(root, items, build) {
  const seen = new Set();
  items.forEach((it, i) => {
    const sig = JSON.stringify(it); seen.add(it.id);
    let el = root.querySelector('[data-id="' + it.id + '"]');
    if (!el || el.dataset.sig !== sig) { const fresh = build(it); fresh.dataset.id = it.id; fresh.dataset.sig = sig; if (el) el.replaceWith(fresh); else root.append(fresh); el = fresh; }
    if (root.children[i] !== el) root.insertBefore(el, root.children[i] || null);
  });
  [...root.children].forEach((el) => { if (!seen.has(el.dataset.id)) el.remove(); });
}
"""


def _page(title: str, track_id: str, css: str, body: str, script: str) -> str:
    return (
        '<!doctype html><html lang="ro"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title)}</title><style>{_CSS}{css}</style></head><body>{body}"
        f"<script>{_JS.replace('__TRACK__', track_id)}{script}</script></body></html>"
    )


# ---------- Clipul singur, pentru ecranul misiunii ----------


def clip_page(url: str) -> str:
    """Doar clipul, pe fundal negru, fără derulare: îl ține un WebView de 9:16 în aplicație."""
    return (
        '<!doctype html><html lang="ro"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        "<title>Clip</title><style>"
        "html,body{margin:0;height:100%;background:#000;overflow:hidden}"
        "video{position:fixed;inset:0;width:100%;height:100%;object-fit:contain;background:#000}"
        "</style></head><body>"
        f'<video src="{html.escape(url)}" controls autoplay loop playsinline preload="auto"></video>'
        "</body></html>"
    )


# ---------- Telefonul fanului ----------

_COMMENT_BODY = """
<div class="wrap">
  <p class="dim" id="track"></p>
  <audio id="song" controls loop preload="none" style="display:none;width:100%;margin:8px 0"></audio>
  <p class="dim" id="credit" style="font-size:.8em"></p>
  <h1>Ce îți aduce aminte piesa asta?</h1>
  <p class="neon" id="mission" style="display:none"></p>
  <p class="dim">Scrie o amintire, un loc, o stare. Dacă trece de cele două filtre, devine un clip de câteva secunde, în lumea artistului.</p>
  <div class="card" id="form">
    <textarea id="text" maxlength="280" placeholder="De exemplu: o ascultam în ultimul autobuz, când mă întorceam de la ea"></textarea>
    <p id="authorRow"><input type="text" id="author" maxlength="40" placeholder="Numele tău (opțional)"></p>
    <button id="send">Trimite</button> <span class="dim" id="slots"></span>
    <p class="err" id="msg"></p>
  </div>
  <div id="mine"></div>
  <p class="dim" style="font-size:.8em">Clipurile sunt generate cu AI și apar doar după ce le aprobă artistul. Nu scrie nume de persoane sau date personale.</p>
</div>
"""

_COMMENT_JS = """
const ERR = {round_full: "Runda e plină. Uită-te la perete.", too_many_comments: "Prea multe comentarii într-un minut. Mai așteaptă puțin.",
  empty_text: "Scrie ceva întâi.", daily_comments_reached: "S-au strâns foarte multe comentarii azi. Încearcă mâine."};
const KEY = "kang_comments_" + TRACK;
// Deschisă din aplicație, pagina primește contul fanului: misiunea îi dă puncte, iar comentariile lui vechi se văd
// și pe alt telefon, dar numai ca pe perete. Ce e doar al autorului se ia cu dovada ținută pe telefonul de pe care a scris.
const USER = new URLSearchParams(location.search).get("user_id");
let ids = []; try { ids = JSON.parse(localStorage.getItem(KEY) || "[]").filter((x) => x && x.id && x.t); } catch (e) {}
const el = (id) => document.getElementById(id);
function card(c) {
  const box = $("div", "card");
  box.append($("p", c.text ? null : "dim", c.text ? "„" + c.text + "”" : "Comentariu scris de pe alt telefon"), steps(c), $("p", c.status === "rejected" ? "pink" : "neon", label(c)));
  if (c.mission_points != null) box.append($("p", "neon", "Misiune făcută: +" + c.mission_points + " puncte"));
  if (c.reason_ro) box.append($("p", "dim", c.reason_ro));
  if (c.support_ro) box.append($("p", null, c.support_ro));
  if (c.scene_ro) box.append($("p", "dim", "Scena: " + c.scene_ro));
  if (c.clip) box.append(clipBox(c.clip, true));
  return box;
}
async function refresh() {
  const t = await j("/api/tracks/" + TRACK);
  el("track").textContent = t.artist + " · " + t.title; player(t);
  el("slots").textContent = !t.round.open ? "Runda e plină." : t.round.max ? "Locuri în rundă: " + (t.round.max - t.round.used) + " din " + t.round.max : "";
  el("send").disabled = !t.round.open;
  if (USER) {
    const m = await j("/api/tracks/" + TRACK + "/mine?user_id=" + encodeURIComponent(USER));
    el("authorRow").style.display = "none"; el("mission").style.display = "";
    el("mission").textContent = m.mission.done ? "Misiunea e făcută. Poți scrie în continuare, fără alte puncte."
      : "Misiune: +" + m.mission.points + " puncte când comentariul tău trece de cele două filtre.";
    const own = (await Promise.all(ids.map((x) => j("/api/comments/" + x.id, {headers: {"X-Comment-Token": x.t}}).catch(() => null)))).filter(Boolean);
    const seen = new Set(own.map((c) => c.id));
    const all = own.concat(m.comments.filter((c) => !seen.has(c.id))).sort((a, b) => (a.created_at < b.created_at ? 1 : -1));
    sync(el("mine"), all, card); return;
  }
  const mine = (await Promise.all(ids.map((x) => j("/api/comments/" + x.id, {headers: {"X-Comment-Token": x.t}}).catch(() => null)))).filter(Boolean);
  sync(el("mine"), mine.reverse(), card);
}
el("send").onclick = async () => {
  el("msg").textContent = "";
  const text = el("text").value.trim();
  if (!text) { el("msg").textContent = ERR.empty_text; return; }
  el("send").disabled = true;
  try {
    const r = await j("/api/comments", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({track_id: TRACK, author: el("author").value, text, user_id: USER || null})});
    ids.push({id: r.id, t: r.token}); localStorage.setItem(KEY, JSON.stringify(ids.slice(-20))); el("text").value = "";
  } catch (e) { el("msg").textContent = ERR[e.code] || "Nu am putut trimite. Încearcă din nou."; }
  refresh().catch(() => {});
};
live(refresh);
"""


def comment_page(track_id: str) -> str:
    return _page("Comentariul tău devine clip", track_id, "", _COMMENT_BODY, _COMMENT_JS)


# ---------- Peretele ----------

_WALL_CSS = """
body{overflow:hidden}.top{display:flex;align-items:center;gap:28px;padding:22px 32px 8px}
.qr{background:#fff;border-radius:16px;padding:8px;width:190px;height:190px;flex:none}.qr svg{width:100%;height:100%;display:block}
.top h1{font-size:2.3em}.top .how{font-size:1.25em}
#grid{display:grid;grid-template-columns:repeat(var(--n),1fr);gap:16px;padding:14px 32px}
.slot{background:#17143A;border:1px solid #2B2760;border-radius:18px;padding:12px;aspect-ratio:9/16;max-height:calc(100vh - 300px);display:flex;flex-direction:column;overflow:hidden;margin:0 auto;width:100%}
.slot.free{align-items:center;justify-content:center;color:#3A3580;font-size:1.2em;border-style:dashed}
.slot.rej{opacity:.55}.slot .txt{font-size:1.05em;margin:.3em 0}.slot .vid{margin-top:auto}.slot video{max-height:100%}
.slot.has{padding:0;position:relative}.slot.has .vid{height:100%;margin:0}.slot.has video{height:100%;object-fit:cover;border-radius:18px}
.slot.has .cap{position:absolute;left:0;right:0;top:0;padding:10px 12px;background:linear-gradient(#000C,#0000);border-radius:18px 18px 0 0;font-size:.95em}
.foot{position:fixed;left:32px;right:32px;bottom:12px;display:flex;justify-content:space-between;font-size:.9em}
"""

_WALL_BODY = """
<div class="top">
  __QRBOX__
  <div>
    <p class="neon" id="track"></p>
    <h1>Comentariile fanilor devin clipuri</h1>
    <audio id="song" controls loop preload="none" style="display:none;width:420px;margin:6px 0"></audio>
    <p class="how">__HOW__ <span class="pink" id="slots"></span></p>
    <p class="dim">Drumul: filtrul 1 (merită un clip?) → filtrul 2 (regizorul, în direcția artistului) → filmare → aprobarea artistului</p>
  </div>
</div>
<div id="grid"></div>
<div class="foot dim"><span id="modes"></span><span id="credit"></span><span>Clipurile sunt generate cu AI. Apar doar după aprobarea artistului.</span></div>
"""

_WALL_JS = """
const el = (id) => document.getElementById(id);
function slot(c) {
  if (c.free) return $("div", "slot free", "loc liber");
  const box = $("div", "slot" + (c.status === "rejected" ? " rej" : "") + (c.clip ? " has" : ""));
  if (c.clip) {
    const cap = $("div", "cap"); cap.append($("div", null, "„" + c.text + "”"), $("div", "dim", c.author));
    box.append(clipBox(c.clip, false), cap); return box;
  }
  box.append($("div", "dim", c.author), steps(c), $("div", c.status === "rejected" ? "pink" : "neon", label(c)));
  if (c.text) box.append($("div", "txt", "„" + c.text + "”"));
  if (c.status === "rejected" && c.reason_ro) box.append($("div", "dim", c.reason_ro));
  if (c.scene_ro) box.append($("div", "dim", "Scena: " + c.scene_ro));
  return box;
}
async function refresh() {
  const w = await j("/api/tracks/" + TRACK + "/wall");
  el("track").textContent = w.track.artist + " · " + w.track.title + " · runda " + w.round.n; player(w.track);
  el("slots").textContent = (w.round.max ? Math.min(w.round.used, w.round.max) + " din " + w.round.max : w.round.used) + " comentarii în rundă.";
  el("modes").textContent = "Filtre: " + (w.modes.filters === "model" ? "Gemini" : "reguli simple, fără model") +
    " · Filmare: " + (w.modes.render === "omni" ? "Gemini Omni" : "clipuri urcate de mână");
  const live_ = w.comments.filter((c) => c.status !== "rejected"), rej = w.comments.filter((c) => c.status === "rejected").slice(-2);
  // peretele are un număr fix de locuri: întâi comentariile cu clip, apoi cele mai noi dintre celelalte
  const n = w.round.slots, clips = live_.filter((c) => c.clip), rest = live_.filter((c) => !c.clip);
  const k = Math.max(n - clips.length, 0), items = clips.slice(-n).concat(rest.slice(Math.max(rest.length - k, 0)));
  for (let i = items.length; i < n; i++) items.push({id: "free" + i, free: true});
  el("grid").style.setProperty("--n", items.length + rej.length);
  sync(el("grid"), items.concat(rej), slot);
}
live(refresh);
"""


def wall_page(track_id: str, qr_svg: str | None, url: str) -> str:
    if qr_svg:
        box = f'<div class="qr">{qr_svg}</div>'
        how = f"Scanează și scrie ce îți aduce aminte piesa ({html.escape(url)})."
    else:
        box, how = "", "Fiecare comentariu trece prin două filtre înainte să fie filmat."
    body = _WALL_BODY.replace("__QRBOX__", box).replace("__HOW__", how)
    return _page("Peretele de clipuri", track_id, _WALL_CSS, body, _WALL_JS)


# ---------- Artistul ----------

_ARTIST_CSS = """
.wrap{max-width:1100px}#list{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}
#list .card{margin:0}#list video{max-height:360px;width:auto;max-width:100%;margin:8px auto}
.row{display:grid;grid-template-columns:120px 1fr;gap:8px;align-items:center;margin:6px 0}label{color:#9A96C0;font-size:.9em}
textarea.prompt{min-height:130px;font-size:.85em}
"""

_ARTIST_BODY = """
<div class="wrap">
  <h1>Pagina artistului</h1>
  <p class="dim" id="track"></p>
  <p id="modes"></p>
  <p class="err" id="msg"></p>
  <button id="demo">Pune comentariile pregătite</button>
  <button class="sec" id="round">Rundă nouă (golește peretele)</button>
  <a class="neon" href="/wall" target="_blank">Deschide peretele</a>
  <div class="card">
    <h2>Direcția artistică (o citește regizorul)</h2>
    <div class="row"><label>Lumea</label><input type="text" id="d_world"></div>
    <div class="row"><label>Motive</label><input type="text" id="d_motifs"></div>
    <div class="row"><label>Cameră</label><input type="text" id="d_camera"></div>
    <div class="row"><label>Da</label><input type="text" id="d_do"></div>
    <div class="row"><label>Nu, niciodată</label><input type="text" id="d_dont"></div>
    <div class="row"><label>Paletă</label><input type="text" id="d_palette"></div>
    <div class="row"><label>De evitat (engleză)</label><input type="text" id="d_negative"></div>
    <p class="dim" style="font-size:.85em">Listele se scriu cu virgulă între elemente. Se aplică de la următorul comentariu.</p>
    <button id="d_save">Salvează direcția</button>
  </div>
  <div class="card">
    <h2>Moodboard-ul regizorului</h2>
    <p class="dim" style="font-size:.85em">Regizorul compară fiecare comentariu cu imaginile de aici și respinge ce nu intră în lumea lor. Aceleași imagini merg și la filmare, ca referință de stil. Cel mult <span id="mb_max">6</span>.</p>
    <div id="mb" style="display:flex;flex-wrap:wrap;gap:8px"></div>
    <input type="file" id="mb_file" accept="image/*" multiple style="display:none">
    <button class="sec" id="mb_add">Adaugă imagini</button>
  </div>
  <div id="list"></div>
</div>
"""

_ARTIST_JS = """
const KEY = decodeURIComponent(location.hash.slice(1));
const H = {"X-Admin-Key": KEY};
const el = (id) => document.getElementById(id);
const LISTS = ["motifs", "camera", "do", "dont", "palette"];
const ERR = {no_video_key: "Nu există cheie Google AI Studio pe server, deci nu pot filma. Poți urca un clip de mână.",
  daily_budget_reached: "S-a atins limita de filmări pe azi.", round_full: "Runda e plină.", not_mp4: "Fișierul nu e un mp4.",
  moodboard_full: "Moodboard-ul e plin. Șterge o imagine ca să pui alta.", not_image: "Fișierul nu e o imagine.",
  image_too_big: "Imaginea e prea mare (peste 12 MB).",
  needs_human_care: "Cazul ăsta e pentru un om, nu pentru un clip.", bad_admin_key: "Cheia echipei lipsește sau e greșită."};
let modes = {}, artistId = null, dirLoaded = false, mbSeen = null;
async function act(url, opt) {
  el("msg").textContent = "";
  try { await j(url, Object.assign({method: "POST", headers: H}, opt || {})); }
  catch (e) { el("msg").textContent = ERR[e.code] || (e.status === 403 ? ERR.bad_admin_key : "Nu a mers: " + e.message); }
  refresh().catch(() => {});
}
function btn(text, cls, fn) { const b = $("button", cls, text); b.onclick = fn; return b; }
function card(c) {
  const box = $("div", "card"), review = c.safety && c.safety.review;
  box.append($("div", "dim", c.author), $("p", null, "„" + c.text + "”"), steps(c), $("p", c.status === "rejected" ? "pink" : "neon", label(c)));
  const f1 = $("p", "dim"); f1.append($("span", "tag", "filtrul 1: " + ((c.safety && c.safety.by) === "model" ? "model" : "reguli")),
    document.createTextNode((c.reason_ro || "") + (c.score != null ? " (scor " + c.score + ")" : ""))); box.append(f1);
  if (c.director) { const f2 = $("p", "dim"); f2.append($("span", "tag", "regizor: " + ({model: "model", rules: "șablon", artist: "artist"}[c.director] || c.director)),
    document.createTextNode(c.director_reason || "")); box.append(f2); }
  if (c.match != null) box.append($("p", "dim", "Potrivire cu moodboard-ul" + (c.moodboard_refs ? " (" + c.moodboard_refs + " imagini)" : " (fără imagini, doar direcția scrisă)") + ": " + Math.round(c.match * 100) + "%. " + (c.moodboard_ro || "")));
  if (c.scene_ro) box.append($("p", null, "Scena: " + c.scene_ro));
  let prompt = null;
  if (c.prompt) { prompt = $("textarea", "prompt"); prompt.value = c.prompt; box.append(prompt);
    const copy = btn("Copiază promptul", "sec", () => { prompt.select(); const done = () => { copy.textContent = "Copiat"; };
      if (navigator.clipboard) navigator.clipboard.writeText(prompt.value).then(done, () => { document.execCommand("copy"); done(); }); else { document.execCommand("copy"); done(); } });
    box.append(copy); }
  if (c.job && c.job.status === "failed") box.append($("p", "err", "Filmarea nu a ieșit: " + c.job.error));
  if (c.job && c.job.status === "done" && c.job.seconds != null) box.append($("p", "dim", "Filmat în " + c.job.seconds + " s."));
  if (c.clip) { box.append(clipBox(c.clip, true)); const k = c.clip.check;
    if (!k || k.ok == null) box.append($("p", "dim", "Verificare automată: " + (k ? "nu a putut rula." : "se face acum sau nu a rulat încă.")));
    else if (k.ok) box.append($("p", "neon", "Verificare automată: nu am găsit anomalii." + (k.matches_scene === false ? " Scena pare totuși alta decât cea cerută." : "")));
    else { box.append($("p", "err", "Verificare automată: posibile anomalii. Uită-te la clip înainte să-l aprobi.")); k.issues_ro.forEach((t) => box.append($("p", "dim", "· " + t))); }
    box.append(btn("Verifică din nou", "sec", () => act("/api/admin/clips/" + c.clip.id + "/check"))); }
  const film = () => act("/api/admin/comments/" + c.id + "/render", {headers: Object.assign({"Content-Type": "application/json"}, H),
    body: JSON.stringify(prompt && prompt.value.trim() !== c.prompt ? {prompt: prompt.value.trim()} : {})});
  if (review) box.append($("p", "pink", "Caz pentru un om. Nu devine clip. Vorbiți cu omul, dacă se poate."));
  else if (c.status === "rejected") box.append(btn("Acceptă totuși", "sec", () => act("/api/admin/comments/" + c.id + "/accept")));
  else if (c.status === "review") box.append(btn("Acceptă, merge la regizor", null, () => act("/api/admin/comments/" + c.id + "/accept")));
  if (c.status === "rendered") box.append(btn("Aprobă clipul", null, () => act("/api/admin/clips/" + c.clip.id + "/approve")));
  if ((c.status === "rendered" || c.status === "approved") && c.clip) box.append(btn("Respinge clipul", "bad", () => act("/api/admin/clips/" + c.clip.id + "/reject")));
  if (["queued", "rendered", "approved"].includes(c.status)) {
    if (modes.render === "omni") box.append(btn(c.status === "queued" ? "Filmează (cam 0,50 USD)" : "Refă filmarea (cam 0,50 USD)", "sec", film));
    const file = $("input"); file.type = "file"; file.accept = "video/mp4"; file.style.display = "none";
    file.onchange = () => { if (!file.files[0]) return; const fd = new FormData(); fd.append("video", file.files[0]); act("/api/admin/comments/" + c.id + "/clip", {body: fd}); };
    box.append(file, btn("Urcă un clip de mână", "sec", () => file.click()));
  }
  if (!["rejected", "rendering"].includes(c.status)) box.append(btn("Respinge comentariul", "sec", () => act("/api/admin/comments/" + c.id + "/reject")));
  return box;
}
async function refresh() {
  if (!KEY) { el("msg").textContent = "Deschide pagina cu cheia echipei după #, ca la pagina echipei pentru hartă."; return; }
  let q;
  try { q = await j("/api/tracks/" + TRACK + "/queue", {headers: H}); }
  catch (e) { el("msg").textContent = e.status === 403 ? ERR.bad_admin_key : "Serverul nu răspunde."; throw e; }
  modes = q.modes; artistId = q.track.artist_id;
  el("track").textContent = q.track.artist + " · " + q.track.title + " · runda " + q.round.n + " · " + q.round.used + (q.round.max ? " din " + q.round.max + " locuri ocupate" : " comentarii");
  el("modes").textContent = "Filtre: " + (modes.filters === "model" ? "Gemini (" + modes.filters_model + ")" : "reguli simple, fără model (lipsește cheia)") +
    " · Filmare: " + (modes.render === "omni" ? "Gemini Omni (" + modes.render_model + "), " + modes.clip_seconds + " s, " + (modes.auto_render ? "pornește singură" : "pornită de mână") : "doar clipuri urcate de mână (lipsește cheia)") +
    " · Filmări azi: " + modes.renders_today + " din " + modes.daily_budget;
  if (!dirLoaded && q.direction) { dirLoaded = true; el("d_world").value = q.direction.world; el("d_negative").value = q.direction.negative;
    LISTS.forEach((k) => { el("d_" + k).value = q.direction[k].join(", "); }); }
  if (q.direction && mbSeen !== JSON.stringify(q.direction.moodboard)) { mbSeen = JSON.stringify(q.direction.moodboard); el("mb").replaceChildren(...q.direction.moodboard.map((m) => {
    const box = $("div"), img = $("img"), del = btn("Șterge", "sec", () => act("/api/admin/directions/" + artistId + "/moodboard/" + m.name, {method: "DELETE"}));
    img.src = m.url; img.style.cssText = "display:block;height:150px;border-radius:8px"; del.style.cssText = "font-size:.8em;margin-top:4px";
    box.append(img, del); return box; }));
    if (!q.direction.moodboard.length) el("mb").append($("p", "pink", "Nicio imagine încă: regizorul judecă doar după direcția scrisă.")); }
  sync(el("list"), q.comments.slice().reverse(), card);
}
el("demo").onclick = () => {
  const cost = modes.render === "omni" && modes.auto_render ? " Se pornesc până la 5 filmări, cam 2,50 USD în total." : "";
  if (confirm("Pun comentariile pregătite într-o rundă nouă?" + cost)) act("/api/admin/tracks/" + TRACK + "/demo");
};
el("round").onclick = () => { if (confirm("Începi o rundă nouă? Peretele se golește.")) act("/api/admin/tracks/" + TRACK + "/round"); };
el("mb_add").onclick = () => el("mb_file").click();
el("mb_file").onchange = async () => {
  for (const f of el("mb_file").files) { const fd = new FormData(); fd.append("image", f); await act("/api/admin/directions/" + artistId + "/moodboard", {body: fd}); }
  el("mb_file").value = "";
};
el("d_save").onclick = () => {
  const body = {world: el("d_world").value, negative: el("d_negative").value};
  LISTS.forEach((k) => { body[k] = el("d_" + k).value.split(",").map((s) => s.trim()).filter(Boolean); });
  act("/api/admin/directions/" + artistId, {method: "PUT", headers: Object.assign({"Content-Type": "application/json"}, H), body: JSON.stringify(body)});
};
live(refresh);
"""


def artist_page(track_id: str) -> str:
    return _page("Pagina artistului", track_id, _ARTIST_CSS, _ARTIST_BODY, _ARTIST_JS)
