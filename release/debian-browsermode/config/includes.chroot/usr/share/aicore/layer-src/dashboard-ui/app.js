"use strict";
let S = null, T = null, activeTab = "overview", sopNest = "Repair", fileGroup = "all";
const tabScroll = {};
let askTier = "auto", askLog = [], askDraft = "", searchDraft = "",
    askBusy = false, askSeat = null, askResults = [];
let semDraft = "", semResults = null, semBusy = false, semNote = "";
let oneDraft = "", oneData = null, oneBusy = false;
let changesList = null, editState = null, seatPrep = null,
    changesMsg = "";
let actData = null, actMsg = "", actBusy = false;
let ctlData = null, ctlMsg = "", ctlBusy = false, ctlPrepared = [];
let perData = null, perMsg = "", perBusy = false;
let gateData = null, gateMsg = "", gateBusy = false, gateEditId = null;
let apiData = null, apiMsg = "", apiBusy = false, apiKeyDraft = "";
let setupData = null, setupMsg = "";
let testlinkBusy = false, testlinkMsg = "";
let planData = null, planMsg = "", planBusy = false;
/* Expansion surface state (browsermode6, D7 + the
   2026-12-10 expansion spec): every capability tab carries
   its own add/adjust controls; this is their shared state. */
let EXP = null, expMsg = "", expBusy = false;
let localData = null, localMsg = "", localBusy = false;

const TABS = [
  ["overview", "Overview"], ["pipes", "Pipes & Loops"], ["router", "Router"],
  ["seats", "Seats & Brain"], ["deltas", "Deltas"], ["files", "Files"],
  ["frigate", "Frigate"], ["home", "Home / HA"], ["tiers", "Tiers & Organs"],
  ["usage", "Usage"], ["build", "Build"], ["gate", "Phase 7 Gate"], ["sops", "SOPs"], ["rules", "Rules"],
  ["actions", "Actions"], ["control", "Control"], ["setup", "Setup"], ["planner", "Planner"], ["api", "API"], ["personalize", "Personalize"], ["ask", "Ask"], ["explainer", "Explainer"],
  ["changes", "Changes"]
];

function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
function dot(up) { return '<span class="dot ' + (up ? "up" : "down") + '"></span>'; }
function badge(txt, hot) { return '<span class="badge' + (hot ? " hot" : "") + '">' + esc(txt) + "</span>"; }
function card(title, body, badgeHtml) {
  return '<div class="card"><h4>' + esc(title) + "</h4>" + (badgeHtml || "") + body + "</div>";
}
function srcLine(txt) { return '<div class="src">Source: ' + esc(txt) + "</div>"; }

function md(txt) {
  if (!txt) return "<p class='kv'>No content.</p>";
  const lines = String(txt).split("\n");
  let html = "", inList = false, inTable = false, para = [];
  function flushPara() {
    if (para.length) { html += "<p>" + inline(para.join(" ")) + "</p>"; para = []; }
  }
  function inline(s) {
    return esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
      .replace(/`([^`]+)`/g, "<code>$1</code>");
  }
  for (const raw of lines) {
    const line = raw.replace(/\s+$/, "");
    if (/^\|.*\|$/.test(line.trim()) && !/^\|[\s:|-]+\|$/.test(line.trim())) {
      flushPara();
      if (!inTable) { html += "<table>"; inTable = true; }
      const cells = line.trim().slice(1, -1).split("|").map(c => "<td>" + inline(c.trim()) + "</td>").join("");
      html += "<tr>" + cells + "</tr>";
      continue;
    }
    if (inTable && !/^\|/.test(line.trim())) { html += "</table>"; inTable = false; }
    const h = line.match(/^(#{1,4})\s+(.*)$/);
    if (h) { flushPara(); if (inList) { html += "</ul>"; inList = false; }
      html += "<h" + (h[1].length + 1) + ">" + inline(h[2]) + "</h" + (h[1].length + 1) + ">"; continue; }
    if (/^\s*[-*]\s+/.test(line)) {
      flushPara(); if (!inList) { html += "<ul>"; inList = true; }
      html += "<li>" + inline(line.replace(/^\s*[-*]\s+/, "")) + "</li>"; continue;
    }
    if (!line.trim()) { flushPara(); if (inList) { html += "</ul>"; inList = false; } continue; }
    para.push(line.trim());
  }
  flushPara();
  if (inList) html += "</ul>";
  if (inTable) html += "</table>";
  return html;
}

function details(title, bodyHtml, open) {
  return "<details" + (open ? " open" : "") + "><summary>" + esc(title) +
    "</summary><div class='docbody'>" + bodyHtml + "</div></details>";
}

/* ---------------- Overview ---------------- */
function vOverview() {
  const h = S.host || {}, seats = T.seats || [];
  const d = T.deltas || {};
  let html = "<h2>Overview</h2>" + srcLine("this machine's own status.json + tabs.json (the in-image collector)");
  if (T.held && T.held.kitchen_gate) {
    html += '<div class="alert"><h4>Kitchen speaker gate is IN FORCE</h4><p>' +
      "A speaker gate reported by this node's configured integrations is standing. " +
      "See the Rules tab for the records behind it.</p></div>";
  }
  html += '<div class="grid">';
  html += card("Seats on this node",
    seats.length ? seats.map(s =>
      dot(s.live) + "<b>" + esc(s.name) + "</b> <span class='kv'>:" + esc(s.port) +
      (s.live ? " — answering" : " — not answering") + "</span>").join("<br>") +
      "<p class='kv'>This node's deep tier is its frontier route (the API tab) when a key is set; without one, both budgets are this machine's seated model — named from the seat records (the pull rewrites them), never as a bigger brain.</p>"
    : "<p class='kv'>The seat roster has not been collected yet.</p>");
  const fc = (d.by_class_recent || {});
  html += card("Memory — deltas → relevance (growth)",
    "<p>Failures on record: <b>" + esc(d.failures_total != null ? d.failures_total : "?") +
    "</b></p><p class='kv'>Recent classes — Function: <b>" + esc(fc.Function || 0) +
    "</b> · Relevance: <b>" + esc(fc.Relevance || 0) + "</b> · Ambient: <b>" + esc(fc.Ambient || 0) +
    "</b></p><p class='kv'>Uncovered asks logged: <b>" + esc(d.uncovered_total != null ? d.uncovered_total : "?") +
    "</b> — the Deltas tab is the upgrade list.</p>" +
    (S.memory_domain ? "<p class='kv'>Delta stream: <b>" + esc(S.memory_domain.deltas_total) +
      "</b> records · transcripts: <b>" + esc(S.memory_domain.transcripts) +
      "</b> · adjustments ledgered: <b>" + esc(S.memory_domain.adjustments_ledgered) +
      "</b> · .cpp launch receipts: <b>" + esc(S.memory_domain.cpp_launch_receipts) +
      "</b> · index entries: <b>" + esc(S.memory_domain.index_entries) + "</b></p>" : ""));
  const fr = S.frigate;
  html += card("Frigate (cameras)",
    fr ? "<p><b>" + esc(fr.cameras != null ? fr.cameras : "?") + " cameras</b> enrolled · version " +
      esc(fr.version || "?") + "</p><p class='kv'>" + esc(fr.source || "") + "</p>"
    : "<p class='kv'>Frigate is installed on this node; it is not answering yet (first start loads its image).</p>");
  const ha = S.ha;
  html += card("Home Assistant",
    ha ? "<p><b>answering on this node</b></p><p class='kv'>" + esc(ha.source || "") +
      " — entity detail lands after the owner's HA onboarding (Home tab).</p>"
    : "<p class='kv'>Home Assistant is installed on this node; it is not answering yet (first run takes a minute).</p>");
  const sec = S.security || {};
  html += card("Security — Frigate · tailnet · keys",
    "<p class='kv'>Frigate: <b>" + (sec.frigate_answering ? "answering, " + esc(sec.frigate_cameras != null ? sec.frigate_cameras : "?") + " cameras" : "not answering yet") +
    "</b><br>Tailnet: <b>" + esc(sec.tailscale_state || "?") + "</b> (tailscaled " + esc(sec.tailscale_unit || "?") +
    ")<br>SSH door: <b>" + (sec.ssh_key_only ? "key-only" : "drop-in not found") + "</b> · owner key on this machine: <b>" +
    (sec.ssh_authorized_keys ? "yes" : "no") + "</b><br>Frontier API key: <b>" +
    (sec.api_key_present ? "set (stored 0600, never served)" : "not set — the API tab is its home") + "</b></p>");
  html += card("This PC",
    "<p class='kv'>Load: <b>" + esc((h.loadavg || []).join(", ")) + "</b><br>RAM used: <b>" +
    esc(h.mem_used_pct != null ? h.mem_used_pct + "%" : "?") + "</b><br>Uptime: <b>" +
    esc(h.uptime_s ? Math.floor(h.uptime_s / 3600) + "h" : "?") + "</b></p>");
  const heldAge = T.held ? T.held.age_s : null;
  html += card("Held logic (the hold layer)",
    "<p class='kv'>Compiled <b>" + (heldAge == null ? "?" : heldAge + "s ago") +
    "</b> · sections: <b>" + Object.keys((T.held || {}).sections || {}).length +
    "</b></p><p class='kv'>Basis: <b>" + esc((T.usage || {}).basis_deltas != null ? T.usage.basis_deltas : "?") +
    " deltas</b> folded.</p>");
  html += "</div>";
  const R = T.reality || {};
  if (R.compiled_at) {
    const ageOf = iso => iso ? Math.max(0, Math.floor(Date.now() / 1000 - Date.parse(iso) / 1000)) : null;
    const ageBadge = iso => { const a = ageOf(iso); if (a == null) return ""; return a > 600 ? " " + badge("STALE " + a + "s", true) : " <span class='kv'>(" + a + "s old)</span>"; };
    const ds = R.deep_seat || {}, qs = R.quick_seat || {}, gw = R.gateway || {};
    let rows = "";
    rows += "<p class='kv'>Deep seat :11434: <b>" + esc(ds.name || "?") + "</b> — " + esc(ds.model_file ? ds.model_file.split("/").pop() : "?") + " · " + (ds.answering ? "answering" : "NOT ANSWERING") + ageBadge(ds.as_of) + "<br>";
    rows += "Quick tier :8091: <b>" + esc(qs.name || "?") + "</b> — " + esc(qs.model_file ? qs.model_file.split("/").pop() : "?") + " · " + (qs.answering ? "answering" : "NOT ANSWERING") + ageBadge(qs.as_of) + "<br>";
    rows += "Hermes gateway: <b>" + esc(gw.active || "?") + "</b> (MainPID " + esc(gw.main_pid || "?") + ")" + ageBadge(gw.as_of) + "</p>";
    rows += "<p class='kv'>Caps: " + (R.caps || []).map(c => esc(c.file) + " <b>" + esc(c.chars != null ? c.chars : "?") + "/" + esc(c.cap) + "</b> (headroom " + esc(c.headroom != null ? c.headroom : "?") + ")").join(" · ") + "</p>";
    const cam = R.cams || {};
    rows += "<p class='kv'>Cameras (probe as of " + esc(cam.as_of || "?") + ")" + ageBadge(cam.as_of) + ":<br>" + (cam.lines || []).map(l => esc(l)).join("<br>") + "</p>";
    const mir = R.mirrors || {};
    rows += "<p class='kv'>Mirrors: " + Object.entries(mir).map(([k, v]) => esc(k) + " " + (v.reachable ? "age <b>" + esc(v.age_s != null ? v.age_s + "s" : "?") + "</b>" : "<b>UNREACHABLE</b>")).join(" · ") + "<br>";
    rows += "Semantic index last cycle: <b>" + esc((R.semindex || {}).updated_at || "?") + "</b> (" + esc((R.semindex || {}).records_total != null ? (R.semindex || {}).records_total : "?") + " records) · LifeOS last export: <b>" + esc((R.lifeos || {}).last_export || "?") + "</b> · This collect: <b>" + esc((R.dashboard || {}).collect_at || "?") + "</b></p>";
    const drift = R.drift || [];
    rows += drift.length ? "<p class='kv'><b>Drift vs surfaces:</b> " + drift.map(x => esc(x.surface) + " states '" + esc(x.stated) + "'").join("; ") + "</p>" : "<p class='kv'>Drift vs surfaces: <b>none</b> — every stating surface agrees with the record.</p>";
    html += "<h3>System reality — as of " + esc(R.compiled_at) + "</h3><div class='grid'>" +
      card("System reality (live-compiled)", rows, R.age_s != null && R.age_s > 600 ? badge("STALE", true) : badge("fresh")) + "</div>";
  }
  html += "<h3>Roam, witnesses, basement trigger</h3><div class='grid'>";
  const roam = S.roam || {};
  html += card("Roam (cam patrol)",
    "<p class='kv'>Current cam: <b>" + esc(roam.current_cam || "?") + "</b><br>Mode: <b>" +
    esc(roam.mode || "?") + "</b><br>Source: <b>" + esc(roam.source || "?") + "</b></p>");
  html += card("Containers (by witness)",
    Object.entries(S.docker || {}).map(([k, v]) => "<p class='kv'>" + esc(k) + ": <b>" +
      esc(v) + "</b></p>").join("") || "<p class='kv'>No witness data.</p>");
  const kb = S.kb_trigger || {};
  html += card("Basement keyboard trigger",
    "<p>" + dot(kb.state === "armed") + esc(kb.state || "?") + "</p>" +
    (kb.event_id ? "<p class='kv'>Event: <b>" + esc(kb.event_id) + "</b></p>" : ""));
  html += "</div><h3>Services</h3><div class='grid'>";
  for (const [name, st] of Object.entries(S.services || {})) {
    html += card(name, dot(st === "active") + esc(st));
  }
  html += "</div>";
  if ((S.notes || []).length) {
    html += "<h3>Collector notes</h3><p class='kv'>" + S.notes.map(esc).join("<br>") + "</p>";
  }
  return html;
}

/* ---------------- Pipes & Loops ---------------- */
function fileCard(c) {
  let b = "";
  if (c.door) b += "<p class='kv'>Runs on: <b>" + esc(c.door) + "</b></p>";
  b += "<p>" + esc(c.function) + "</p>";
  b += "<p class='kv'>Modify / fix: <b>" + esc(c.fix) + "</b></p>";
  if (c.sop) {
    b += details("SOP, inline — " + c.sop.title + " (" + c.sop.join + ")",
      "<p class='kv'>" + esc(c.sop.path) + " · full text on the SOPs tab</p><pre class='doc'>" +
      esc(c.sop.excerpt) + "</pre>");
  }
  b += "<p class='kv'>" + esc(c.path) + (c.bytes ? " · " + Math.round(c.bytes / 1024) + " KB" : "") + "</p>";
  b += '<p><button type="button" class="askbtn" data-edit-note="' + esc(c.path) + '">Edit modify / fix note</button></p>';
  return card(c.name, b);
}
function vPipes() {
  const cards = (T.files || {}).cards || [];
  const loops = cards.filter(c => c.group.indexOf("loops/") > -1);
  const organs = cards.filter(c => c.group.indexOf("sensor-ego") > -1);
  let html = "<h2>Pipes & Loops</h2>" + srcLine("this image's payload registry — the modules that ride in this OS, each carded from its own docstring");
  if (editState && editState.tab === "pipes") html += editPanel();
  html += "<h3>The loops — pipes behind the doors (" + loops.length + ")</h3><div class='grid'>" +
    loops.map(fileCard).join("") + "</div>";
  html += "<h3>Sensor Ego organs (" + organs.length + ")</h3><div class='grid'>" +
    organs.map(fileCard).join("") + "</div>";
  return html;
}

/* ---------------- Router ---------------- */
function tallyTable(by, title) {
  const rows = Object.entries(by || {}).sort((a, b) => b[1] - a[1])
    .map(([k, v]) => "<tr><td>" + esc(k) + "</td><td>" + esc(v) + "</td></tr>").join("");
  return "<h3>" + esc(title) + "</h3><table><tr><th>Class</th><th>Count</th></tr>" + rows + "</table>";
}
function vRouter() {
  const r = T.router || {};
  let html = "<h2>Router</h2>" + srcLine("state/router_use.jsonl (live tallies) + router-coverage-map-20261202.md (coverage snapshot)");
  if (r.coverage) html += '<div class="card"><h4>Coverage map</h4><p>' + esc(r.coverage) + "</p></div>";
  html += "<p>Routed asks on record: <b>" + esc(r.total != null ? r.total : "?") + "</b></p>";
  html += '<div class="grid"><div>' + tallyTable(r.by_class, "By phrase class") +
    "</div><div>" + tallyTable(r.by_route, "By route") + "</div></div>";
  if (r.miss_table) {
    html += "<h3>Near-miss table</h3><p class='kv'>Near-misses are tallied for the owner's red pen — they never change routing by themselves.</p><pre class='doc'>" +
      esc(JSON.stringify(r.miss_table, null, 1)).slice(0, 4000) + "</pre>";
  }
  html += "<p class='kv'>Asks that fell through every pipe live on the Deltas tab (uncovered asks).</p>";
  const rt = T.routes || {};
  if ((rt.classes || []).length) {
    html += "<h3>Route classes — what you can say, what it does, which door</h3>" +
      "<p class='kv'>The deterministic layer, class by class (" + esc(rt.class_count) +
      " distinct classes parsed from the coverage map's inventory tables — the map's own arithmetic counts 72 classes/kinds). Live uses are counted from router_use.jsonl. " +
      "Every class in the inventory exists — status COVERED; the open combinations below are " +
      "phrasings the map found no route for yet.</p>";
    let cur = "";
    for (const c of rt.classes) {
      if (c.section !== cur) {
        if (cur) html += "</table>";
        cur = c.section;
        html += "<h4>" + esc(cur) + "</h4><table><tr><th>Class</th><th>Example shapes</th><th>Backing pipe</th><th>Doors</th><th>Kind</th><th>Live uses</th></tr>";
      }
      html += "<tr><td><b>" + esc(c.class) + "</b></td><td class='kv'>" + esc(c.examples) +
        "</td><td class='kv'>" + esc(c.pipe) + "</td><td>" + esc(c.doors) + "</td><td>" +
        esc(c.wcro) + "</td><td>" + (c.live ? esc(c.live) : "—") + "</td></tr>";
    }
    if (cur) html += "</table>";
  }
  if ((rt.gaps || []).length) {
    html += "<h3>Open combinations — partial and gap</h3>" +
      "<p class='kv'>" + esc(rt.combos_covered || 0) + " combinations covered; " +
      esc(rt.combos_open || 0) + " open. A gap is a named, logged absence — the ask soft-fails " +
      "honestly and lands in uncovered_asks until a pipe is built for it.</p>" +
      "<table><tr><th>Ask</th><th>Status</th><th>Why</th></tr>" +
      rt.gaps.map(g => "<tr><td class='kv'>" + esc(g.ask) + "</td><td>" +
        badge(g.status, g.status === "GAP") + "</td><td class='kv'>" + esc(g.note) +
        "</td></tr>").join("") + "</table>";
  }
  return html;
}

/* ---------------- Seats & Brain ---------------- */
function vSeats() {
  const seats = T.seats || [], held = T.held || {};
  let html = "<h2>Seats & Brain</h2>" + srcLine("the always-seat service on this machine + its live /health probe");
  html += "<table><tr><th>#</th><th>Seat</th><th>Port</th><th>Role</th><th>Model file</th><th>State</th></tr>";
  for (const s of seats) {
    html += "<tr><td>" + s.idx + "</td><td><b>" + esc(s.name) + "</b>" +
      (s.pinned ? " " + badge("pinned — history") : "") + "</td><td>" + esc(s.port) +
      "</td><td>" + esc(s.role || "") + "</td><td class='kv'>" + esc(s.model) +
      "</td><td>" + (s.live === null ? '<span class="dot warn"></span>pinned — not the live seat'
        : dot(s.live) + (s.live ? "live" : "not answering")) + "</td></tr>";
  }
  html += "</table>";
  const pct = held.soul_chars ? Math.round(100 * held.soul_chars / held.soul_limit) : null;
  html += '<div class="grid">' + card("Hermes brain",
    "<p class='kv'>Session store (state.db): <b>" + esc(held.hermes_db_mb != null ? held.hermes_db_mb + " MB" : "?") +
    "</b></p><p class='kv'>SOUL.md: <b>" + esc(held.soul_chars != null ? held.soul_chars : "?") + " / " +
    esc(held.soul_limit) + " chars</b></p>" +
    (pct != null ? '<div class="bar"><i style="width:' + pct + '%"></i></div><p class="kv">' +
      pct + "% of the soul limit — a new core line needs an offload trade.</p>" : "")) + "</div>";
  html += "<h3>Held logic — the records AI Core answers from</h3>";
  html += "<p class='kv'>Compiled " + (held.age_s == null ? "?" : held.age_s + "s ago") +
    " · refreshed every 5 minutes by held-logic.timer.</p>";
  for (const [k, v] of Object.entries(held.sections || {})) {
    html += details("Section: " + k, "<pre class='doc'>" + esc(v) + "</pre>");
  }
  html += "<h3>Seat swap — prepare here, apply on the Actions tab (Phase 5)</h3>";
  html += "<p class='kv'>Preparing a swap snapshots seats.json and records the intent on the Changes tab. It does NOT change the running seat. Applying happens on the Actions tab, through conduit_control's own path (edit seats.json, restart only that seat, verify health + model + a real completion, auto-revert on failure). The production deep seat (idx 8) stays prepare-only in Phase 5.</p>";
  for (const s of seats) {
    if (s.pinned) continue;
    html += '<p><button type="button" class="askbtn" data-seat-prep="' + s.idx + '" data-seat-name="' + esc(s.name) + '">Prepare swap: ' + esc(s.name) + "</button></p>";
  }
  if (seatPrep) {
    html += '<div class="editbox"><h4 style="margin-top:0">Prepare swap — ' + esc(seatPrep.name) + '</h4>' +
      '<div class="askrow"><input type="text" id="seatModel" placeholder="Path to the new model file (.gguf)" value="' + esc(seatPrep.model || "") + '">' +
      '<button type="button" data-seat-go>Prepare (does not apply)</button>' +
      '<button type="button" class="askbtn" data-seat-cancel>Cancel</button></div>' +
      (seatPrep.msg ? '<p style="color:var(--amber)">' + esc(seatPrep.msg) + "</p>" : "") + "</div>";
  }
  return html;
}

/* ---------------- Deltas ---------------- */
function vDataops() {
  const o = T.dataops || {};
  let html = "<h3>Data ops — is the memory alive</h3>" +
    "<p class='kv'>The four memory systems, read live. No asking anyone: if a figure here goes stale, that system is the one to look at.</p><div class='grid'>";
  const si = o.semindex, st = o.stores || {};
  html += card("Semantic index",
    si ? "<p class='kv'>Records: <b>" + esc(si.records_total) + "</b> (" +
      Object.entries(si.per_source || {}).map(([k, v]) => esc(k) + " " + esc(v)).join(" · ") +
      ")</p><p class='kv'>Last update cycle: <b>" + esc(si.updated_at || "?") + "</b> · cycle took " +
      esc(si.last_cycle_s != null ? si.last_cycle_s + "s" : "?") + " · store " +
      esc(si.store_bytes ? Math.round(si.store_bytes / 1048576) + " MB" : "?") +
      "</p><p class='kv'>Redundant copy synced: <b>" + (si.redundant_synced ? "yes" : "NO") +
      "</b> · primary store as of " + esc((st.primary || {}).mtime || "?") +
      " · redundant as of " + esc((st.redundant || {}).mtime || "?") + "</p>"
      : "<p class='kv'>The index stats did not answer this cycle.</p>");
  const b = o.basis || {};
  html += card("Basis (the folded deltas)",
    "<p class='kv'>Deltas folded: <b>" + esc(b.count != null ? b.count : "?") +
    "</b></p><p class='kv'>Last fold landed: <b>" + esc(b.last_fold || "?") +
    "</b></p><p class='kv'>Index watermark: " + esc(b.index_watermark_lines != null ? b.index_watermark_lines + " lines" : "?") + "</p>");
  const f = o.failures24 || {}, fc = f.by_class || {};
  html += card("Failure ledger — last 24h, classified",
    "<p class='kv'>Entries: <b>" + esc(f.total != null ? f.total : "?") + "</b> · Ambient: <b>" +
    esc(fc.ambient || 0) + "</b> (gates dropping TV/echo noise, as designed) · Drills: <b>" +
    esc(fc.drill || 0) + "</b> · Important: <b>" + esc(fc.important || 0) + "</b></p>" +
    ((f.important_last || []).length ?
      f.important_last.map(r => "<p class='kv'>" + esc(r.ts) + " · <b>" + esc(r.where) + "</b>" +
        (r.cam ? " · " + esc(r.cam) : "") + " — " + esc(r.detail) + "</p>").join("") :
      "<p class='kv'>Nothing important in the last 24h.</p>") +
    "<p class='kv'>As of " + esc(f.as_of || "?") + " · the classification is the ledger check's own rules, as code.</p>");
  const li = o.lifeos || {};
  html += card("LifeOS (the portable corpus)",
    "<p class='kv'>Tree: <b>" + esc(li.tree_md_files != null ? li.tree_md_files + " files" : "?") +
    "</b> · Cortex-searchable records: <b>" + esc(li.cortex_records != null ? li.cortex_records : "?") +
    "</b> (" + esc(li.cortex_mode || "?") + ")</p>" +
    (li.last_commit ? "<p class='kv'>Last export/commit: <b>" + esc(li.last_commit.ts) +
      "</b> · " + esc(li.last_commit.hash) + "</p><p class='kv'>" + esc(li.last_commit.subject) + "</p>" : "") +
    "<p class='kv'>Pulse: <b>" + esc(li.pulse || "?") + "</b> — off by design.</p>");
  html += "</div>";
  return html;
}

function vDeltas() {
  const d = T.deltas || {};
  let html = "<h2>Deltas — the upgrade list</h2>" +
    srcLine("sensor-ego-v3/state/failures.jsonl + uncovered_asks.jsonl");
  html += vDataops();
  html += "<p>Every failure lands here as a delta. The log <b>is</b> the upgrade backlog, " +
    "classified against the joy gradient: <b>Function</b> (the house stops working) first, " +
    "<b>Relevance</b> (AI Core answers worse) next, <b>Ambient</b> (noise the gates already catch) last. " +
    "Routine fixes are worked silently; the owner hears about one only when its class says it matters.</p>";
  html += '<div class="grid">' +
    card("Failures on record", "<p style='font-size:30px;margin:4px 0'><b>" +
      esc(d.failures_total != null ? d.failures_total : "?") + "</b></p>") +
    card("Uncovered asks", "<p style='font-size:30px;margin:4px 0'><b>" +
      esc(d.uncovered_total != null ? d.uncovered_total : "?") +
      "</b></p><p class='kv'>Real asks no pipe covers yet — the floor build's long tail.</p>") +
    "</div>";
  html += "<h3>By source (recent window)</h3><table><tr><th>Where</th><th>Count</th></tr>" +
    Object.entries(d.by_where || {}).sort((a, b) => b[1] - a[1])
      .map(([k, v]) => "<tr><td>" + esc(k) + "</td><td>" + esc(v) + "</td></tr>").join("") + "</table>";
  html += "<h3>Latest failures</h3><table><tr><th>When</th><th>Where</th><th>Joy class</th><th>Detail</th></tr>" +
    (d.last || []).map(r => "<tr><td class='kv'>" + esc(r.ts) + "</td><td>" + esc(r.where) +
      (r.cam ? " · " + esc(r.cam) : "") + "</td><td>" + badge(r.joy, r.joy === "Function") +
      "</td><td class='kv'>" + esc(r.detail) + "</td></tr>").join("") + "</table>";
  html += "<h3>Uncovered asks (verbatim)</h3><table><tr><th>When</th><th>Door</th><th>Ask</th></tr>" +
    (d.uncovered_last || []).map(r => "<tr><td class='kv'>" + esc(r.ts) + "</td><td>" +
      esc(r.door || "") + "</td><td>" + esc(r.text) + "</td></tr>").join("") + "</table>";
  return html;
}

/* ---------------- Files ---------------- */
function vFiles() {
  const cards = (T.files || {}).cards || [];
  const groups = ["all"];
  for (const c of cards) { if (!groups.includes(c.group)) groups.push(c.group); }
  let html = "<h2>Files</h2>" + srcLine("registry.json — every card: meaning, function, how to modify or fix");
  if (editState && editState.tab === "files") html += editPanel();
  html += '<div class="chips">' + groups.map(g =>
    '<button type="button" data-fg="' + esc(g) + '"' + (fileGroup === g ? ' class="on"' : "") + ">" +
    esc(g === "all" ? "All (" + cards.length + ")" : g) + "</button>").join("") + "</div>";
  const show = fileGroup === "all" ? cards : cards.filter(c => c.group === fileGroup);
  const byGroup = {};
  for (const c of show) { (byGroup[c.group] = byGroup[c.group] || []).push(c); }
  for (const [g, cs] of Object.entries(byGroup)) {
    html += "<h3>" + esc(g) + "</h3><div class='grid'>" + cs.map(fileCard).join("") + "</div>";
  }
  return html;
}

/* ---------------- Frigate ---------------- */
function vFrigate() {
  const f = T.frigate_db || {}, live = S.frigate || {};
  expandLoad();
  let html = "<h2>Frigate — this node's own camera recorder</h2>" +
    srcLine("Frigate ships installed and active on this node (dashboard-expansion spec); the collector probes its local API. Cameras enroll from this tab.");
  /* Browsermode6: Frigate is ON the node — the door is this
     host's :8971 whenever the local service answers. The
     enrollment form below is the tab's own add path; an
     external Frigate can additionally be watched from here. */
  const answering = !!(live && live.answering);
  if (answering) {
    const local = (live.source || "").startsWith("local");
    const furl = local ? ("https://" + location.hostname + ":8971") : live.url;
    html += '<a class="biglink" href="' + furl + '" target="_blank" rel="noopener">Open the full Frigate interface</a>';
    html += "<p class='kv'>" + esc(live.source || "") + " · version <b>" +
      esc(live.version || "?") + "</b> · cameras: <b>" +
      esc((live.camera_names || []).join(", ") || "none enrolled yet") + "</b></p>";
    if (local && (live.camera_names || []).length) {
      html += "<p class='kv'>Latest frames: " + live.camera_names.map(c =>
        '<a href="http://' + location.hostname + ":5000/api/" + esc(c) +
        '/latest.jpg" target="_blank" rel="noopener">' + esc(c) + "</a>").join(" · ") + "</p>";
    }
  } else {
    html += card("Frigate is not answering yet",
      "<p class='kv'>Frigate is installed on this node and its service is enabled; the first start loads its container image (a minute or two). If it stays silent, restart it here — and enrolling a camera below also restarts it with the new camera in its config.</p>" +
      "<p><button type='button' class='askbtn' data-local-restart='aicore-frigate.service'>Restart Frigate</button></p>" +
      (localMsg ? "<p class='kv'><b>" + esc(localMsg) + "</b></p>" : ""),
      badge("installed, starting"));
  }
  html += expMsgHTML() + "<div class='grid'>" +
    card("Enroll a camera in this node's Frigate",
      "<p class='kv'>A /dev/videoN device on this machine, or an rtsp/http stream URL. The config is regenerated from the node's own state and Frigate restarts with the camera live.</p>" +
      "<p><input id='fgCamName' size='16' placeholder='name, e.g. porch'> " +
      "<input id='fgCamPath' size='30' placeholder='/dev/video0 or rtsp://…'></p>" +
      "<p><button type='button' class='askbtn' data-frigate-enroll>Enroll camera</button></p>" +
      ((EXP && EXP.frigate_cameras && EXP.frigate_cameras.length)
        ? "<p class='kv'>Enrolled: " + EXP.frigate_cameras.map(c =>
            "<b>" + esc(c.name) + "</b> (" + esc(c.kind) + ": " + esc(c.path) + ")").join(", ") + "</p>"
        : "<p class='kv'>No cameras enrolled yet — cameras the install found enroll automatically at first boot.</p>")) +
    card("Watch an external Frigate too (optional)",
      "<p class='kv'>Another Frigate on your network (a bigger recorder, say). This node's own Frigate keeps running either way; the external door is used when the local one is silent.</p>" +
      "<p><input id='fgExtUrl' size='30' placeholder='https://recorder.local:8971'></p>" +
      "<p><button type='button' class='askbtn' data-exp-frigate-ext>Set external door</button> " +
      "<button type='button' class='askbtn' data-exp-frigate-clear>Clear</button></p>" +
      ((EXP && EXP.frigate_external && EXP.frigate_external.url)
        ? "<p class='kv'>External door now: <b>" + esc(EXP.frigate_external.url) + "</b></p>" : "")) +
    "</div>";
  html += '<div class="grid">' +
    card("Event records", "<p style='font-size:30px;margin:4px 0'><b>" + esc(f.total != null ? f.total : "?") +
      "</b></p><p class='kv'>Version: <b>" + esc(live.version || "?") + "</b></p>") +
    card("Events by camera", Object.entries(f.by_camera || {})
      .map(([k, v]) => "<p class='kv'>" + esc(k) + ": <b>" + esc(v) + "</b></p>").join("") ||
      "<p class='kv'>No events.</p>") + "</div>";
  html += "<h3>Latest events</h3><table><tr><th>When</th><th>Camera</th><th>Label</th><th>Media</th></tr>" +
    (f.last || []).map(e => "<tr><td>" + esc(e.when) + "</td><td>" + esc(e.camera) +
      "</td><td>" + esc(e.label) + "</td><td class='kv'>" +
      (e.clip ? "clip " : "") + (e.snapshot ? "snapshot" : "") + "</td></tr>").join("") + "</table>";
  if (live.camera_names && live.camera_names.length) {
    html += "<h3>Cameras Frigate is watching</h3><table><tr><th>Camera</th></tr>" +
      (live.camera_names || []).map(c => "<tr><td>" + esc(c) + "</td></tr>").join("") + "</table>";
  }
  return html;
}

/* ---------------- Home / HA ---------------- */
function vHome() {
  const ha = S.ha || {}, x = T.ha_extra || {};
  expandLoad();
  let html = "<h2>Home / Home Assistant — this node's own</h2>" + srcLine("Home Assistant ships installed and active on this node (dashboard-expansion spec); the collector probes its local API — a token stays server-side and is never sent to this page");
  /* Browsermode6: HA is ON the node. The door is this host's
     :8123 whenever the local service answers; first boot takes
     a minute (HA's first run builds its config). Onboarding —
     the owner's account — happens in the HA UI itself. */
  if (ha && ha.answering) {
    const local = (ha.source || "").startsWith("local");
    const hurl = local ? ("http://" + location.hostname + ":8123") : ha.url;
    html += '<a class="biglink" href="' + hurl + '" target="_blank" rel="noopener">Open Home Assistant</a>';
    html += "<p class='kv'>" + esc(ha.source || "") + (ha.note ? " · " + esc(ha.note) : "") + "</p>";
  } else {
    html += card("Home Assistant is not answering yet",
      "<p class='kv'>HA is installed on this node and its service is enabled; its first run takes a minute or two. If it stays silent, restart it here.</p>" +
      "<p><button type='button' class='askbtn' data-local-restart='aicore-ha.service'>Restart Home Assistant</button></p>" +
      (localMsg ? "<p class='kv'><b>" + esc(localMsg) + "</b></p>" : ""),
      badge("installed, starting"));
  }
  html += expMsgHTML() + "<div class='grid'>" +
    card("Watch an external Home Assistant too (optional)",
      "<p class='kv'>Another HA on your network. The token is stored on this machine and never served back to this page.</p>" +
      "<p><input id='haExtUrl' size='28' placeholder='http://ha.local:8123'> " +
      "<input id='haExtToken' size='16' placeholder='long-lived token (optional)'></p>" +
      "<p><button type='button' class='askbtn' data-exp-ha-ext>Set external door</button> " +
      "<button type='button' class='askbtn' data-exp-ha-clear>Clear</button></p>" +
      ((EXP && EXP.ha_external && EXP.ha_external.url)
        ? "<p class='kv'>External door now: <b>" + esc(EXP.ha_external.url) + "</b></p>" : "")) +
    "</div>";
  html += '<div class="grid">' + card("Entities",
    "<p style='font-size:30px;margin:4px 0'><b>" + esc(ha.total != null ? ha.total : "?") + "</b></p>" +
    Object.entries(ha.by_domain || {}).sort((a, b) => b[1] - a[1]).slice(0, 10)
      .map(([k, v]) => badge(k + ": " + v)).join("")) +
    card("People (HA presence)",
      (x.people || []).map(p => "<p>" + esc(p.entity_id) + ": <b>" + esc(p.state) + "</b></p>").join("") ||
      "<p class='kv'>No person entities answered.</p>") + "</div>";
  html += "<h3>Calendars (CalDAV — the source AI Core's calendar pipe reads)</h3>";
  html += '<div class="grid">' + (x.calendars || []).map(c =>
    card(c.name || c.entity_id,
      "<p class='kv'>Next: <b>" + esc(c.next || "nothing scheduled") + "</b>" +
      (c.start ? "<br>" + esc(c.start) : "") + "</p><p class='kv'>" + esc(c.entity_id) + "</p>")
  ).join("") + "</div>";
  if (ha.known) {
    html += "<h3>Known devices</h3>" + Object.entries(ha.known)
      .map(([k, v]) => badge(k.split(".")[1] + ": " + v)).join("");
  }
  return html;
}

/* ---------------- Tiers & Organs ---------------- */
function vTiers() {
  let html = "<h2>Tiers & Organs</h2>" + srcLine("live /health probes of each local server + the VL gate file");
  html += "<p>The two tiers blend: the quick tier takes shaped, shallow asks fast; the deep seat takes " +
    "judgment and conversation. Sub-brains are organs — small, specialised, swappable — while the " +
    "conversation brain stays pinned.</p><div class='grid'>";
  for (const t of T.tiers || []) {
    let extra = "";
    if (t.gate_file_present != null) {
      extra = "<p class='kv'>Gate file (state/vl_enabled): <b>" +
        (t.gate_file_present ? "present — organ enabled for dwell" : "absent — organ off") + "</b></p>";
    }
    html += card(t.name + " · :" + t.port,
      dot(t.up) + (t.up ? "answering" : "not answering") + "<p>" + esc(t.purpose) + "</p>" + extra);
  }
  html += "</div>";
  return html;
}

/* ---------------- Usage ---------------- */
function vUsage() {
  const u = T.usage || {};
  let html = "<h2>Usage</h2>" + srcLine("the state logs the pipes themselves keep — router_use, quick_actions, dwell, training queue, basis");
  html += '<div class="grid">' +
    card("Basis deltas folded", "<p style='font-size:30px;margin:4px 0'><b>" + esc(u.basis_deltas != null ? u.basis_deltas : "?") + "</b></p>") +
    card("Dwell records", "<p style='font-size:30px;margin:4px 0'><b>" + esc(u.dwell_total != null ? u.dwell_total : "?") + "</b></p>") +
    card("Quick-query answers", "<p style='font-size:30px;margin:4px 0'><b>" + esc(u.quick_queries_total != null ? u.quick_queries_total : "?") + "</b></p>") +
    card("Reminder log lines", "<p style='font-size:30px;margin:4px 0'><b>" + esc(u.reminders_lines != null ? u.reminders_lines : "?") + "</b></p>") +
    "</div>";
  html += '<div class="grid"><div>' + tallyTable((u.router_use || {}).by, "Router use by class (" + ((u.router_use || {}).total || 0) + " total)") +
    "</div><div>" + tallyTable((u.quick_actions || {}).by, "Quick actions by kind (" + ((u.quick_actions || {}).total || 0) + " total)") + "</div></div>";
  html += vMirror();
  return html;
}

/* ---------------- Mirrors & schedules (G10) ---------------- */
function vMirror() {
  const m = T.mirror || {};
  let html = "<h3>Mirrors & schedules — what keeps this alive, and when</h3><div class='grid'>";
  const li = m.linode || {};
  html += card("Linode mirror (read-only copy of this dashboard)",
    li.source_ts ? "<p class='kv'>Source snapshot: <b>" + esc(li.source_ts) +
      "</b></p><p class='kv'>Synced at: <b>" + esc(li.synced_at || "?") +
      "</b></p><p class='kv'>Source: " + esc(li.source || "?") +
      "</p><p class='kv'>Read-only banner: <b>" + (li.read_only ? "on" : "?") +
      "</b> — the mirror observes; it never writes.</p>"
      : "<p class='kv'>The mirror did not answer this cycle.</p>");
  const la = m.laptop || {};
  html += card("Laptop mirror (edge node)",
    la.source_ts ? "<p class='kv'>Source snapshot: <b>" + esc(la.source_ts) +
      "</b> · synced " + esc(la.synced_at || "?") + "</p>"
      : "<p class='kv'>" + esc(la.state || "No mirror answering.") + "</p>");
  html += "</div>";
  if (m.sync_note) html += '<div class="alert"><h4>Mirror refresh</h4><p>' + esc(m.sync_note) + "</p></div>";
  html += "<h4>Standing timers on this PC</h4><p class='kv'>dashboard-serve.service: <b>" +
    esc(m.serve_state || "?") + "</b></p>";
  html += "<table><tr><th>Timer</th><th>State</th><th>Enabled</th><th>Last ran</th><th>Next runs</th></tr>" +
    (m.timers || []).map(t => "<tr><td>" + esc(t.unit) + "</td><td>" + esc(t.active || "?") +
      "</td><td>" + esc(t.enabled || "?") + "</td><td class='kv'>" + esc(t.last || "—") +
      "</td><td class='kv'>" + esc(t.next || "—") + "</td></tr>").join("") + "</table>";
  const cj = m.claude_jobs || {};
  if ((cj.jobs || []).length) {
    html += "<h4>Muse's scheduled jobs (run from Claude's side)</h4>" +
      "<p class='kv'>" + esc(cj.note || "") + "</p>" +
      "<table><tr><th>Job</th><th>Schedule</th><th>What it does</th></tr>" +
      cj.jobs.map(j => "<tr><td><b>" + esc(j.title) + "</b></td><td class='kv'>" +
        esc(j.schedule) + "</td><td class='kv'>" + esc(j.what) + "</td></tr>").join("") +
      "</table>";
  }
  return html;
}

/* ---------------- Build — census + what you can build (G9) ---------------- */
function vBuild() {
  const cz = T.census || {}, cen = cz.census || {}, opts = cz.options || {};
  let html = "<h2>Build — what this machine can run, and what you can build with it</h2>" +
    srcLine("Phase 7 census receipts (2026-12-02) + build-options matrix");
  const tm = cen.this_machine || {};
  if (tm.name) {
    html += '<div class="card"><h4>' + esc(tm.name) + "</h4><p>" + esc(tm.class_note || "") +
      "</p><p class='kv'>Classes this machine holds: " +
      (tm.classes_present || []).map(badge).join(" ") + "</p></div>";
  }
  html += "<h3>Census receipts — the hardware classes, measured</h3>";
  for (const c of cen.classes || []) {
    let body = "<p class='kv'>" + esc(c.machine || "") + "</p>" +
      (c.run ? "<p class='kv'>Run: " + esc(c.run) + "</p>" : "");
    if ((c.tiers || []).length) {
      body += "<table><tr><th>Tier</th><th>Model</th><th>Status</th><th>Load</th><th>Speed</th><th>Latency</th></tr>" +
        c.tiers.map(t => "<tr><td><b>" + esc(t.tier) + "</b></td><td class='kv'>" + esc(t.model) +
          "</td><td>" + esc(t.status) + "</td><td>" + esc(t.load) + "</td><td>" + esc(t.tps) +
          "</td><td class='kv'>" + esc(t.latency) + "</td></tr>").join("") + "</table>";
    }
    body += "<p class='kv'>" + esc(c.note || "") + "</p>";
    html += card(c.name, body, badge(c.state, c.state !== "MET"));
  }
  if ((cen.gate || []).length) {
    html += "<h3>Phase 7 gate — the road to the repo push</h3><table><tr><th>#</th><th>Condition</th><th>State</th></tr>" +
      cen.gate.map(g => "<tr><td>" + esc(g.n) + "</td><td>" + esc(g.condition) +
        "</td><td class='kv'>" + esc(g.state) + "</td></tr>").join("") + "</table>";
    if (cen.soak) html += "<p class='kv'>Soak: started " + esc(cen.soak.start) +
      " · earliest completion " + esc(cen.soak.earliest) + " · " + esc(cen.soak.condition) + "</p>";
  }
  const fns = opts.functions || [], classes = opts.hardware_classes || [];
  if (fns.length) {
    html += "<h3>What you can build — fitted to a machine like this one</h3>" +
      "<p>Plain first: every function the app offers, the weakest machine it runs on, and why it matters. " +
      "This machine holds every class, so everything below is available here; on a smaller machine the " +
      "same surface shows exactly the subset its class carries.</p>";
    for (const f of fns) {
      html += card(f.plain_name,
        "<p>" + esc(f.what) + "</p><p><b>Why it matters:</b> " + esc(f.relevance) + "</p>" +
        "<p class='kv'>Weakest class that carries it: <b>" + esc(f.min_class) + "</b></p>" +
        details("Precise", "<p class='kv'>" + esc(f.precise) + "</p>"));
    }
    html += "<h3>The classes, plainly</h3><div class='grid'>" +
      classes.map(c => card(c.plain_name, "<p>" + esc(c.plain) + "</p>" +
        details("Precise", "<p class='kv'>" + esc(c.precise) + "</p>"))).join("") + "</div>";
  }
  return html;
}

/* ---------------- SOPs ---------------- */
function vSops() {
  const docs = T.sops || [];
  const nests = ["Repair", "Build", "Adjustment", "Reference"];
  let html = "<h2>SOPs</h2>" + srcLine("the stack's own documents — new SOPs are added as files, not app code");
  if (editState && editState.tab === "sops") html += editPanel();
  html += '<div class="chips">' + nests.map(n =>
    '<button type="button" data-nest="' + n + '"' + (sopNest === n ? ' class="on"' : "") + ">" +
    n + " (" + docs.filter(d => d.nest === n).length + ")</button>").join("") + "</div>";
  for (const d of docs.filter(x => x.nest === sopNest)) {
    let body = "<p class='kv'>" + esc(d.path) + "</p>";
    if (String(d.path).indexOf("/usr/share/aicore/guidance-corpus/") === 0) {
      body += '<p><button type="button" class="askbtn" data-edit-doc="' + esc(d.path) + '">Edit this document</button></p>';
    }
    body += "<div class='docbody'>" + md(d.text) + "</div>";
    html += details(d.title, body);
  }
  return html;
}

/* ---------------- Rules ---------------- */
function vRules() {
  const r = T.rules || {}, gate = (T.held || {}).kitchen_gate;
  let html = "<h2>Rules</h2>" + srcLine("PHRASES.md (the wake contract) + AGENTS.md snapshot + engram manifest + the live gate files");
  const G = T.gates || {};
  if ((G.gates || []).length) {
    html += "<h3>Hard gates — the caps that bite</h3>" +
      "<p class='kv'>Every cap on this stack that is actually enforced somewhere, listed with its live " +
      "headroom where it can be measured (as of " + esc(G.as_of || "?") + "). A gate that does not bite " +
      "is not listed as one. These are shown, never edited, from here.</p>";
    let lastGroup = "";
    (G.gates || []).forEach(g => {
      if (g.group !== lastGroup) { lastGroup = g.group; html += "<h4>" + esc(lastGroup) + "</h4>"; }
      let b = "";
      if (g.live != null && typeof g.cap === "number") {
        b += "<p class='kv'><b>" + esc(g.live) + "</b> / " + esc(g.cap) + " " + esc(g.unit) +
          (g.pct != null ? " (" + g.pct + "% of cap)" : "") + "</p>";
        if (g.pct != null) b += "<div style='height:10px;background:#8884;border-radius:5px;overflow:hidden'>" +
          "<div style='height:100%;width:" + Math.min(100, g.pct) + "%;background:" +
          (g.state === "over" ? "#d33" : g.state === "near" ? "#e8a13a" : "#4a9") + "'></div></div>";
      } else if (g.live != null) {
        b += "<p class='kv'>now: <b>" + esc(g.live) + "</b> &middot; cap: " + esc(g.cap) + " " + esc(g.unit) + "</p>";
      } else {
        b += "<p class='kv'>cap: <b>" + esc(g.cap) + "</b> " + esc(g.unit) + "</p>";
      }
      b += "<p>" + esc(g.plain) + "</p>";
      b += details("Enforcement & precise terms",
        "<p class='kv'>Enforced at: " + esc(g.enforced_at) + "</p>" +
        "<p class='kv'>When hit: " + esc(g.behavior) + "</p>" +
        "<p class='kv'>" + esc(g.precise) + "</p>");
      const bd = g.state === "over" ? badge(g.state_label || "OVER CAP", true)
        : g.state === "near" ? badge(g.state_label || "NEAR CAP", true)
        : g.state === "ok" ? badge(g.state_label || "within cap", false) : "";
      html += card(g.name, b, bd);
    });
  }
  if (gate) {
    html += '<div class="alert"><h4>Live rule instance: kitchen gate</h4><pre class="doc">' +
      esc(JSON.stringify(gate, null, 1)).slice(0, 1500) + "</pre></div>";
  }
  if (r.phrases) html += details("The wake contract — PHRASES.md", "<div class='docbody'>" + md(r.phrases) + "</div>", true);
  if (r.agents) html += details("Standing rules & lessons — AGENTS.md (VM snapshot, verbatim)", "<div class='docbody'>" + md(r.agents) + "</div>");
  if (r.engram) html += details("Engram manifest — how held logic is organized", "<div class='docbody'>" + md(r.engram) + "</div>");
  html += "<p class='kv'>Rules in this tab are shown, never edited — a rule change is the owner's red pen, not a dashboard action.</p>";
  return html;
}

/* ---------------- Explainer ---------------- */
function vExplainer() {
  const terms = T.explainer || [];
  let html = "<h2>Explainer</h2>" + srcLine("the GLOSSARY that rides in this image — the stack's own terms, PLAIN + PRECISE");
  html += '<p><input type="search" id="termSearch" placeholder="Type to filter terms…"></p>';
  html += '<div class="grid" id="termGrid">' + terms.map(t =>
    '<div class="card term" data-term="' + esc(t.term.toLowerCase()) + '"><h4>' + esc(t.term) +
    "</h4><div class='docbody'>" + md(t.body) + "</div></div>").join("") + "</div>";
  return html;
}


/* ---------------- Phase 7 Gate ---------------- */
const GATE_STATE_LABELS = {
  met: "MET", running: "RUNNING", pending: "PENDING",
  not_started: "NOT STARTED", closed_by_ruling: "CLOSED BY RULING"
};
const GATE_STATES = ["met", "running", "pending", "not_started",
                     "closed_by_ruling"];

async function refreshGate() {
  try {
    const r = await fetch("/api/gate", { cache: "no-store" }).then(x => x.json());
    if (r.ok) gateData = r.gate;
  } catch (err) { /* keep last good render */ }
  if (activeTab === "gate") render();
}

async function gateSave(id) {
  if (gateBusy) return;
  const sel = document.getElementById("gateState-" + id);
  const ta = document.getElementById("gateEvidence-" + id);
  if (!sel || !ta) return;
  gateBusy = true;
  try {
    const r = await fetch("/api/gate/edit", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ condition: id, state: sel.value, evidence: ta.value })
    }).then(x => x.json());
    if (r.ok) {
      gateMsg = "Gate change " + r.change.id + " applied and verified -- it is listed on the Changes tab.";
      gateEditId = null;
      gateData = null;
      changesList = null;
    } else {
      gateMsg = "Gate edit refused: " + (r.error || "unknown");
    }
  } catch (err) {
    gateMsg = "Gate edit failed -- the backend did not answer (" + err + ").";
  }
  gateBusy = false;
  refreshGate();
}

function vGate() {
  let html = "<h2>Phase 7 Gate</h2>" + srcLine("this machine's own gate-state.json — this machine's local conditions; the upstream Phase 7 gate is decided outside this node");
  html += "<p>The push gate for the ai-core repo: nine conditions, each with its state and the " +
    "evidence on file. This is the <b>Phase 7 gate</b> -- not the caps registry shown as " +
    "\u201cHard gates\u201d on the Rules tab, which is a different list. States and evidence are " +
    "edited here; every edit is snapshotted, verified after writing, and ledgered on the " +
    "Changes tab, and any landed edit can be patched back from there. GATE.md on the VM is a " +
    "generated view of this data, never the source of truth.</p>";
  if (gateMsg) {
    html += '<div class="alert"><h4>Gate desk</h4><p>' + esc(gateMsg) + "</p></div>";
  }
  if (!gateData) {
    html += "<p class='kv'>Loading the gate\u2026</p>";
    return html;
  }
  const states = gateData.states || GATE_STATES;
  html += "<p class='kv'>Gate file updated: <b>" + esc(gateData.updated || "?") + "</b></p>";
  for (const c of gateData.conditions || []) {
    const hot = (c.state === "pending" || c.state === "not_started" || c.state === "running");
    let b = badge(GATE_STATE_LABELS[c.state] || c.state, hot) +
      "<p>" + esc(c.evidence || "") + "</p>";
    b += "<p class='kv'>Condition <b>" + esc(c.n != null ? c.n : "?") + "</b> · id <b>" +
      esc(c.id) + "</b> · updated <b>" + esc(c.updated || "?") + "</b></p>";
    if (gateEditId === c.id) {
      b += '<p><label>State&nbsp;<select id="gateState-' + esc(c.id) + '">' +
        states.map(s => '<option value="' + esc(s) + '"' +
          (s === c.state ? " selected" : "") + ">" +
          esc(GATE_STATE_LABELS[s] || s) + "</option>").join("") +
        "</select></label></p>";
      b += '<textarea id="gateEvidence-' + esc(c.id) + '" rows="6">' +
        esc(c.evidence || "") + "</textarea>";
      b += '<div class="askrow"><button type="button" data-gate-save="' + esc(c.id) +
        '">Save (snapshotted + ledgered)</button>' +
        '<button type="button" class="askbtn" data-gate-cancel>Cancel</button></div>';
    } else {
      b += '<p><button type="button" class="askbtn" data-gate-edit="' + esc(c.id) +
        '">Edit state / evidence</button></p>';
    }
    html += card((c.n != null ? c.n + ". " : "") + (c.title || c.id), b);
  }
  return html;
}


/* ---------------- Changes (Phase 4) ---------------- */
const REGISTRY_TARGET = "/var/lib/aicore/dashboard/registry.json";

function editPanel() {
  const e = editState;
  if (!e) return "";
  let html = '<div class="editbox"><h3 style="margin-top:0">Change: ' + esc(e.title) + "</h3>";
  html += "<p class='kv'>Target: <b>" + esc(e.target) + "</b></p>";
  if (e.loading) {
    html += "<p>Reading the adjustment path…</p>";
  } else if (e.error) {
    html += '<p style="color:var(--bad)">' + esc(e.error) + "</p>" +
      '<p><button type="button" class="askbtn" data-edit-cancel>Close</button></p>';
  } else if (e.helper) {
    for (const w of e.helper.warnings || []) {
      html += '<p style="color:var(--amber)">' + esc(w) + "</p>";
    }
    if (e.helper.writable) {
      html += "<h4>The proper adjustment path</h4><ol>" +
        (e.helper.steps || []).map(st => "<li>" + esc(st) + "</li>").join("") + "</ol>";
      html += '<textarea id="editText" rows="' + (e.kind === "doc" ? 18 : 4) + '">' + esc(e.draft) + "</textarea>";
      html += '<div class="askrow"><button type="button" data-edit-apply>Apply change (snapshotted + ledgered)</button>' +
        '<button type="button" class="askbtn" data-edit-cancel>Cancel</button></div>';
    } else {
      html += "<p>This target is not writable from the dashboard in Phase 4 — the note above says why, and which door owns the write.</p>";
      html += '<p><button type="button" class="askbtn" data-edit-cancel>Close</button></p>';
    }
  }
  html += "</div>";
  return html;
}

async function startNoteEdit(cardPath) {
  editState = { tab: activeTab, kind: "annotation", target: REGISTRY_TARGET,
                cardPath, title: "Modify / fix note", draft: "",
                helper: null, loading: true };
  render();
  try {
    const r = await fetch("/api/change/prepare", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target: REGISTRY_TARGET, card_path: cardPath })
    }).then(x => x.json());
    if (!r.ok) {
      editState.error = r.error || "Prepare failed.";
      editState.loading = false;
    } else {
      editState.helper = r.helper;
      editState.draft = (r.card || {}).fix || "";
      editState.title = "Modify / fix note — " + ((r.card || {}).name || cardPath);
      editState.loading = false;
    }
  } catch (err) {
    editState.error = "The change backend did not answer (" + err + ").";
    editState.loading = false;
  }
  render();
}

async function startDocEdit(path) {
  editState = { tab: "sops", kind: "doc", target: path,
                title: "Edit document", draft: "",
                helper: null, loading: true };
  render();
  try {
    const r = await fetch("/api/change/prepare", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target: path })
    }).then(x => x.json());
    if (!r.ok) {
      editState.error = r.error || "Prepare failed.";
      editState.loading = false;
    } else {
      editState.helper = r.helper;
      editState.draft = r.content || "";
      editState.title = "Edit document — " + path.split("/").pop();
      editState.loading = false;
    }
  } catch (err) {
    editState.error = "The change backend did not answer (" + err + ").";
    editState.loading = false;
  }
  render();
}

async function applyEdit() {
  const e = editState;
  if (!e || !e.helper || !e.helper.writable) return;
  const body = { tab: e.tab, target: e.target };
  if (e.kind === "annotation") {
    body.card_path = e.cardPath;
    body.note = e.draft;
  } else {
    body.content = e.draft;
  }
  try {
    const r = await fetch("/api/change/apply", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    }).then(x => x.json());
    if (r.ok) {
      changesMsg = "Change " + r.change.id + " applied and verified — it is listed on the Changes tab.";
      editState = null;
      changesList = null;
    } else {
      e.error = r.error || "The change did not apply.";
    }
  } catch (err) {
    e.error = "The change backend did not answer (" + err + ").";
  }
  render();
}

async function refreshChanges() {
  try {
    const r = await fetch("/api/changes", { cache: "no-store" }).then(x => x.json());
    if (r.ok) changesList = r.changes || [];
  } catch (err) { /* keep last good render */ }
  if (activeTab === "changes") render();
}

async function doRevert(id) {
  try {
    const r = await fetch("/api/change/revert", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id })
    }).then(x => x.json());
    changesMsg = r.ok
      ? "Change " + id + " reverted — the before-state is restored and the revert itself is ledgered."
      : "Revert refused: " + (r.error || "unknown");
  } catch (err) {
    changesMsg = "Revert failed — the backend did not answer (" + err + ").";
  }
  changesList = null;
  refreshChanges();
  render();
}

async function seatGo() {
  if (!seatPrep) return;
  const model = (seatPrep.model || "").trim();
  if (!model) {
    seatPrep.msg = "Type the new model file path first.";
    render();
    return;
  }
  try {
    const r = await fetch("/api/change/seatswap", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ idx: seatPrep.idx, model_file: model, tab: "seats" })
    }).then(x => x.json());
    seatPrep.msg = r.ok
      ? "Prepared as change " + r.change.id + " — seats.json was NOT changed. See the Changes tab."
      : "Prepare refused: " + (r.error || "unknown");
    if (r.ok) changesList = null;
  } catch (err) {
    seatPrep.msg = "The change backend did not answer (" + err + ").";
  }
  render();
}

function statusBadge(st, reverted) {
  if (reverted) return badge("REVERTED");
  if (st === "verified") return badge("verified");
  if (st === "prepared") return badge("PREPARED — not applied", true);
  if (st === "failed-auto-reverted") return badge("FAILED — auto-reverted", true);
  if (st === "reverted") return badge("revert entry");
  return badge(st || "?");
}

function vChanges() {
  let html = "<h2>Changes</h2>" + srcLine("dashboard/changes.jsonl — the append-only ledger of every dashboard change");
  html += "<p>Nothing in this dashboard edits anything bare. Every change is snapshotted first " +
    "(a <b>.bak</b> copy beside the target), applied, re-read to prove it landed, committed in the " +
    "the project git repo, and listed here. A change whose verify fails is auto-reverted and shown " +
    "plainly. Any landed change can be patched back with its Revert button — the revert is ledgered too.</p>";
  if (changesMsg) {
    html += '<div class="alert"><h4>Change desk</h4><p>' + esc(changesMsg) + "</p></div>";
  }
  if (!changesList) {
    html += "<p class='kv'>Loading the ledger…</p>";
    return html;
  }
  if (!changesList.length) {
    html += "<p class='kv'>No dashboard changes yet. The first one will appear here.</p>";
    return html;
  }
  for (const c of changesList) {
    let b = statusBadge(c.status, c.reverted) + " " + badge(c.action) +
      (c.tab ? " " + badge("from tab: " + c.tab) : "");
    b += "<p>" + esc(c.summary || "") + "</p>";
    b += "<p class='kv'>Target: <b>" + esc(c.target) + "</b><br>When: <b>" + esc(c.ts) +
      "</b> · id <b>" + esc(c.id) + "</b></p>";
    const br = c.before_ref || {}, ar = c.after_ref || {};
    b += "<p class='kv'>Before: sha " + esc((br.sha || "").slice(0, 12)) +
      (br.commit ? " · commit " + esc(String(br.commit).slice(0, 10)) : "") +
      (br.bak ? "<br>Snapshot: " + esc(br.bak) : "") + "</p>";
    b += "<p class='kv'>After: " +
      (ar.sha ? "sha " + esc(String(ar.sha).slice(0, 12)) : "") +
      (ar.commit ? " · commit " + esc(String(ar.commit).slice(0, 10)) : "") +
      (ar.prepared_file ? "prepared file: " + esc(ar.prepared_file) : "") + "</p>";
    if (c.helper_note) b += "<p class='kv'>Reload rule: " + esc(c.helper_note) + "</p>";
    if (c.superseded) {
      b += '<p style="color:var(--amber)">A later change touched this file after this one — revert the later change first.</p>';
    }
    if (c.can_revert) {
      b += '<p><button type="button" class="askbtn" data-revert="' + esc(c.id) + '">Revert this change</button></p>';
    }
    html += card(c.action + " — " + String(c.target || "").split("/").pop(), b);
  }
  return html;
}

/* ---------------- Actions (Phase 5) ---------------- */
async function refreshActions() {
  try {
    const r = await fetch("/api/actions", { cache: "no-store" }).then(x => x.json());
    if (r.ok) actData = r;
  } catch (err) { /* keep last good render */ }
  if (activeTab === "actions") render();
}

async function actRun(action, params) {
  if (actBusy) return;
  actBusy = true;
  actMsg = "Running " + action + " through AI Core's own pipe…";
  render();
  try {
    const r = await fetch("/api/action/run", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ action }, params || {}))
    }).then(x => x.json());
    actMsg = r.ok
      ? "Landed and ledgered as change " + (r.change || {}).id + " — see the Changes tab. " + ((r.change || {}).summary || "")
      : "Refused / failed: " + (r.error || "unknown");
    if (r.ok) changesList = null;
  } catch (err) {
    actMsg = "The action backend did not answer (" + err + ").";
  }
  actBusy = false;
  actData = null;
  refreshActions();
  render();
}

function actCard(c, controls) {
  let b = "<p class='kv'>Target: <b>" + esc(c.target) + "</b></p>" +
    "<p class='kv'>Machinery: " + esc(c.machinery) + "</p>" +
    "<p class='kv'>Verify: " + esc(c.verify) + "</p>" +
    "<p class='kv'>Revert: " + esc(c.revert) + "</p>";
  if (c.guard) b += '<p style="color:var(--amber)">' + esc(c.guard) + "</p>";
  b += controls || "";
  return card(c.label, b);
}

function vActions() {
  let html = "<h2>Actions</h2>" + srcLine("dashboard/actions.py — every button calls a pipe AI Core already owns; executions land on the Changes tab");
  html += "<p>These buttons grow no new actuation code. Each one calls the same machinery the " +
    "voice and Telegram doors use, shows its target, machinery, verify step and revert story " +
    "<b>before</b> it runs, and ledgers the result on the Changes tab. Frigate config, HA config, " +
    "the wake contract, SOUL.md and the rules stay untouched — those surfaces are propose-only.</p>";
  if (actMsg) {
    html += '<div class="alert"><h4>Action desk</h4><p>' + esc(actMsg) + "</p></div>";
  }
  if (!actData) {
    html += "<p class='kv'>Loading the action registry…</p>";
    return html;
  }
  const dis = actBusy ? " disabled" : "";
  html += "<h3>Prepared seat swaps</h3>";
  const preps = actData.prepared || [];
  if (!preps.length) {
    html += "<p class='kv'>No prepared swaps waiting. Prepare one on the Seats &amp; Brain tab — preparing never touches the running seat.</p>";
  }
  for (const p of preps) {
    if (p.kind === "seat_params_prepare") {
      let b = "<p class='kv'>Seat <b>" + esc(p.idx) + " · " + esc(p.name) + "</b> · port <b>" + esc(p.port) + "</b></p>" +
        "<p class='kv'>Sampling temp: " + esc(p.old_temp) + " → <b>" + esc(p.new_temp) + "</b></p>";
      b += '<p><button type="button" class="askbtn" data-act-apply-params="' + esc(p.id) + '"' + dis + ">Apply this temp change (snapshotted, verified, auto-reverts on failure)</button></p>";
      html += card("Prepared temp change " + p.id, b);
      continue;
    }
    let b = "<p class='kv'>Seat <b>" + esc(p.idx) + " · " + esc(p.name) + "</b> · port <b>" + esc(p.port) + "</b></p>" +
      "<p class='kv'>From: " + esc(p.old_model_file) + "<br>To: <b>" + esc(p.new_model_file) + "</b></p>";
    if (p.idx === 8) {
      b += "<p>" + badge("PRODUCTION SEAT — prepare-only in Phase 5", true) + "</p>";
    } else {
      b += '<p><button type="button" class="askbtn" data-act-apply="' + esc(p.id) + '"' + dis + ">Apply this swap (snapshotted, verified, auto-reverts on failure)</button></p>";
    }
    html += card("Prepared swap " + p.id, b);
  }
  html += "<h3>The action set</h3><div class='grid'>";
  for (const c of actData.actions || []) {
    let controls = "";
    if (c.id === "announce") {
      controls = '<div class="askrow"><select id="actAnnWhere">' +
        (actData.announce_where || []).map(w => '<option value="' + esc(w) + '">' + esc(w) + "</option>").join("") +
        '</select><input type="text" id="actAnnText" placeholder="What should AI Core say?">' +
        '<button type="button" data-act-run="announce"' + dis + ">Announce</button></div>";
    } else if (c.id === "snapshot") {
      controls = '<div class="askrow"><select id="actSnapCam">' +
        (actData.snapshot_cams || []).map(w => '<option value="' + esc(w) + '">' + esc(w) + "</option>").join("") +
        '</select><button type="button" data-act-run="snapshot"' + dis + ">Take snapshot</button></div>";
    } else if (c.id === "lights") {
      controls = '<div class="askrow"><select id="actLightsOp"><option value="on">on</option><option value="off">off</option></select>' +
        '<input type="text" id="actLightsRoom" placeholder="Room (e.g. kitchen)">' +
        '<button type="button" data-act-run="lights"' + dis + ">Run lights</button></div>";
    } else if (c.id === "service_start") {
      controls = '<div class="askrow"><select id="actSvcUnit">' +
        (actData.services || []).map(s => '<option value="' + esc(s.unit) + '">' + esc(s.label) + "</option>").join("") +
        '</select><button type="button" data-act-run="service_start"' + dis + ">Run it</button></div>";
    } else if (c.id === "seat_swap_apply") {
      controls = "<p class='kv'>Driven by the prepared swaps above — a swap is always prepared first (Seats tab), then applied here.</p>";
    }
    html += actCard(c, controls);
  }
  html += "</div>";
  return html;
}

/* ---------------- Ask ---------------- */
function semCard(r, head) {
  const L = r.links || {};
  let chips = "";
  const chip = (label, tab, term) =>
    '<button type="button" class="askbtn" data-semnav data-tab="' + tab + '"' +
    (term ? ' data-term="' + esc(term) + '"' : "") + ">" + esc(label) + "</button>";
  (L.engram || []).forEach(e => { chips += chip("engram: " + e.key, e.tab || "rules"); });
  (L.glossary || []).forEach(g => { chips += chip("term: " + g.term, g.tab || "explainer", g.term); });
  (L.tables || []).forEach(t => { chips += chip("card: " + t.ref, t.tab || "files"); });
  return card(r.source,
    '<p class="kv">' + esc(r.ts || "no timestamp") +
    (r.ref ? " · " + esc(r.ref) : "") + "</p><p>" + esc(r.text) + "</p>" +
    (chips ? "<p>" + chips + "</p>"
           : '<p class="kv">No links resolved for this record.</p>'),
    head || badge("score " + r.score));
}

function vAsk() {
  let html = "<h2>Ask — one search bar</h2>" +
    srcLine("one bar, this machine's lanes: the crawl index (this machine's census, registry, glossary and guidance — built after model sizing) · the local seat's chat below · the DuckDuckGo web lane (keyless) · a frontier provider when you set a key on the API tab");
  html += "<p>Aptitude, honestly: the <b>local seat</b> is this machine's own seated model (named on the Seats card from the seat records) — " +
    "quick on simple questions and this machine's own facts, not frontier-class. A <b>Deep</b> ask, " +
    "or a question the seat declines, escalates to your API-tab provider when a key is set; otherwise " +
    "the web lane answers with sources. A refusal is never dressed as an answer, and every reply is " +
    "labeled with the brain that actually answered.</p>";
  html += '<div id="askSeat"><p class="kv">Checking the seats…</p></div>';
  html += "<h3>One search bar</h3>";
  html += '<div class="askrow"><input type="text" id="oneInput" placeholder="Search the house, the web, and ask the model — one bar" value="' +
    esc(oneDraft) + '"' + (oneBusy ? " disabled" : "") +
    '><button type="button" data-one-btn' + (oneBusy ? " disabled" : "") +
    ">Search everything</button></div>";
  if (oneBusy) {
    html += "<p class='kv'>Searching the house, the web, and the model…</p>";
  }
  if (oneData) {
    const D = oneData;
    (D.notes || []).forEach(n => {
      html += '<p class="kv" style="color:var(--amber)">' + esc(n) + "</p>";
    });
    html += "<h4>The model's answer</h4>";
    if (D.model && D.model.ok) {
      const cites = (D.model.citations || []).map(c =>
        "[" + esc(c.cite) + "] " +
        esc((c.source ? c.source + " · " : "") + (c.ref || c.kind || ""))).join(" &nbsp; ");
      html += card("model answer",
        "<p>" + esc(D.model.answer) + "</p>" +
        (D.model.note ? '<p class="kv" style="color:var(--amber)">' + esc(D.model.note) + "</p>" : "") +
        (cites ? '<p class="kv">Grounded on: ' + cites + "</p>"
               : '<p class="kv">No house records were passed to the model.</p>'),
        badge(D.model.confidence) + " " +
        badge("answered by: " + D.model.tier_label) + " " +
        (D.model.mode ? badge("mode: " + D.model.mode) + " " : "") +
        badge(D.model.seconds + "s"));
    } else {
      html += "<p>" + esc((D.model || {}).error || "The model lane did not answer.") + "</p>";
      if (D.model && D.model.confidence) {
        html += "<p>" + badge(D.model.confidence) + "</p>";
      }
    }
    html += "<h4>Router — deterministic catches</h4>";
    if (D.router && D.router.hit) {
      html += card("router catch · " + D.router.kind,
        "<p>" + esc(D.router.reply) + "</p>",
        badge("confidence: deterministic"));
    } else {
      html += "<p class='kv'>No deterministic catch fired for this one.</p>";
      if (D.router && D.router.error) {
        html += '<p class="kv">' + esc(D.router.error) + "</p>";
      }
    }
    html += "<h4>House records — the local index</h4>";
    if (D.local && D.local.note) {
      html += '<p class="kv" style="color:var(--amber)">' + esc(D.local.note) + "</p>";
    }
    if (D.local && D.local.error) {
      html += '<p class="kv">' + esc(D.local.error) + "</p>";
    }
    const picks = (D.local && D.local.picks) || [];
    const raws = (D.local && D.local.results) || [];
    if (picks.length) {
      html += "<p class='kv'>Grounding picks — the records the model was given, " +
        "source-preferred by the rule stated in semantic_index.grounding:</p>";
      html += '<div class="grid">' + picks.map(r =>
        semCard(r, badge("[" + r.cite + "] grounding · score " + r.score))).join("") + "</div>";
    }
    if (raws.length) {
      html += "<p class='kv'>Raw index ranking (untouched):</p>";
      html += '<div class="grid">' + raws.map(r => semCard(r)).join("") + "</div>";
    }
    if (!picks.length && !raws.length) {
      html += "<p>No house records matched. The index grows with the delta stream — a miss changes nothing.</p>";
    }
    html += "<h4>Web — DuckDuckGo lite</h4>";
    if (D.web && D.web.ok) {
      if (askResults.length) {
        html += '<div class="grid">' + askResults.map((r, i) =>
          card(r.title || "(untitled)",
            '<p class="kv"><a href="' + esc(r.url) + '" target="_blank" rel="noopener">' +
            esc(r.url) + "</a></p><p>" + esc(r.snippet) + "</p>" +
            '<button type="button" class="askbtn" data-ask-about="' + i +
            '">Ask AI Core about this</button>')).join("") + "</div>";
      } else {
        html += "<p class='kv'>No web results came back.</p>";
      }
    } else {
      html += '<p class="kv">' + esc((D.web || {}).error || "The web lane did not answer.") + "</p>";
    }
    html += "<p class='kv'>One bar took " + esc(D.seconds) + "s, all four lanes.</p>";
  }
  html += "<h3>Chat</h3>";
  html += '<div class="chips">' +
    [["auto", "Auto — deepest healthy"], ["deep", "Deep seat"], ["quick", "Quick tier"]]
      .map(([v, l]) => '<button type="button" data-ask-tier="' + v + '"' +
        (askTier === v ? ' class="on"' : "") + ">" + l + "</button>").join("") + "</div>";
  html += '<div id="askLog">' + askLog.map(m =>
    '<div class="msg' + (m.who === "You" ? " you" : "") + '"><span class="who">' +
    esc(m.who) + "</span>" +
    (m.tier ? " " + badge("answered by: " + m.tier) : "") +
    (m.seconds != null ? " " + badge(m.seconds + "s") : "") +
    "<p>" + esc(m.text) + "</p>" +
    (m.notes || []).map(n => '<p class="kv" style="color:var(--amber)">' + esc(n) + "</p>").join("") +
    "</div>").join("") + "</div>";
  html += '<div class="askrow"><input type="text" id="askInput" placeholder="Ask AI Core something…" value="' +
    esc(askDraft) + '"' + (askBusy ? " disabled" : "") + '><button type="button" data-ask-send' +
    (askBusy ? " disabled" : "") + ">Ask</button>" +
    '<button type="button" data-dictate' + (askBusy ? " disabled" : "") + ">" +
    (dictOn ? "■ Stop & transcribe" : "🎙 Dictate") + "</button></div>";
  html += "<p class='kv'>This tab only talks. It never runs actions, writes files, or calls the " +
    "action pipes — actions live on the Actions tab, which runs them over AI Core's own pipes.</p>";
  return html;
}

async function refreshSeat() {
  const el = document.getElementById("askSeat");
  if (!el) return;
  try {
    askSeat = await fetch("/api/tiers", { cache: "no-store" }).then(r => r.json());
  } catch (e) { el.innerHTML = '<p class="kv">Seat check failed — the Ask backend did not answer.</p>'; return; }
  const d = askSeat.deep || {}, q = askSeat.quick || {};
  let html = "<p>" + dot(d.up) + "<b>Deep seat :11434</b> — " +
    (d.up ? "up · " + esc(d.model || "aicore-seat") : "DOWN") +
    " &nbsp; " + dot(q.up) + "<b>Quick tier :8091</b> — " +
    (q.up ? "up · " + esc(q.model || "george-chat") : "DOWN") +
    "<br><span class='kv'>Auto-seat: <b>" +
    (askSeat.auto ? askSeat.auto + " tier" : "no tier healthy") + "</b></span></p>";
  if (!d.up && q.up) {
    html += '<div class="alert"><h4>Deep seat is down — Ask fell back to the quick tier</h4>' +
      "<p>Answers will be shallower until the deep seat returns. The fallback is stated here " +
      "on the tab's face, and on any reply it affects.</p></div>";
  }
  el.innerHTML = html;
}

async function askPost(entry, body) {
  askBusy = true;
  askLog.push(entry, { who: "AI Core", text: "…thinking" });
  render();
  try {
    const r = await fetch("/api/ask", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    }).then(x => x.json());
    askLog[askLog.length - 1] = {
      who: "AI Core", text: r.answer || r.error || "No answer came back.",
      tier: r.tier_label, seconds: r.seconds, notes: r.notes || []
    };
  } catch (e) {
    askLog[askLog.length - 1] = {
      who: "AI Core",
      text: "The Ask backend did not answer (" + e + "). Nothing was sent anywhere else.",
      notes: []
    };
  }
  askBusy = false;
  render();
}

function askSend() {
  const text = askDraft.trim();
  if (!text || askBusy) return;
  askDraft = "";
  askPost({ who: "You", text }, { text, tier: askTier });
}

function askAbout(i) {
  const r = askResults[i];
  if (!r || askBusy) return;
  const q = askDraft.trim() ||
    "Summarize this result plainly — what is it, and what does it actually say?";
  askDraft = "";
  askPost({ who: "You", text: "About this result — " + (r.title || r.url) + "\n" + q },
          { text: q, tier: askTier, source: r });
}

async function oneGo() {
  const q = oneDraft.trim();
  if (!q || oneBusy) return;
  oneBusy = true; render();
  try {
    const r = await fetch("/api/onesearch", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: q, k: 8 })
    }).then(x => x.json());
    if (r.ok) {
      oneData = r;
      askResults = (r.web && r.web.ok) ? (r.web.results || []) : [];
    } else {
      oneData = null;
      askLog.push({ who: "AI Core", text: "One-bar search failed: " + (r.error || "unknown"), notes: [] });
    }
  } catch (e) {
    oneData = null;
    askLog.push({ who: "AI Core", text: "One-bar search failed — the Ask backend did not answer (" + e + ").", notes: [] });
  }
  oneBusy = false;
  render();
}

async function searchGo() {
  const q = searchDraft.trim();
  if (!q) return;
  const btn = document.querySelector("[data-search-btn]");
  if (btn) { btn.disabled = true; btn.textContent = "Searching…"; }
  try {
    const r = await fetch("/api/search", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: q })
    }).then(x => x.json());
    if (r.ok) {
      askResults = r.results || [];
      if (!askResults.length) {
        askLog.push({ who: "AI Core", text: "The web search for \"" + q + "\" returned no results.", notes: [] });
      }
    } else {
      askLog.push({ who: "AI Core", text: "Search failed: " + (r.error || "unknown"), notes: [] });
    }
  } catch (e) {
    askLog.push({ who: "AI Core", text: "Search failed — the Ask backend did not answer (" + e + ").", notes: [] });
  }
  render();
}

async function semGo() {
  const q = semDraft.trim();
  if (!q || semBusy) return;
  semBusy = true; semNote = ""; render();
  try {
    const r = await fetch("/api/semantic", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: q, k: 8 })
    }).then(x => x.json());
    if (r.ok) {
      semResults = r.results || [];
      semNote = r.note ||
        ("Answered from the " + (r.store || "primary") + " store · " +
         ((r.stats || {}).records_total || "?") + " records indexed.");
    } else {
      semResults = null;
      semNote = "Semantic search failed: " + (r.error || "unknown");
    }
  } catch (e) {
    semResults = null;
    semNote = "Semantic search failed — the Ask backend did not answer (" + e + ").";
  }
  semBusy = false;
  render();
}

/* ---------------- Control board (2026-12-03) ---------------- */
async function refreshControl() {
  try {
    const [c, a] = await Promise.all([
      fetch("/api/control", { cache: "no-store" }).then(x => x.json()),
      fetch("/api/actions", { cache: "no-store" }).then(x => x.json())
    ]);
    if (c.ok) ctlData = c;
    if (a.ok) ctlPrepared = a.prepared || [];
  } catch (err) { /* keep last good render */ }
  if (activeTab === "control") render();
}

async function ctlRun(kind, params, label) {
  if (ctlBusy) return;
  ctlBusy = true;
  ctlMsg = "Running: " + label + "…";
  render();
  try {
    const r = await fetch("/api/control/run", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ kind }, params || {}))
    }).then(x => x.json());
    ctlMsg = r.ok
      ? "Landed and ledgered as change " + (r.change || {}).id + " — " + ((r.change || {}).summary || "")
      : "Refused / failed: " + (r.error || "unknown");
    if (r.ok) changesList = null;
  } catch (err) {
    ctlMsg = "The control backend did not answer (" + err + ").";
  }
  ctlBusy = false;
  ctlData = null;
  refreshControl();
  render();
}

async function ctlParamPrepare(idx) {
  const inp = document.getElementById("ctlTemp-" + idx);
  const temp = inp ? inp.value : "";
  if (ctlBusy) return;
  ctlBusy = true;
  ctlMsg = "Preparing the temp change for seat " + idx + "…";
  render();
  try {
    const r = await fetch("/api/change/seatparams", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ idx: Number(idx), temp: Number(temp), tab: "control" })
    }).then(x => x.json());
    ctlMsg = r.ok
      ? "Prepared as " + r.prepared.id + " — seats.json untouched. Apply it (or retire it) on the Actions / Changes tabs. " + ((r.change || {}).summary || "")
      : "Refused: " + (r.error || "unknown");
    if (r.ok) { changesList = null; actData = null; }
  } catch (err) {
    ctlMsg = "The control backend did not answer (" + err + ").";
  }
  ctlBusy = false;
  refreshControl();
  render();
}

function ctlDevRow(d, kind, i) {
  const dis = ctlBusy ? " disabled" : "";
  let b = "<p class='kv'>State: <b>" + esc(d.state) + "</b>";
  if (d.brightness_pct != null) b += " · brightness <b>" + d.brightness_pct + "%</b>";
  if (d.volume != null) b += " · volume <b>" + Math.round(d.volume * 100) + "%</b>";
  if (d.kitchen) b += " " + badge("kitchen speaker gate reported by the configured Home Assistant");
  b += "</p>";
  const eid = esc(d.entity_id);
  if (kind === "light" || kind === "switch") {
    b += '<p><button type="button" class="askbtn" data-ctl-dev="' + eid + '" data-ctl-op="turn_on"' + dis + ">On</button> " +
         '<button type="button" class="askbtn" data-ctl-dev="' + eid + '" data-ctl-op="turn_off"' + dis + ">Off</button></p>";
    if (kind === "light") {
      b += '<div class="askrow"><input type="text" id="ctlB-' + i + '" placeholder="Brightness % (0–100)" style="max-width:220px">' +
           '<button type="button" data-ctl-bright="' + eid + '" data-ctl-i="' + i + '"' + dis + ">Set brightness</button></div>";
    }
  } else if (kind === "media") {
    b += '<p><button type="button" class="askbtn" data-ctl-dev="' + eid + '" data-ctl-op="play"' + dis + ">Play</button> " +
         '<button type="button" class="askbtn" data-ctl-dev="' + eid + '" data-ctl-op="pause"' + dis + ">Pause</button></p>" +
         '<div class="askrow"><input type="text" id="ctlV-' + i + '" placeholder="Volume % (0–100)" style="max-width:220px">' +
         '<button type="button" data-ctl-vol="' + eid + '" data-ctl-i="' + i + '"' + dis + ">Set volume</button></div>";
  }
  return card(d.name, b, badge(d.entity_id));
}

function vControl() {
  let html = "<h2>Control</h2>" + srcLine("dashboard/control.py + changes.py + actions.py — every touch runs through the stack's own machinery and lands on the Changes tab");
  html += "<p>The direct control board (design ruling, 2026-12-03): see the house, talk to it, change it — from anywhere. " +
    "Device changes are Home Assistant service calls proven by HA's own readback; schedule changes ride the same pipes the " +
    "voice and Telegram doors use; config changes go through the snapshot → verify → ledger machinery, never around it. " +
    "This board controls <b>state</b> — it does not edit HA entity config or renames; those stay in HA, and the propose-only " +
    "list at the bottom says plainly what else is not a board write and why.</p>";
  if (ctlMsg) html += '<div class="alert"><h4>Control desk</h4><p>' + esc(ctlMsg) + "</p></div>";
  if (!ctlData) { html += "<p class='kv'>Loading live control state…</p>"; return html; }
  const dis = ctlBusy ? " disabled" : "";
  const D = ctlData.devices || {};

  html += localSection();

  html += "<h3>Talk to the house</h3><div class='grid'>";
  html += card("Ask AI Core",
    "<p class='kv'>Conversation and questions live on the Ask tab — the one search bar (router catches, house memory, web, local model).</p>" +
    '<p><button type="button" class="askbtn" data-tab="ask">Open the Ask tab</button></p>');
  html += card("Announce (speak in a room)",
    "<p class='kv'>AI Core's own announce pipe — the same one the voice and Telegram doors use. A spoken sentence is momentary: it cannot be un-rung, and the ledger is its record.</p>" +
    '<div class="askrow"><select id="ctlAnnWhere"><option value="basement">basement</option><option value="kitchen">kitchen</option></select>' +
    '<input type="text" id="ctlAnnText" placeholder="What should AI Core say?">' +
    '<button type="button" data-ctl-announce' + dis + ">Announce</button></div>");
  html += "</div>";

  html += "<h3>Devices — lights</h3><div class='grid'>";
  (D.lights || []).forEach((d, i) => { html += ctlDevRow(d, "light", i); });
  html += "</div><h3>Devices — switches</h3><div class='grid'>";
  (D.switches || []).forEach((d, i) => { html += ctlDevRow(d, "switch", i); });
  html += "</div><h3>Devices — media players</h3><div class='grid'>";
  (D.media || []).forEach((d, i) => { html += ctlDevRow(d, "media", i); });
  html += "</div>";
  if ((D.climate || []).length) {
    html += "<h3>Climate — display only</h3><div class='grid'>";
    for (const c of D.climate) {
      html += card(c.name, "<p class='kv'>Mode: <b>" + esc(c.state) + "</b> · now <b>" + esc(c.current) +
        "°</b> · set to <b>" + esc(c.target) + "°</b></p><p class='kv'>Setpoint changes are not a board write in this pass — the thermostat is changed in HA or at the wall.</p>", badge(c.entity_id));
    }
    html += "</div>";
  }

  html += "<h3>Schedules — AI Core's reminders</h3>";
  html += '<div class="askrow"><input type="text" id="ctlRemText" placeholder="e.g. remind me in 20 minutes to check the oven">' +
          '<button type="button" data-ctl-rem-create' + dis + ">Set reminder</button></div>";
  const rems = ctlData.reminders || [];
  if (!rems.length) html += "<p class='kv'>No reminders pending — set one above, or ask AI Core by voice or Telegram ('remind me in 20 minutes to…') and it lands here.</p>";
  for (const r of rems) {
    html += card(r.text, "<p class='kv'>Fires: <b>" + esc(r.fire_at) + "</b> · set via <b>" + esc(r.door) + "</b></p>" +
      '<p><button type="button" class="askbtn" data-ctl-rem-cancel="' + esc(r.id) + '"' + dis + ">Cancel</button></p>", badge(r.id));
  }

  html += "<h3>Schedules — Home Assistant automations</h3><div class='grid'>";
  for (const a of ctlData.automations || []) {
    const on = a.state === "on";
    html += card(a.name, "<p class='kv'>State: <b>" + esc(a.state) + "</b></p>" +
      '<p><button type="button" class="askbtn" data-ctl-auto="' + esc(a.entity_id) + '" data-ctl-on="' + (on ? "0" : "1") + '"' + dis + ">" +
      (on ? "Disable" : "Enable") + "</button></p>" +
      "<p class='kv'>Toggle only — the automation's content (its YAML) is edited in Home Assistant; see propose-only below.</p>", badge(a.entity_id));
  }
  html += "</div>";

  html += "<h3>Schedules — systemd timers on the PC</h3>";
  html += "<p class='kv'>Toggling is allowlisted to the dashboard / AI Core timers. Everything else lists read-only — the board never touches an arbitrary unit.</p>";
  html += "<table><tr><th>Timer</th><th>Next run</th><th>Enabled</th><th>Active</th><th></th></tr>";
  for (const t of ctlData.timers || []) {
    html += "<tr><td>" + esc(t.unit) + "</td><td>" + esc(t.next || "—") + "</td><td>" +
      (t.enabled ? "yes" : "no") + "</td><td>" + (t.active ? "yes" : "no") + "</td><td>" +
      (t.toggleable
        ? '<button type="button" class="askbtn" data-ctl-timer="' + esc(t.unit) + '" data-ctl-on="' + (t.active ? "0" : "1") + '"' + dis + ">" + (t.active ? "Turn off" : "Turn on") + "</button>"
        : badge("read-only")) + "</td></tr>";
  }
  html += "</table>";

  html += "<h3>Pipes — seat sampling (prepare → apply)</h3>";
  html += "<p class='kv'>Preparing records the intent and snapshots seats.json — it never touches the running seat. Applying (Actions tab) writes the temp, restarts only that seat, verifies health + process + a real completion, and auto-reverts on failure. Pinned seats — idx 0 history and the production deep seat, idx 8 — refuse outright.</p><div class='grid'>";
  for (const s of ctlData.seats_params || []) {
    let b = "<p class='kv'>Port <b>" + esc(s.port) + "</b> · current temp <b>" + esc(s.temp == null ? "—" : s.temp) + "</b></p>";
    if (s.pinned) b += "<p>" + badge(s.production ? "PRODUCTION — not board-editable" : "PINNED — not board-editable", true) + "</p>";
    else if (!s.has_temp) b += "<p class='kv'>No sampling temperature configured on this seat.</p>";
    else b += '<div class="askrow"><input type="text" id="ctlTemp-' + s.idx + '" placeholder="New temp (0.0–2.0)" style="max-width:220px">' +
              '<button type="button" data-ctl-param="' + s.idx + '"' + dis + ">Prepare temp change</button></div>";
    html += card("Seat " + s.idx + " · " + s.name, b);
  }
  html += "</div>";
  const ppreps = (ctlPrepared || []).filter(p => p.kind === "seat_params_prepare");
  if (ppreps.length) {
    html += "<p class='kv'>Prepared temp changes waiting: " + ppreps.map(p =>
      "<b>" + esc(p.id) + "</b> (seat " + esc(p.idx) + ": " + esc(p.old_temp) + " → " + esc(p.new_temp) + ")").join(" · ") +
      " — apply on the Actions tab.</p>";
  }

  html += "<h3>Propose-only — what this board does not write, and why</h3>";
  for (const p of ctlData.propose_only || []) {
    html += card(p.what, "<p class='kv'>" + esc(p.why) + "</p>", badge("propose-only", true));
  }
  return html;
}


/* ---------------- This machine — local control (browsermode5) ----------------
   The direct control board for THIS node (BM4 item 9 / M10):
   speakers, microphone, camera and the seat/loop units, acting
   on this machine through the local-control helper. House
   control further down stays the honest propose-only list. */
async function refreshLocal() {
  try {
    const r = await fetch("/api/local/state", { cache: "no-store" }).then(x => x.json());
    if (r.ok) localData = r;
  } catch (err) { /* keep last good render */ }
  if (activeTab === "control") render();
}

async function localRun(payload, label) {
  if (localBusy) return;
  localBusy = true;
  localMsg = "Running: " + label + "…";
  render();
  try {
    const r = await fetch("/api/local/control", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    }).then(x => x.json());
    localMsg = r.ok ? ("Done — " + (r.summary || label) + " (ledgered on the Changes tab)")
                    : ("Refused / failed: " + (r.error || "unknown"));
    if (r.ok) changesList = null;
  } catch (err) {
    localMsg = "The local-control backend did not answer (" + err + ").";
  }
  localBusy = false;
  refreshLocal();
  render();
}

function localSection() {
  const dis = localBusy ? " disabled" : "";
  let html = "<h3>This machine — speakers, mic, camera, units</h3>";
  if (localMsg) html += '<div class="alert"><h4>Local control</h4><p>' + esc(localMsg) + "</p></div>";
  if (!localData) {
    html += "<p class='kv'>Loading this machine's device state…</p>";
    return html;
  }
  const sp = localData.speakers || {}, mic = localData.mic || {},
        cam = localData.camera || {};
  html += "<div class='grid'>";
  let spb = "";
  if (sp.dummy_only) {
    spb += "<p class='kv'>Only a <b>dummy output</b> is present — no speaker device answered on this machine. The Setup tab's audio verdict says it in plain language, and audio-state.json carries the diagnostic record.</p>";
  } else {
    spb += "<p class='kv'>Speaker: <b>" + esc(sp.sink_name || "default sink") + "</b>" +
      (sp.volume != null ? " · volume <b>" + Math.round(sp.volume * 100) + "%</b>" : "") +
      (sp.muted ? " · <b>muted</b>" : "") + "</p>";
  }
  spb += '<div class="askrow"><input type="text" id="localVol" placeholder="Volume % (0–100)" style="max-width:200px">' +
         '<button type="button" data-local-vol' + dis + ">Set volume</button></div>" +
         '<p><button type="button" class="askbtn" data-local-mute' + dis + ">" +
         (sp.muted ? "Unmute speakers" : "Mute speakers") + "</button> " +
         '<button type="button" class="askbtn" data-local-tone' + dis + ">Play test tone</button></p>";
  html += card("Speakers", spb);
  html += card("Microphone",
    "<p class='kv'>State: <b>" + (mic.muted ? "muted" : "live") + "</b></p>" +
    '<p><button type="button" class="askbtn" data-local-micmute' + dis + ">" +
    (mic.muted ? "Unmute microphone" : "Mute microphone") + "</button></p>");
  const hasCam = (cam.devices || []).length > 0;
  html += card("Camera",
    hasCam
      ? "<p class='kv'>Device: <b>" + esc(cam.devices.join(", ")) + "</b><br>Snapshots land in <b>" + esc(cam.captures_dir || "") + "</b>.</p>" +
        '<p><button type="button" class="askbtn" data-local-snap' + dis + ">Take a snapshot</button></p>"
      : "<p class='kv'>No camera device on this machine right now (no /dev/video*). When one is plugged in, its snapshot button appears here.</p>");
  html += card("Units on this machine",
    "<p class='kv'>Restart the always-seat or the live loops — the two units a dashboard restart can fix. Anything else stays a terminal job.</p>" +
    '<p><button type="button" class="askbtn" data-local-restart="aicore-seat.service"' + dis + ">Restart the seat</button> " +
    '<button type="button" class="askbtn" data-local-restart="aicore-live-loops.service"' + dis + ">Restart the loops</button></p>");
  html += "</div>";
  return html;
}

/* ---------------- Setup (browsermode5, BM4 M11) ---------------- */
async function refreshSetup() {
  try {
    const r = await fetch("/api/setup", { cache: "no-store" }).then(x => x.json());
    if (r.ok) setupData = r;
  } catch (err) { /* keep last good render */ }
  if (activeTab === "setup") render();
}

async function testlinkAct(want) {
  if (testlinkBusy) return;
  testlinkBusy = true;
  testlinkMsg = (want ? "Turning Testing with Muse ON" : "Turning Testing with Muse OFF") + "…";
  render();
  try {
    const r = await fetch("/api/testlink", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled: want })
    }).then(x => x.json());
    if (r && r.ok) {
      testlinkMsg = "Testing with Muse is now " + (r.enabled ? "ON" : "OFF") + " (read back from test-link.json).";
      if (setupData) setupData.test_link = r;
    } else {
      testlinkMsg = "The toggle did not take: " + ((r && r.error) || "no answer from the backend");
    }
  } catch (err) {
    testlinkMsg = "The toggle did not take: the backend did not answer.";
  }
  testlinkBusy = false;
  render();
  refreshSetup();
}

function vSetup() {
  let html = "<h2>Setup — where things live on this machine</h2>" +
    srcLine("/var/lib/aicore/*.json, read live by the dashboard backend (/api/setup)");
  html += "<p>Every path, record and verdict the first-boot setup produced — the surface BM4 found missing (paths used to live only inside state files). Nothing here is a copy: the dashboard reads the same files the tools write.</p>";
  if (!setupData) { html += "<p class='kv'>Loading setup state…</p>"; return html; }
  const D = setupData, P = D.paths || {};
  html += "<div class='grid'>";
  html += card("Audio verdict", "<p>" + esc(D.audio_verdict || "") + "</p>",
    badge(D.audio && D.audio.named_sink ? "speakers work" : "see the verdict", !(D.audio && D.audio.named_sink)));
  const sr = D.setup_record || {};
  const srAge = sr.age_s == null ? "" :
    "<p class='kv'>Recorded <b>" + (sr.age_s < 3600 ? Math.max(1, Math.round(sr.age_s / 60)) + " min" : (sr.age_s / 3600).toFixed(1) + " h") + " ago</b>" +
    (sr.stale ? " — <b>history, not live status</b> (gate 19: a first-boot record never renders as current; live state is the card below)" : "") + "</p>";
  html += card("First-boot test record",
    "<p class='kv'>Overall: <b>" + (sr.overall_pass == null ? "not run yet" : (sr.overall_pass ? "PASS" : "FAIL — see the rows")) + "</b></p>" + srAge +
    (sr.checks || []).map(c => "<p class='kv'>" + (c.pass ? "✓" : "✗") + " " + esc(c.name) + "</p>").join(""),
    badge("setup-record.json"));
  const ln = D.live_now || {};
  const svc = ln.services || {};
  const svcRows = Object.entries(svc).map(([u, st]) =>
    "<p class='kv'>" + (st === "active" ? "✓" : "✗") + " " + esc(u) + " — " + esc(st) + "</p>").join("");
  html += card("Live now (re-probed)",
    "<p class='kv'>Probed <b>" + esc(ln.probed_at || "just now") + "</b> · seat: <b>" + (ln.seat_live ? "live" : "not answering") + "</b></p>" +
    (svcRows || "<p class='kv'>No service states in the probe.</p>") +
    "<p class='kv'>" + esc(ln.note || "") + "</p>",
    badge("live probe"));
  html += card("Network tier",
    "<p class='kv'>Mode: <b>" + esc((D.network_tier || {}).mode || "?") + "</b> · state: <b>" + esc((D.network_tier || {}).state || "?") + "</b></p><p class='kv'>" + esc((D.network_tier || {}).note || "") + "</p>");
  html += card("Kernel auto-update",
    "<p class='kv'>Enabled: <b>" + esc((D.kernel_update || {}).enabled != null ? String((D.kernel_update || {}).enabled) : "?") + "</b> · pending kernel: <b>" + esc((D.kernel_update || {}).pending_kernel || "none") + "</b></p>");
  const uw = D.update_window || {}, ra = D.reboot_announce || {};
  html += card("Reboot window",
    "<p class='kv'>Window: <b>" + esc(uw.window || "not recorded yet") + "</b> (" + esc(uw.source || "?") + ") — a kernel reboot happens only at this time, and is announced 2 hours ahead (desktop notification, this surface, and the assistant's <b>reboot</b> answer).</p>" +
    (ra.state === "announced" ? "<p class='kv'>⚠ <b>Reboot scheduled:</b> kernel " + esc(ra.pending_kernel || "") + " at <b>" + esc(ra.reboot_at || "") + "</b> (announced " + esc(ra.announced_ts || "") + ").</p>" : "<p class='kv'>No reboot currently announced.</p>") +
    "<p class='kv'>Change it in a terminal: <b>aicore-update-window set HH:MM</b> (ledgered on the Changes tab).</p>",
    badge("update-window.json"));
  const tl = D.test_link || {};
  if (tl.flavor === "test") {
    html += card("Testing with Muse — the Muse Test Link",
      "<p class='kv'>This is a <b>test build</b>: the Test Link lets Muse reach this machine over your tailnet for a test session (key-only SSH + the dashboard; nothing is exposed on the LAN or the public internet, and there is no default password).</p>" +
      "<p class='kv'>State: <b>" + (tl.enabled ? "ON" : "OFF") + "</b> · door: <b>" + esc(tl.serve_state || "not started") + "</b> · Tailscale: <b>" + esc(tl.tailscale_backend || "?") + "</b>" + (tl.tailnet_ip ? " · " + esc(tl.tailnet_ip) + ":" + esc(String(tl.port || "")) : "") + " (build " + esc(tl.build_id || "?") + ", set " + esc(tl.source || "?") + ").</p>" +
      (testlinkMsg ? "<p class='kv'>" + esc(testlinkMsg) + "</p>" : "") +
      '<p><button type="button" class="askbtn" data-testlink-toggle="' + (tl.enabled ? "off" : "on") + '"' + (testlinkBusy ? " disabled" : "") + ">" + (tl.enabled ? "Turn OFF Testing with Muse" : "Turn ON Testing with Muse") + "</button></p>" +
      "<p class='kv'>The same toggle lives in a terminal: <b>aicore-test-link on|off</b>. On a production build this card — and the door — do not exist.</p>",
      badge("test-link.json"));
  }
  const ho = D.ha_onboarding || {};
  if (ho.what_was_done) {
    html += card("Home Assistant — how it got here",
      (ho.what_was_done || []).map(s => "<p class='kv'>" + esc(s) + "</p>").join("") +
      "<p class='kv'><b>Your steps:</b></p>" +
      (ho.your_steps || []).map(s => "<p class='kv'>• " + esc(s) + "</p>").join("") +
      "<p class='kv'>" + esc(ho.version_receipt || "") + "</p>",
      badge("ha-onboarding.json"));
  }
  html += card("Frontier API",
    "<p class='kv'>Provider: <b>" + esc((D.api || {}).provider || "none set") + "</b> · key: <b>" + ((D.api || {}).key_present ? "set (stored 0600)" : "not set") + "</b></p>" +
    '<p><button type="button" class="askbtn" data-tab="api">Open the API tab</button></p>');
  html += "</div><h3>Paths</h3><table><tr><th>What</th><th>Where</th></tr>" +
    Object.entries(P).map(([k, v]) => "<tr><td>" + esc(k.replace(/_/g, " ")) + "</td><td class='kv'>" + esc(v) + "</td></tr>").join("") +
    "</table>";
  html += "<p class='kv'>Loop sizing lives in loopconfig.json — change it with <b>aicore-adjust</b> in a terminal (it snapshots first and ledgers every change), or from the Herdr window's Help &amp; Adjust tab. Setup choices made at the greeter stay adjustable afterwards; nothing here is one-way.</p>";
  html += expansionFormsHTML();
  return html;
}

/* ---------------- Planner — calendar + reminders (browsermode5, BM4 item 10) ---------------- */
async function refreshPlanner() {
  try {
    const r = await fetch("/api/planner", { cache: "no-store" }).then(x => x.json());
    if (r.ok) planData = r;
  } catch (err) { /* keep last good render */ }
  if (activeTab === "planner") render();
}

async function planAct(payload, label) {
  if (planBusy) return;
  planBusy = true;
  planMsg = label + "…";
  render();
  try {
    const r = await fetch("/api/planner", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    }).then(x => x.json());
    if (r.ok) { planData = r; planMsg = "Saved — this machine's planner only; nothing leaves this box."; }
    else planMsg = "Refused: " + (r.error || "unknown");
  } catch (err) {
    planMsg = "The planner backend did not answer (" + err + ").";
  }
  planBusy = false;
  render();
}

async function expandLoad() {
  if (EXP || expBusy) return;
  try {
    EXP = await fetch("/api/expand", { cache: "no-store" }).then(x => x.json());
    render();
  } catch (e) { /* the forms render their loading state */ }
}

async function expandAct(body, label) {
  if (expBusy) return;
  expBusy = true;
  expMsg = "Working: " + label + "…";
  render();
  try {
    const r = await fetch("/api/expand", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    }).then(x => x.json());
    expMsg = r.ok ? ("Done — " + (r.summary || label) + " (ledgered on the Changes tab)")
                  : ("Refused / failed: " + (r.error || "unknown"));
    if (r.ok) { EXP = null; changesList = null; expandLoad(); }
  } catch (err) {
    expMsg = "The expansion backend did not answer (" + err + ").";
  }
  expBusy = false;
  render();
}

async function frigateEnroll() {
  if (expBusy) return;
  const n = document.getElementById("fgCamName"), p = document.getElementById("fgCamPath");
  expBusy = true;
  expMsg = "Enrolling the camera in this node's Frigate (config regenerated, Frigate restarts)…";
  render();
  try {
    const r = await fetch("/api/local/frigate-camera", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: n ? n.value : "", path: p ? p.value : "" })
    }).then(x => x.json());
    expMsg = r.ok ? ("Done — " + (r.summary || "camera enrolled") + " (ledgered on the Changes tab)")
                  : ("Refused / failed: " + (r.error || "unknown"));
    if (r.ok) { EXP = null; changesList = null; expandLoad(); refreshNow(); }
  } catch (err) {
    expMsg = "The local-control backend did not answer (" + err + ").";
  }
  expBusy = false;
  render();
}

function expMsgHTML() {
  return expMsg ? "<p class='kv' style='margin:10px 0'><b>" + esc(expMsg) + "</b></p>" : "";
}

/* The Setup tab's Expansion section: the add/adjust forms for
   devices, A/V paths, the mic-watch loop and voice commands.
   Frigate camera enrollment lives on the Frigate tab and the
   external doors on their own tabs (each tab carries its own
   add path — the 2026-12-10 expansion spec). */
function expansionFormsHTML() {
  expandLoad();
  let h = "<h3>Expansion — grow this machine from here</h3>" +
    "<p class='kv'>Every addition lands in this machine's own state with a change-ledger entry — no hand-edited files. Frigate cameras enroll on the Frigate tab; external Frigate / Home Assistant doors are set on their own tabs.</p>" +
    expMsgHTML();
  if (!EXP) { h += "<p class='kv'>Loading expansion state…</p>"; return h; }
  const devs = (EXP.devices || []).map(d =>
    "<p class='kv'>" + esc(d.kind) + ": <b>" + esc(d.ref) + "</b>" +
    (d.label ? " — " + esc(d.label) : "") + "</p>").join("");
  const paths = (EXP.av_paths || []).map(d =>
    "<p class='kv'>" + esc(d.kind) + ": <b>" + esc(d.ref) + "</b>" +
    (d.purpose ? " — " + esc(d.purpose) : "") + "</p>").join("");
  h += "<div class='grid'>" +
    card("Add a device",
      "<p class='kv'>Devices on this node now:</p>" + (devs || "<p class='kv'>none added yet</p>") +
      "<p><select id='expDevKind'><option>camera</option><option>microphone</option><option>speaker</option><option>other</option></select> " +
      "<input id='expDevRef' size='26' placeholder='/dev/video0 or rtsp://…'> " +
      "<input id='expDevLabel' size='14' placeholder='label (optional)'></p>" +
      "<p><button type='button' class='askbtn' data-exp-device>Add device</button></p>") +
    card("Add an audio / video path",
      "<p class='kv'>Paths the loops record from:</p>" + (paths || "<p class='kv'>none added yet — the loops use the devices the install found</p>") +
      "<p><select id='expPathKind'><option>video</option><option>audio</option></select> " +
      "<input id='expPathRef' size='26' placeholder='/dev/video1 or http://…/stream'> " +
      "<input id='expPathPurpose' size='14' placeholder='purpose (optional)'></p>" +
      "<p><button type='button' class='askbtn' data-exp-avpath>Add path</button></p>") +
    card("Mic-watch loop",
      "<p class='kv'>State: <b>" + (EXP.mic_watch && EXP.mic_watch.enabled ? "ON — ambient audio segments are kept and queued for transcription" : "off") + "</b></p>" +
      "<p class='kv'>" + esc((EXP.mic_watch || {}).note || "") + "</p>" +
      "<p><button type='button' class='askbtn' data-exp-micwatch='" + (EXP.mic_watch && EXP.mic_watch.enabled ? "off" : "on") + "'>" +
      (EXP.mic_watch && EXP.mic_watch.enabled ? "Turn mic-watch off" : "Turn mic-watch on") + "</button></p>",
      badge("a loop you adopt, not a default")) +
    card("Voice commands",
      "<p class='kv'>Saying a registered phrase — to the Ask box or the floor — runs its action:</p>" +
      ((EXP.commands || []).map(c =>
        "<p class='kv'>“" + esc(c.phrase) + "” → <b>" + esc(c.action) + "</b></p>").join("") ||
        "<p class='kv'>none registered yet</p>") +
      "<p><input id='expCmdPhrase' size='20' placeholder='phrase, e.g. take a picture'> " +
      "<select id='expCmdAction'>" +
      (EXP.command_actions || []).map(a => "<option>" + esc(a) + "</option>").join("") +
      "</select></p>" +
      "<p><button type='button' class='askbtn' data-exp-command>Register command</button></p>" +
      "<p><input id='expFirePhrase' size='20' placeholder='phrase to run now'> " +
      "<button type='button' class='askbtn' data-exp-fire>Run it</button></p>") +
    "</div>";
  return h;
}

function vPlanner() {
  let html = "<h2>Planner — this machine's calendar + reminders</h2>" +
    srcLine("/var/lib/aicore/planner.json via /api/planner — local only");
  html += "<p>A simple local calendar and reminder list that live on this machine. (Your household calendars ride your usual accounts and connectors — this one is the node's own, and it works with the network unplugged.)</p>";
  if (planMsg) html += '<div class="alert"><h4>Planner</h4><p>' + esc(planMsg) + "</p></div>";
  if (!planData) { html += "<p class='kv'>Loading the planner…</p>"; return html; }
  const dis = planBusy ? " disabled" : "";
  const evs = (planData.events || []).slice().sort((a, b) => (a.date || "").localeCompare(b.date || ""));
  const rems = (planData.reminders || []).slice().sort((a, b) => (a.due || "").localeCompare(b.due || ""));
  const now = new Date();
  const ym = now.toISOString().slice(0, 7);
  const byDay = {};
  for (const e of evs) (byDay[e.date] = byDay[e.date] || []).push(e.title);
  const y = now.getFullYear(), m = now.getMonth();
  const first = new Date(y, m, 1).getDay(), days = new Date(y, m + 1, 0).getDate();
  let grid = "<table><tr><th>Su</th><th>Mo</th><th>Tu</th><th>We</th><th>Th</th><th>Fr</th><th>Sa</th></tr><tr>";
  for (let i = 0; i < first; i++) grid += "<td></td>";
  for (let d = 1; d <= days; d++) {
    const key = ym + "-" + String(d).padStart(2, "0");
    const has = byDay[key];
    grid += "<td" + (has ? " style='background:var(--panel)'" : "") + "><b>" + d + "</b>" +
      (has ? "<br><span class='kv'>" + has.map(esc).join("<br>") + "</span>" : "") + "</td>";
    if ((first + d) % 7 === 0 && d < days) grid += "</tr><tr>";
  }
  grid += "</tr></table>";
  html += "<h3>" + now.toLocaleString(undefined, { month: "long", year: "numeric" }) + "</h3>" + grid;
  html += "<h3>Events</h3>";
  if (!evs.length) html += "<p class='kv'>No events yet — add one below.</p>";
  for (const e of evs) {
    html += card(e.date + " — " + e.title,
      (e.note ? "<p class='kv'>" + esc(e.note) + "</p>" : "") +
      '<p><button type="button" class="askbtn" data-plan-del="' + esc(e.id) + '"' + dis + ">Delete</button></p>");
  }
  html += '<div class="askrow"><input type="date" id="planEvDate"><input type="text" id="planEvTitle" placeholder="Event title"><button type="button" data-plan-ev' + dis + ">Add event</button></div>";
  html += "<h3>Reminders</h3>";
  if (!rems.length) html += "<p class='kv'>No reminders yet.</p>";
  const nowIso = now.toISOString().slice(0, 16);
  for (const r of rems) {
    const due = r.due && r.due <= nowIso && !r.done;
    html += card(r.text,
      "<p class='kv'>Due: <b>" + esc(r.due || "whenever") + "</b>" + (r.done ? " · done" : (due ? " · <b>DUE NOW</b>" : "")) + "</p>" +
      '<p>' + (r.done ? "" : '<button type="button" class="askbtn" data-plan-done="' + esc(r.id) + '"' + dis + ">Mark done</button> ") +
      '<button type="button" class="askbtn" data-plan-del="' + esc(r.id) + '"' + dis + ">Delete</button></p>",
      badge(r.done ? "done" : (due ? "due" : "pending"), due));
  }
  html += '<div class="askrow"><input type="text" id="planRemText" placeholder="Remind me to…"><input type="datetime-local" id="planRemDue"><button type="button" data-plan-rem' + dis + ">Add reminder</button></div>";
  return html;
}

/* ---------------- API — frontier provider key (browsermode5, BM4 item 2) ---------------- */
async function refreshApi() {
  try {
    const r = await fetch("/api/apiconfig", { cache: "no-store" }).then(x => x.json());
    if (r.ok) apiData = r;
  } catch (err) { /* keep last good render */ }
  if (activeTab === "api") render();
}

async function apiSave() {
  if (apiBusy) return;
  const prov = (document.getElementById("apiProv") || {}).value || "";
  const model = (document.getElementById("apiModel") || {}).value || "";
  apiBusy = true;
  apiMsg = "Saving…";
  render();
  try {
    const r = await fetch("/api/apiconfig", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider: prov, model, key: apiKeyDraft })
    }).then(x => x.json());
    apiMsg = r.ok ? "Saved. The deep tier now escalates to " + prov + " for hard questions; the local seat stays the floor. The key itself is never shown again — only that it is set."
                  : "Refused: " + (r.error || "unknown");
    if (r.ok) { apiKeyDraft = ""; apiData = null; }
  } catch (err) {
    apiMsg = "The API backend did not answer (" + err + ").";
  }
  apiBusy = false;
  refreshApi();
  render();
}

async function apiClear() {
  if (apiBusy || !apiData) return;
  apiBusy = true;
  apiMsg = "Removing the key…";
  render();
  try {
    const r = await fetch("/api/apiconfig", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider: apiData.provider || "anthropic", clear: true })
    }).then(x => x.json());
    apiMsg = r.ok ? "Key removed. Asks stay on this machine (local seat + web fallback) until you set a new one."
                  : "Refused: " + (r.error || "unknown");
    if (r.ok) apiData = null;
  } catch (err) {
    apiMsg = "The API backend did not answer (" + err + ").";
  }
  apiBusy = false;
  refreshApi();
  render();
}

function vApi() {
  let html = "<h2>API — a frontier key, when you want one</h2>" +
    srcLine("/var/lib/aicore/api-config.json (mode 0600) via /api/apiconfig — the key is write-only from this page");
  html += "<p>The local model on this machine answers first and stays the floor — it works with no key and no network. If you paste a <b>frontier provider key</b> here, the <b>deep tier</b> escalates hard questions to that provider, and answers say which brain answered. The key is stored <b>on this machine only</b>, in a file only the dashboard service can read (mode 0600); this page can set or remove it but can never read it back.</p>";
  if (apiMsg) html += '<div class="alert"><h4>API desk</h4><p>' + esc(apiMsg) + "</p></div>";
  if (!apiData) { html += "<p class='kv'>Loading API state…</p>"; return html; }
  const dis = apiBusy ? " disabled" : "";
  const provs = apiData.providers || {};
  html += "<div class='grid'>";
  html += card("Current state",
    "<p class='kv'>Provider: <b>" + esc(apiData.provider || "none") + "</b><br>Key: <b>" +
    (apiData.key_present ? "set — deep tier escalates when asked" : "not set — everything stays local") + "</b>" +
    (apiData.model ? "<br>Model: <b>" + esc(apiData.model) + "</b>" : "") + "</p>");
  let form = '<p><label>Provider<br><select id="apiProv">' +
    Object.entries(provs).map(([k, v]) =>
      '<option value="' + esc(k) + '"' + (apiData.provider === k ? " selected" : "") + ">" +
      esc(v.label) + " (default model: " + esc(v.model) + ")</option>").join("") +
    "</select></label></p>" +
    '<p><label>Model (optional — blank uses the provider default)<br>' +
    '<input type="text" id="apiModel" placeholder="provider default" value="' + esc(apiData.model || "") + '"></label></p>' +
    '<p><label>API key<br><input type="password" id="apiKey" placeholder="' +
    (apiData.key_present ? "a key is set — paste to replace it" : "paste your key") +
    '" autocomplete="off"></label></p>' +
    '<p><button type="button" class="askbtn" data-api-save' + dis + ">Save key</button>" +
    (apiData.key_present ? ' <button type="button" class="askbtn" data-api-clear' + dis + ">Remove key</button>" : "") + "</p>" +
    "<p class='kv'>Saving with the key box empty keeps the key already stored for that provider.</p>";
  html += card("Set a provider key", form);
  html += "</div>";
  html += "<p class='kv'>How the router treats it: quick asks stay on the local seat; a Deep ask — or a question the seat declines — goes to your provider; if that fails too, the web fallback answers with sources. Every reply is labeled with the brain that actually answered.</p>";
  return html;
}

/* ---------------- Dictation (browsermode5, BM4 item 10) ---------------- */
let dictRec = null, dictChunks = [], dictOn = false;
async function dictateToggle() {
  if (dictOn && dictRec) { dictRec.stop(); return; }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    dictChunks = [];
    dictRec = new MediaRecorder(stream);
    dictRec.ondataavailable = e => { if (e.data.size) dictChunks.push(e.data); };
    dictRec.onstop = async () => {
      dictOn = false;
      stream.getTracks().forEach(t => t.stop());
      const blob = new Blob(dictChunks, { type: "audio/webm" });
      const b64 = await new Promise(res => {
        const fr = new FileReader();
        fr.onload = () => res(String(fr.result).split(",")[1]);
        fr.readAsDataURL(blob);
      });
      try {
        const r = await fetch("/api/dictate", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ audio_b64: b64 })
        }).then(x => x.json());
        if (r.ok && r.text) { askDraft = r.text; }
        else askLog.push({ who: "AI Core", text: r.error || "Dictation did not answer.", notes: [] });
      } catch (err) {
        askLog.push({ who: "AI Core", text: "Dictation backend did not answer (" + err + ").", notes: [] });
      }
      render();
    };
    dictRec.start();
    dictOn = true;
    render();
  } catch (err) {
    askLog.push({ who: "AI Core", text: "The microphone did not open (" + err + ").", notes: [] });
    render();
  }
}

/* ---------------- Dispatch + boot ---------------- */
const VIEWS = {
  overview: vOverview, pipes: vPipes, router: vRouter, seats: vSeats,
  deltas: vDeltas, files: vFiles, frigate: vFrigate, home: vHome,
  tiers: vTiers, usage: vUsage, build: vBuild, sops: vSops, rules: vRules,
  actions: vActions, control: vControl, personalize: vPersonalize, ask: vAsk, explainer: vExplainer, gate: vGate,
  changes: vChanges, api: vApi, setup: vSetup, planner: vPlanner
};

function render() {
  const nav = document.getElementById("tabs");
  nav.innerHTML = TABS.map(([id, label]) =>
    '<button type="button" data-tab="' + id + '"' +
    (activeTab === id ? ' class="on"' : "") + ">" + label + "</button>").join("");
  const onBtn = nav.querySelector("button.on");
  if (onBtn && window.innerWidth <= 700) {
    /* Center the active pill inside the strip by scrolling the
       strip itself -- never the page (scrollIntoView jumped the
       whole page past the header on load). */
    nav.scrollLeft = Math.max(0, onBtn.offsetLeft -
      (nav.clientWidth - onBtn.offsetWidth) / 2);
  }
  const main = document.getElementById("main");
  if (!S || !T) {
    main.innerHTML = "<section class='on'><h2>Loading…</h2><p class='kv'>Waiting for the collectors.</p></section>";
    return;
  }
  main.innerHTML = "<section class='on'>" + VIEWS[activeTab]() + "</section>";
  const tsRaw = T.ts || S.ts || "";
  let ageTxt = "";
  const tms = Date.parse(tsRaw);
  if (!isNaN(tms)) {
    const mins = Math.max(0, Math.round((Date.now() - tms) / 60000));
    ageTxt = mins <= 0 ? " · updated just now"
      : mins === 1 ? " · updated 1m ago"
      : " · updated " + mins + "m ago";
  }
  document.getElementById("updated").textContent =
    "Live state as of " + (tsRaw || "?") + ageTxt + " · host " + location.hostname +
    " · AI Core dashboard";
  const ts = document.getElementById("termSearch");
  if (ts) {
    ts.addEventListener("input", () => {
      const q = ts.value.toLowerCase();
      document.querySelectorAll(".term").forEach(el => {
        el.style.display = el.dataset.term.includes(q) ? "" : "none";
      });
    });
  }
  const ai = document.getElementById("askInput");
  if (ai) {
    ai.addEventListener("input", () => { askDraft = ai.value; });
    refreshSeat();
  }
  const oi = document.getElementById("oneInput");
  if (oi) oi.addEventListener("input", () => { oneDraft = oi.value; });
  const si = document.getElementById("searchInput");
  if (si) si.addEventListener("input", () => { searchDraft = si.value; });
  const semi = document.getElementById("semInput");
  if (semi) semi.addEventListener("input", () => { semDraft = semi.value; });
  const et = document.getElementById("editText");
  if (et) et.addEventListener("input", () => {
    if (editState) editState.draft = et.value;
  });
  const sm = document.getElementById("seatModel");
  if (sm) sm.addEventListener("input", () => {
    if (seatPrep) seatPrep.model = sm.value;
  });
  if (activeTab === "changes" && !changesList) refreshChanges();
  if (activeTab === "actions" && !actData) refreshActions();
  if (activeTab === "control" && !ctlData) refreshControl();
  if (activeTab === "control" && !localData) refreshLocal();
  if (activeTab === "personalize" && !perData) refreshPersonalize();
  if (activeTab === "gate" && !gateData) refreshGate();
  if (activeTab === "api" && !apiData) refreshApi();
  if (activeTab === "setup" && !setupData) refreshSetup();
  if (activeTab === "planner" && !planData) refreshPlanner();
  const ak = document.getElementById("apiKey");
  if (ak) ak.addEventListener("input", () => { apiKeyDraft = ak.value; });
}

document.addEventListener("click", (e) => {
  const tb = e.target.closest("[data-tab]");
  if (tb) { tabScroll[activeTab] = window.scrollY; activeTab = tb.dataset.tab; render(); window.scrollTo(0, tabScroll[activeTab] || 0); return; }
  const ge = e.target.closest("[data-gate-edit]");
  if (ge) { gateEditId = ge.dataset.gateEdit; gateMsg = ""; render(); return; }
  const gx = e.target.closest("[data-gate-cancel]");
  if (gx) { gateEditId = null; render(); return; }
  const gs = e.target.closest("[data-gate-save]");
  if (gs) { gateSave(gs.dataset.gateSave); return; }
  const nb = e.target.closest("[data-nest]");
  if (nb) { sopNest = nb.dataset.nest; render(); return; }
  const fb = e.target.closest("[data-fg]");
  if (fb) { fileGroup = fb.dataset.fg; render(); return; }
  if (e.target.id === "refreshBtn") { refreshNow(); return; }
  if (e.target.id === "themeBtn") {
    const html = document.documentElement;
    html.dataset.theme = html.dataset.theme === "dark" ? "light" : "dark";
  }
  const at = e.target.closest("[data-ask-tier]");
  if (at) { askTier = at.dataset.askTier; render(); return; }
  if (e.target.closest("[data-ask-send]")) { askSend(); return; }
  if (e.target.closest("[data-dictate]")) { dictateToggle(); return; }
  if (e.target.closest("[data-api-save]")) { apiSave(); return; }
  if (e.target.closest("[data-api-clear]")) { apiClear(); return; }
  const lv = e.target.closest("[data-local-vol]");
  if (lv) { const inp = document.getElementById("localVol");
    localRun({ action: "set_volume", value: inp ? inp.value : "" }, "set speaker volume"); return; }
  if (e.target.closest("[data-local-mute]")) { localRun({ action: "toggle_mute", target: "sink" }, "toggle speaker mute"); return; }
  if (e.target.closest("[data-local-micmute]")) { localRun({ action: "toggle_mute", target: "source" }, "toggle microphone mute"); return; }
  if (e.target.closest("[data-local-tone]")) { localRun({ action: "test_tone" }, "play the test tone"); return; }
  if (e.target.closest("[data-local-snap]")) { localRun({ action: "camera_snapshot" }, "take a camera snapshot"); return; }
  const lr = e.target.closest("[data-local-restart]");
  if (lr) { localRun({ action: "service_restart", unit: lr.dataset.localRestart }, "restart " + lr.dataset.localRestart); return; }
  const tlt = e.target.closest("[data-testlink-toggle]");
  if (tlt) { testlinkAct(tlt.dataset.testlinkToggle === "on"); return; }
  if (e.target.closest("[data-plan-ev]")) {
    const d = document.getElementById("planEvDate"), t = document.getElementById("planEvTitle");
    planAct({ action: "add_event", date: d ? d.value : "", title: t ? t.value : "" }, "Adding the event"); return; }
  if (e.target.closest("[data-plan-rem]")) {
    const t = document.getElementById("planRemText"), d = document.getElementById("planRemDue");
    planAct({ action: "add_reminder", text: t ? t.value : "", due: d ? d.value.replace("T", " ") : "" }, "Adding the reminder"); return; }
  if (e.target.closest("[data-exp-device]")) {
    const k = document.getElementById("expDevKind"), r = document.getElementById("expDevRef"), l = document.getElementById("expDevLabel");
    expandAct({ action: "add_device", kind: k ? k.value : "", ref: r ? r.value : "", label: l ? l.value : "" }, "adding the device"); return; }
  if (e.target.closest("[data-exp-avpath]")) {
    const k = document.getElementById("expPathKind"), r = document.getElementById("expPathRef"), p = document.getElementById("expPathPurpose");
    expandAct({ action: "add_av_path", kind: k ? k.value : "", ref: r ? r.value : "", purpose: p ? p.value : "" }, "adding the path"); return; }
  const mw = e.target.closest("[data-exp-micwatch]");
  if (mw) { expandAct({ action: "set_mic_watch", enabled: mw.dataset.expMicwatch === "on" }, "setting the mic-watch loop"); return; }
  if (e.target.closest("[data-exp-command]")) {
    const p = document.getElementById("expCmdPhrase"), a = document.getElementById("expCmdAction");
    expandAct({ action: "add_command", phrase: p ? p.value : "", command_action: a ? a.value : "" }, "registering the voice command"); return; }
  if (e.target.closest("[data-exp-fire]")) {
    const p = document.getElementById("expFirePhrase");
    expandAct({ action: "fire_command", phrase: p ? p.value : "" }, "running the phrase"); return; }
  if (e.target.closest("[data-frigate-enroll]")) { frigateEnroll(); return; }
  if (e.target.closest("[data-exp-frigate-ext]")) {
    const u = document.getElementById("fgExtUrl");
    expandAct({ action: "set_frigate", url: u ? u.value : "" }, "setting the external Frigate door"); return; }
  if (e.target.closest("[data-exp-frigate-clear]")) {
    expandAct({ action: "set_frigate", url: "" }, "clearing the external Frigate door"); return; }
  if (e.target.closest("[data-exp-ha-ext]")) {
    const u = document.getElementById("haExtUrl"), t = document.getElementById("haExtToken");
    expandAct({ action: "set_ha", url: u ? u.value : "", token: t ? t.value : "" }, "setting the external Home Assistant door"); return; }
  if (e.target.closest("[data-exp-ha-clear]")) {
    expandAct({ action: "set_ha", url: "" }, "clearing the external Home Assistant door"); return; }
  const pd = e.target.closest("[data-plan-done]");
  if (pd) { planAct({ action: "done_reminder", id: pd.dataset.planDone }, "Marking the reminder done"); return; }
  const px = e.target.closest("[data-plan-del]");
  if (px) { planAct({ action: "delete", id: px.dataset.planDel }, "Deleting"); return; }
  if (e.target.closest("[data-one-btn]")) { oneGo(); return; }
  if (e.target.closest("[data-search-btn]")) { searchGo(); return; }
  if (e.target.closest("[data-sem-btn]")) { semGo(); return; }
  const sn = e.target.closest("[data-semnav]");
  if (sn) {
    tabScroll[activeTab] = window.scrollY;
    activeTab = sn.dataset.tab; render();
    if (sn.dataset.term) {
      const tsx = document.getElementById("termSearch");
      if (tsx) {
        tsx.value = sn.dataset.term;
        tsx.dispatchEvent(new Event("input"));
      }
    }
    window.scrollTo(0, tabScroll[activeTab] || 0); return;
  }
  const ab = e.target.closest("[data-ask-about]");
  if (ab) { askAbout(Number(ab.dataset.askAbout)); return; }
  const en = e.target.closest("[data-edit-note]");
  if (en) { startNoteEdit(en.dataset.editNote); return; }
  const ed = e.target.closest("[data-edit-doc]");
  if (ed) { startDocEdit(ed.dataset.editDoc); return; }
  if (e.target.closest("[data-edit-apply]")) { applyEdit(); return; }
  if (e.target.closest("[data-edit-cancel]")) {
    editState = null; render(); return;
  }
  const rv = e.target.closest("[data-revert]");
  if (rv) { doRevert(rv.dataset.revert); return; }
  const aa = e.target.closest("[data-act-apply]");
  if (aa) { actRun("seat_swap_apply", { prepared_id: aa.dataset.actApply }); return; }
  const ap = e.target.closest("[data-act-apply-params]");
  if (ap) { actRun("seat_params_apply", { prepared_id: ap.dataset.actApplyParams }); return; }
  const ar = e.target.closest("[data-act-run]");
  if (ar) {
    const a = ar.dataset.actRun, p = {};
    if (a === "announce") {
      p.where = (document.getElementById("actAnnWhere") || {}).value;
      p.text = (document.getElementById("actAnnText") || {}).value || "";
    } else if (a === "snapshot") {
      p.cam = (document.getElementById("actSnapCam") || {}).value;
    } else if (a === "lights") {
      p.op = (document.getElementById("actLightsOp") || {}).value;
      p.room = (document.getElementById("actLightsRoom") || {}).value || "";
    } else if (a === "service_start") {
      p.unit = (document.getElementById("actSvcUnit") || {}).value;
    }
    actRun(a, p);
    return;
  }
  const cd = e.target.closest("[data-ctl-dev]");
  if (cd) { ctlRun("device", { entity_id: cd.dataset.ctlDev, op: cd.dataset.ctlOp }, cd.dataset.ctlDev + " " + cd.dataset.ctlOp); return; }
  const cb = e.target.closest("[data-ctl-bright]");
  if (cb) {
    const v = (document.getElementById("ctlB-" + cb.dataset.ctlI) || {}).value;
    ctlRun("device", { entity_id: cb.dataset.ctlBright, op: "brightness", value: Number(v) }, cb.dataset.ctlBright + " brightness " + v + "%");
    return;
  }
  const cv = e.target.closest("[data-ctl-vol]");
  if (cv) {
    const v = (document.getElementById("ctlV-" + cv.dataset.ctlI) || {}).value;
    ctlRun("device", { entity_id: cv.dataset.ctlVol, op: "volume", value: Number(v) }, cv.dataset.ctlVol + " volume " + v + "%");
    return;
  }
  const ca = e.target.closest("[data-ctl-auto]");
  if (ca) { ctlRun("automation", { entity_id: ca.dataset.ctlAuto, on: ca.dataset.ctlOn === "1" }, ca.dataset.ctlAuto + " toggle"); return; }
  const ct = e.target.closest("[data-ctl-timer]");
  if (ct) { ctlRun("timer", { unit: ct.dataset.ctlTimer, on: ct.dataset.ctlOn === "1" }, ct.dataset.ctlTimer + " toggle"); return; }
  const crc = e.target.closest("[data-ctl-rem-create]");
  if (crc) {
    const t = (document.getElementById("ctlRemText") || {}).value || "";
    ctlRun("reminder", { op: "create", text: t }, "new reminder");
    return;
  }
  const crx = e.target.closest("[data-ctl-rem-cancel]");
  if (crx) { ctlRun("reminder", { op: "cancel", id: crx.dataset.ctlRemCancel }, "cancel reminder " + crx.dataset.ctlRemCancel); return; }
  if (e.target.closest("[data-ctl-announce]")) {
    actRun("announce", {
      where: (document.getElementById("ctlAnnWhere") || {}).value,
      text: (document.getElementById("ctlAnnText") || {}).value || ""
    });
    return;
  }
  const cp = e.target.closest("[data-ctl-param]");
  if (cp) { ctlParamPrepare(cp.dataset.ctlParam); return; }
  const sp = e.target.closest("[data-seat-prep]");
  if (sp) {
    seatPrep = { idx: Number(sp.dataset.seatPrep),
                 name: sp.dataset.seatName, model: "", msg: "" };
    render(); return;
  }
  if (e.target.closest("[data-seat-go]")) { seatGo(); return; }
  if (e.target.closest("[data-seat-cancel]")) {
    seatPrep = null; render(); return;
  }
  const pb = e.target.closest("[data-per-bool]");
  if (pb) {
    perPost("/api/personalize/knob",
      { key: pb.dataset.perBool, value: pb.dataset.val === "true",
        tab: "personalize" },
      pb.dataset.perBool);
    return;
  }
  const pa = e.target.closest("[data-per-apply]");
  if (pa) {
    const inp = document.getElementById("perK-" + pa.dataset.i);
    perPost("/api/personalize/knob",
      { key: pa.dataset.perApply, value: inp ? inp.value : "",
        tab: "personalize" },
      pa.dataset.perApply);
    return;
  }
  const pm = e.target.closest("[data-per-md]");
  if (pm) {
    const ta = document.getElementById("perMd-" + pm.dataset.i);
    perPost("/api/change/apply",
      { tab: "personalize", target: pm.dataset.perMd,
        content: ta ? ta.value : "" },
      "save " + pm.dataset.perMd);
    return;
  }
  if (e.target.closest("[data-per-bank]")) {
    perPost("/api/personalize/bank", {}, "memory bank run");
    return;
  }
  const pai = e.target.closest("[data-per-apply-item]");
  if (pai) {
    perPost("/api/personalize/item",
      { proposal_id: pai.dataset.pid,
        item_id: pai.dataset.perApplyItem, op: "apply" },
      "apply " + pai.dataset.perApplyItem);
    return;
  }
  const pdi = e.target.closest("[data-per-dismiss]");
  if (pdi) {
    perPost("/api/personalize/item",
      { proposal_id: pdi.dataset.pid,
        item_id: pdi.dataset.perDismiss, op: "dismiss" },
      "dismiss " + pdi.dataset.perDismiss);
    return;
  }
  if (e.target.closest("[data-per-gw]")) {
    if (window.confirm("Restart hermes-gateway.service now? "
        + "Knob and memory changes take effect as it comes "
        + "back. The preflight must be clear or the restart "
        + "is refused.")) {
      perPost("/api/personalize/gateway",
        { op: "restart", confirm: "restart-gateway" },
        "gateway restart");
    }
    return;
  }
});


/* ---------------- Personalize (2026-12-03) ---------------- */
async function refreshPersonalize() {
  try {
    const r = await fetch("/api/personalize", { cache: "no-store" }).then(x => x.json());
    if (r.ok) perData = r;
  } catch (err) { /* keep last good render */ }
  if (activeTab === "personalize") render();
}

async function perPost(url, body, label) {
  if (perBusy) return;
  perBusy = true;
  perMsg = "Working: " + label + "…";
  render();
  try {
    const r = await fetch(url, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {})
    }).then(x => x.json());
    perMsg = r.ok
      ? "Landed" + ((r.change || {}).id ? " and ledgered as change " + r.change.id : "") +
        ((r.change || {}).summary ? " — " + r.change.summary : "") +
        (r.state ? " — item " + r.state : "")
      : "Refused / failed: " + (r.error || "unknown");
    if (r.ok) { changesList = null; perData = null; }
  } catch (err) {
    perMsg = "The personalize backend did not answer (" + err + ").";
  }
  perBusy = false;
  refreshPersonalize();
  render();
}

function perKnobCard(k, i) {
  const dis = perBusy ? " disabled" : "";
  let b = "<p class='kv'>" + esc(k.plain) + "</p>";
  if (k.warn) b += "<p class='kv'><i>" + esc(k.warn) + "</i></p>";
  b += "<p class='kv'>Now: <b>" + esc(String(k.value)) + "</b></p>";
  if (k.type === "bool") {
    const target = !(k.value === true);
    b += '<p><button type="button" class="askbtn" data-per-bool="' + esc(k.key) +
         '" data-val="' + (target ? "true" : "false") + '"' + dis + ">" +
         (target ? "Enable" : "Disable") + "</button></p>";
  } else if (k.type === "enum") {
    b += '<div class="askrow"><select id="perK-' + i + '">' +
      (k.values || []).map(v =>
        '<option value="' + esc(v) + '"' + (String(k.value) === v ? " selected" : "") + ">" + esc(v) + "</option>").join("") +
      '</select><button type="button" data-per-apply="' + esc(k.key) + '" data-i="' + i + '"' + dis + ">Apply</button></div>";
  } else {
    b += '<div class="askrow"><input type="text" id="perK-' + i + '" value="' + esc(String(k.value)) +
         '" style="max-width:160px"><button type="button" data-per-apply="' + esc(k.key) +
         '" data-i="' + i + '"' + dis + ">Apply</button></div>" +
         "<p class='kv'>Range " + esc(String(k.min)) + " – " + esc(String(k.max)) + "</p>";
  }
  return card(k.key, b, badge(k.type));
}

function vPersonalize() {
  let html = "<h2>Personalize</h2>" + srcLine("dashboard/personalize.py + changes.py (knobs, MD caps) + memory_bank.py — every write is snapshot → verify → ledger, patch-back on the Changes tab");
  html += "<p>Where AI Core's personality is tuned: the safe Hermes settings as knobs, the memory files as "
    + "cap-enforced editors, and the memory bank — a script that reads how the house actually used AI Core "
    + "and proposes changes with their evidence attached. Nothing here applies a proposal by itself, and "
    + "nothing here restarts the gateway unasked. The full manual path is the Personalization SOP on the "
    + "SOPs tab; the rollup's is the Matmul Rollup SOP.</p>";
  if (perMsg) html += '<div class="alert"><h4>Personalize desk</h4><p>' + esc(perMsg) + "</p></div>";
  if (!perData) { html += "<p class='kv'>Loading live personalization state…</p>"; return html; }
  const dis = perBusy ? " disabled" : "";

  html += "<h3>Model knobs</h3><div class='grid'>";
  html += card("Seat sampling (temperature)",
    "<p class='kv'>" + esc(perData.seat_params_note || "") + "</p>" +
    '<p><button type="button" class="askbtn" data-tab="control">Open the Control tab</button></p>');
  html += card("Which brain answers",
    "<p class='kv'>The model itself is seat machinery, never a config edit from here: swaps are prepared on the "
    + "Control tab and applied on the Actions tab, with health + completion verification and auto-revert.</p>" +
    '<p><button type="button" class="askbtn" data-tab="actions">Open the Actions tab</button></p>');
  html += "</div>";

  html += "<h3>Agent knobs — Hermes settings</h3>";
  html += "<p class='kv'>The allowlisted subset of ~/.hermes/config.yaml. One key at a time, edited in place "
    + "(never a round-trip), verified by re-parse + readback, ledgered. Most values take effect at the next "
    + "gateway restart — see the Gateway card below.</p><div class='grid'>";
  const knobs = (perData.knobs || {}).knobs || [];
  knobs.forEach((k, i) => { html += perKnobCard(k, i); });
  html += "</div>";

  const mdGates = ((T.gates || {}).gates || []).filter(g => g.group === "Hermes memory files");
  if (mdGates.length) {
    html += "<h3>Hard gates — these files' caps</h3>" +
      "<p class='kv'>Collect-time headroom for the three memory files (the editors below re-read live on open). " +
      "Full registry: Rules tab &rarr; Hard gates.</p><div class='grid'>";
    mdGates.forEach(g => {
      let b = "<p class='kv'><b>" + esc(g.live) + "</b> / " + esc(g.cap) + " " + esc(g.unit) +
        (g.pct != null ? " (" + g.pct + "%)" : "") + "</p>";
      if (g.pct != null) b += "<div style='height:10px;background:#8884;border-radius:5px;overflow:hidden'>" +
        "<div style='height:100%;width:" + Math.min(100, g.pct) + "%;background:" +
        (g.state === "over" ? "#d33" : g.state === "near" ? "#e8a13a" : "#4a9") + "'></div></div>";
      b += "<p>" + esc(g.plain) + "</p>";
      const bd = g.state === "over" ? badge(g.state_label || "OVER CAP", true)
        : g.state === "near" ? badge(g.state_label || "NEAR CAP", true)
        : badge(g.state_label || "within cap", false);
      html += card(g.name, b, bd);
    });
    html += "</div>";
  }
  html += "<h3>Memory files</h3><div class='grid'>";
  (perData.mds || []).forEach((m, i) => {
    let b = "<p class='kv'>" + esc(m.role) + "</p>";
    b += "<p class='kv'><b>" + m.chars + "</b> / " + m.cap + " chars" +
      (m.over ? " — <b>" + m.over + " OVER the cap</b>" : "") + " · " + esc(m.target) + "</p>";
    if (m.cap) { const pct = Math.round(100 * m.chars / m.cap);
      b += "<div style='height:10px;background:#8884;border-radius:5px;overflow:hidden'>" +
        "<div style='height:100%;width:" + Math.min(100, pct) + "%;background:" +
        (m.over ? "#d33" : pct >= 90 ? "#e8a13a" : "#4a9") + "'></div></div>" +
        "<p class='kv'>" + (m.cap - m.chars) + " chars of headroom (" + pct + "% of cap)</p>"; }
    if (m.name === "SOUL.md") b += "<p class='kv'><i>At its limit: a new core line needs an offload trade first (Personalization SOP). Content is the owner's red pen.</i></p>";
    b += '<textarea id="perMd-' + i + '" rows="10" style="width:100%">' + esc(m.content) + "</textarea>";
    b += '<p><button type="button" class="askbtn" data-per-md="' + esc(m.target) + '" data-i="' + i + '"' + dis +
      ">Save " + esc(m.name) + "</button></p>";
    html += card(m.name, b, badge(m.over ? "OVER CAP" : "within cap", m.over > 0));
  });
  html += "</div>";

  html += "<h3>Memory bank — usage → proposal</h3>";
  const P = perData.proposal;
  html += '<p><button type="button" class="askbtn" data-per-bank' + dis + ">Run the memory bank</button></p>";
  if (!P) {
    html += "<p class='kv'>No proposal on file yet.</p>";
  } else {
    const d = P.digest || {};
    let b = "<p class='kv'>Window: last " + esc(String(P.window_days)) + " days · basis deltas "
      + esc(String(d.basis_deltas_total)) + " · router asks " + esc(String(d.router_use_window))
      + " · non-ambient failures " + esc(String(d.failures_important))
      + " · Hermes sessions " + esc(String(d.sessions_window))
      + " (zero-tool rate " + esc(String(d.sessions_zero_tool_rate)) + ")</p>";
    if (d.since_last_proposal) b += "<p class='kv'>Since the last proposal (" + esc(d.since_last_proposal.last_run) +
      "): basis " + (d.since_last_proposal.basis_delta_change >= 0 ? "+" : "") +
      esc(String(d.since_last_proposal.basis_delta_change)) + " deltas.</p>";
    html += card("Digest — proposal " + P.id + " · " + P.ts, b);
    if (!(P.items || []).length) html += "<p class='kv'>No items: the evidence supports no change this run.</p>";
    for (const it of P.items || []) {
      let ib = "<p class='kv'>Evidence: " + esc(it.evidence) + "</p>";
      for (const dl of (it.dropped_lines || []).slice(0, 3))
        ib += "<p class='kv'>DROP: " + esc(dl.line) + " — " + esc(dl.why) + "</p>";
      if ((it.dropped_lines || []).length > 3)
        ib += "<p class='kv'>…and " + (it.dropped_lines.length - 3) + " more dropped lines (named in the proposal file).</p>";
      for (const al of it.added_lines || [])
        ib += "<p class='kv'>ADD: " + esc(al.line) + " — " + esc(al.why) + "</p>";
      if (it.state === "open")
        ib += '<p><button type="button" class="askbtn" data-per-apply-item="' + esc(it.item_id) +
          '" data-pid="' + esc(P.id) + '"' + dis + ">Apply</button> " +
          '<button type="button" class="askbtn" data-per-dismiss="' + esc(it.item_id) +
          '" data-pid="' + esc(P.id) + '"' + dis + ">Dismiss</button></p>";
      html += card(it.title, ib, badge(it.state, it.state === "open"));
    }
  }

  html += "<h3>Gateway</h3><div class='grid'>";
  const G = perData.gateway || {};
  let gb = "<p class='kv'>Service: <b>" + (G.active ? "active" : "NOT active") + "</b> · pid <b>" +
    esc(String(G.main_pid || "?")) + "</b></p>";
  gb += "<p class='kv'>Last inbound: <b>" + esc(G.last_inbound || "—") + "</b> · last response: <b>" +
    esc(G.last_response || "—") + "</b></p>";
  gb += "<p class='kv'>Restart preflight: <b>" + (G.safe ? "safe" : "NOT safe") + "</b> — " + esc(G.reason || "") + "</p>";
  gb += "<p class='kv'>Knob and memory changes land on disk at once; most take effect when the gateway next "
    + "starts. Restarting is a separate, guarded act — it checks for an active turn first and never happens "
    + "as a side effect of a knob change.</p>";
  gb += '<p><button type="button" class="askbtn" data-per-gw' + dis + ">Restart the gateway</button></p>";
  html += card("hermes-gateway.service", gb, badge(G.safe ? "preflight safe" : "preflight holds", !G.safe));
  html += "</div>";

  html += "<h3>Not knobs — read-only, with the reason</h3><div class='grid'>";
  const held = [
    ["Model, providers, auth", "Which brain answers: the local seat is the floor and always answers first. A frontier provider key lives on the API tab — pick a provider, paste your key; it is stored on this machine only (mode 0600), shown back only as present/absent, and the deep tier escalates to it when it is there. (Browsermode5: this replaced the old 'credentials are never a dashboard surface' refusal — that was reference-install policy, wrong for an OS its owner configures.)"],
    ["Toolsets, command allowlist, approvals", "The capability surface — what AI Core is allowed to do at all. the owner's red pen, changed at the source. Personalization SOP §1."],
    ["Memory char limits (2200 / 1375)", "These keys ARE the memory contract the editors above enforce. Raising a cap to fit an over-long file would falsify the contract. Personalization SOP §2."],
    ["Gateway, terminal, plugins config", "Transport and execution environment — structural, not tuning. Personalization SOP §1."],
    ["SOUL.md content", "Editable above within its cap, but who AI Core is stays the owner's red pen; the tab allows the keystrokes, the SOP carries the judgment."]];
  for (const [t, w] of held) {
    html += card(t, "<p class='kv'>" + esc(w) + "</p>" +
      '<p><button type="button" class="askbtn" data-tab="sops">Open the SOPs tab</button></p>',
      badge("read-only"));
  }
  html += "</div>";
  return html;
}

async function refreshNow() {
  const btn = document.getElementById("refreshBtn");
  const msg = document.getElementById("refreshMsg");
  if (btn) btn.disabled = true;
  if (msg) msg.textContent = "Re-running the collectors…";
  try {
    const r = await fetch("/api/action/run", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "service_start", unit: "dashboard-collect.service" })
    }).then(x => x.json());
    if (msg) msg.textContent = r.ok ? "Collectors re-ran — data is fresh." : ("Refresh failed: " + (r.error || "unknown"));
  } catch (err) {
    if (msg) msg.textContent = "Refresh failed: " + err;
  }
  if (btn) btn.disabled = false;
  load();
}

document.addEventListener("keydown", (e) => {
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName || "") ||
    e.target.isContentEditable;
  if (!typing && (e.key === "/" ||
      ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")))) {
    e.preventDefault();
    if (activeTab !== "ask") {
      tabScroll[activeTab] = window.scrollY;
      activeTab = "ask"; render();
      window.scrollTo(0, tabScroll.ask || 0);
    }
    const oi = document.getElementById("oneInput");
    if (oi) { oi.focus(); if (oi.select) oi.select(); }
    return;
  }
  if (e.key === "Escape") {
    if (editState) { editState = null; render(); return; }
    document.querySelectorAll("#main details[open]").forEach(d => { d.open = false; });
    return;
  }
  if (e.key !== "Enter") return;
  if (e.target.id === "askInput") { askDraft = e.target.value; askSend(); }
  if (e.target.id === "oneInput") { oneDraft = e.target.value; oneGo(); }
  if (e.target.id === "searchInput") { searchDraft = e.target.value; searchGo(); }
  if (e.target.id === "semInput") { semDraft = e.target.value; semGo(); }
});

async function load() {
  try {
    const [s, t] = await Promise.all([
      fetch("status.json", { cache: "no-store" }).then(r => r.json()),
      fetch("tabs.json", { cache: "no-store" }).then(r => r.json())
    ]);
    S = s; T = t;
  } catch (e) { /* keep last good render */ }
  const ae = document.activeElement;
  if (activeTab === "ask" && ae &&
      (ae.id === "askInput" || ae.id === "oneInput" ||
       ae.id === "searchInput" || ae.id === "semInput")) {
    return; /* don't wipe a half-typed ask on the 30s refresh */
  }
  if (editState || seatPrep || actBusy || ctlBusy || perBusy || gateBusy || gateEditId) {
    return; /* don't wipe a half-made change on the 30s refresh */
  }
  if (activeTab === "actions" && ae && ae.id &&
      ae.id.indexOf("act") === 0) {
    return; /* don't wipe a half-typed action on the 30s refresh */
  }
  if (activeTab === "personalize" && ae && ae.id &&
      ae.id.indexOf("per") === 0) {
    return; /* don't wipe a half-edited memory file either */
  }
  if (activeTab === "gate" && ae && ae.id &&
      ae.id.indexOf("gate") === 0) {
    return; /* don't wipe a half-edited gate condition either */
  }
  if (activeTab === "control" && ae && ae.id &&
      ae.id.indexOf("ctl") === 0) {
    return; /* don't wipe a half-typed control input either */
  }
  render();
}
if (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) {
  document.documentElement.dataset.theme = "light";
}
/* Phone nav: hide the sticky tab strip on scroll down, bring it
   back on scroll up (narrow viewports only; the .navhide rule
   itself lives inside the <=700px media query in index.html). */
let lastScrollY = window.scrollY || 0;
window.addEventListener("scroll", () => {
  const navEl = document.getElementById("tabs");
  if (!navEl) return;
  const y = window.scrollY || 0;
  if (window.innerWidth <= 700) {
    /* Only hide once the strip has actually pinned to the top.
       (A sticky element's offsetTop moves as it sticks, so judge
       pinning by its live rect: top <= 0 means it is stuck.) */
    const pinned = navEl.getBoundingClientRect().top <= 0;
    if (pinned && y > lastScrollY + 4) navEl.classList.add("navhide");
    else if (y < lastScrollY - 4 || !pinned) navEl.classList.remove("navhide");
  } else {
    navEl.classList.remove("navhide");
  }
  lastScrollY = y;
}, { passive: true });
load();
setInterval(load, 30000);
