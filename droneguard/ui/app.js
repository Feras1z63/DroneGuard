// DroneGuard V5 interface. Every value rendered here comes from /api or the WebSocket feed.
const $ = (s) => document.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const badge = (v, cls) => `<span class="badge ${esc(cls || String(v).split(/[ -]/)[0])}">${esc(v)}</span>`;
const clock = (ms) => (ms ? new Date(ms).toLocaleTimeString("en-GB", { timeZone: "Asia/Riyadh" }) : "-");
const stamp = (ms) => (ms ? new Date(ms).toLocaleString("en-GB", { timeZone: "Asia/Riyadh" }) : "-");
const mm = (v, d = 1) => (v == null ? "-" : (v / 1000).toFixed(d));
const short = (h) => (h ? `<span class="mono" title="${esc(h)}">${esc(h.slice(0, 16))}…</span>` : "-");
let S = null, track = [], alts = [], beeped = new Set(), refreshTimer = null, lastState = null;

async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return r.json();
}
function refreshSoon() { clearTimeout(refreshTimer); refreshTimer = setTimeout(refresh, 120); }
async function refresh() {
  S = await api("/api/status"); live(S); renderAlerts(); renderEvidence(); renderLabLive();
  if (S.report_ready && S.flight && shownReport !== S.flight.flight_id && S.state === "COMPLETED") loadReport(S.flight.flight_id, false);
  // D6: after Stop / reset there is no active session. The flight that just ended is offered once, as a stored report.
  const lc = S.last_completed;
  if (!S.flight && lc && lc.report_available && offeredLast !== lc.flight_id) { offeredLast = lc.flight_id; if (shownReport !== lc.flight_id) loadReport(lc.flight_id, false); }
  reportContext();
}
let offeredLast = null;
// D6: a displayed report is a current-session result only while its flight is the active, completed session.
function reportContext() {
  const el = $("#report-context");
  if (!el || !S) return;
  const id = el.dataset.flight, stored = el.dataset.kind;
  const current = !stored && S.flight && S.flight.flight_id === id && S.state === "COMPLETED";
  const last = !stored && !S.flight && S.last_completed && S.last_completed.flight_id === id;
  el.className = current ? "muted" : "alarm sec";
  el.textContent = current ? "Current session: this flight has just been completed."
    : stored === "reverification" ? "Re-verification result (saved as a new report; the report written when the flight was finalized is unchanged). Not a current-session decision."
    : stored === "case" ? "Security Lab case derived from a stored flight. Not a current-session decision."
    : last ? "Stored report of the last completed flight. No session is active: this is not a current-session decision."
    : "Stored report from Flight History. Not the current session.";
}

// ---------------------------------------------------------------- navigation
document.querySelectorAll("#nav button[data-page]").forEach((b) => b.onclick = () => show(b.dataset.page));
function show(page) {
  document.querySelectorAll("#nav button[data-page]").forEach((b) => b.classList.toggle("on", b.dataset.page === page));
  document.querySelectorAll(".page").forEach((p) => p.classList.toggle("on", p.id === "page-" + page));
  if (page === "history") loadHistory();
  if (page === "evaluation") loadEval();
  if (page === "lab") loadLab();
}

// ---------------------------------------------------------------- live view
function live(v) {
  const st = $("#state"); st.textContent = v.state; st.className = "pill " + v.state; st.title = v.detail || "";
  const f = v.flight, L = v.live || {};
  const freshness = v.position_freshness || {};
  const fs = freshness.status || "NOT REPORTED";
  const fc = fs === "LIVE" ? "live" : fs === "STALE" ? "late" : "pending";
  $("#position-freshness").innerHTML =
    "Position freshness: " + badge(fs, fc) +
    " | Last received (Riyadh): " + stamp(freshness.last_received_utc_ms) +
    (freshness.age_ms != null ? " | Age: " + (freshness.age_ms / 1000).toFixed(1) + " s" : "") +
    (fs === "STALE" || fs === "LAST KNOWN" ? " | Values are last known, not current." : "");
  $("#h-flight").textContent = f ? f.flight_id + (f.lab_mode ? "  [SECURITY LAB]" : "") : "-";
  $("#h-clock-label").textContent = f ? f.clock.label : "Vehicle clock";
  $("#h-clock").textContent = clock(L.vehicle_utc_ms);
  $("#h-real").textContent = clock(v.now_utc_ms);
  $("#h-signing").textContent = f ? (f.mavlink_signing || "checking…") : "-";
  $("#h-server").textContent = v.server_ok == null ? "-" : v.server_ok ? "connected (simulated trust boundary)" : "DISCONNECTED - checkpoints queued";
  $("#h-countdown").textContent = v.countdown_s == null ? "-" : v.countdown_s.toFixed(0) + " s" + (f && f.interval_s !== 60 ? " (dev interval " + f.interval_s + " s)" : "");
  if (v.state !== lastState) {
    if (v.state === "INITIALIZING") { track = []; alts = []; beeped = new Set(); $("#log").innerHTML = ""; }
    lastState = v.state;
  }
  const lim = S ? S.policy.rules : null, over = (a, b) => (a != null && b != null && a > b ? " over" : "");
  const dur = L.airborne_since_utc_ms ? ((v.now_utc_ms - L.airborne_since_utc_ms) / 1000).toFixed(0) + " s" : "-";
  $("#tiles").innerHTML = [
    ["Altitude", mm(L.rel_alt_mm) + " m", over(L.rel_alt_mm, lim && lim.altitude.limit_mm)],
    ["From Home", mm(L.dist_home_mm) + " m", over(L.dist_home_mm, lim && lim.geofence.radius_mm)],
    ["Ground speed", L.ground_speed_cmps == null ? "-" : (L.ground_speed_cmps / 100).toFixed(1) + " m/s", ""],
    ["Climb", L.vz_cmps == null ? "-" : (-L.vz_cmps / 100).toFixed(1) + " m/s", ""],
    ["Mode", L.mode || "-", ""], ["Armed", L.armed ? "YES" : "no", ""],
    ["GPS fix / sats", (L.gps_fix ?? "-") + " / " + (L.sats ?? "-"), ""], ["Records", v.records ?? "-", ""],
  ].map((t) => `<div class="tile${t[2]}"><label>${t[0]}</label><b>${esc(t[1])}</b></div>`).join("");
  if (fs === "LIVE" && L.home && L.lat != null && L.rel_alt_mm != null) {
    const n = ((L.lat - L.home[0]) / 1e7) * 111194.93, e = ((L.lon - L.home[1]) / 1e7) * 111194.93 * Math.cos((L.home[0] / 1e7) * Math.PI / 180);
    const last = track[track.length - 1];
    if (!last || Math.hypot(last[0] - n, last[1] - e) > 0.5) track.push([n, e]);
    if (!alts.length || alts[alts.length - 1][0] !== freshness.last_received_utc_ms) alts.push([freshness.last_received_utc_ms, L.rel_alt_mm / 1000]); if (alts.length > 3000) alts.shift();
    drawMap(n, e); drawAlt();
  }

  try { updateSatellite(v); }
  catch (err) { console.warn("Satellite map:", err); }
  renderCamera(v);
  const busy = !["IDLE", "COMPLETED", "FAILED"].includes(v.state);
  if (busy && f && f.backend) { $("#backend").value = f.backend; $("#labmode").checked = !!f.lab_mode; }
  $("#backend").disabled = busy;
  const ready = v.state === "READY", flying = ["ARMED", "TAKING_OFF", "IN_FLIGHT", "LANDING"].includes(v.state);
  $("#b-start").disabled = !["IDLE", "COMPLETED", "FAILED"].includes(v.state);
  $("#b-mission").disabled = !(ready || ["IDLE", "COMPLETED", "FAILED"].includes(v.state));
  document.querySelectorAll("[data-cmd],[data-nudge],#b-goto").forEach((b) => b.disabled = !(ready || flying));
}
let camOn = false;
function renderCamera(v) {
  const vid = v.video, live = vid && !["IDLE", "COMPLETED", "FAILED"].includes(v.state);
  if (live && !camOn) { $("#camera").innerHTML = '<img id="cam" alt="Gazebo camera" src="/api/video/stream?t=' + Date.now() + '"><div id="cam-stat" class="muted"></div>'; camOn = true; }
  if (!live && camOn) { $("#camera").innerHTML = '<div class="novideo">Camera stopped with the simulation. Recorded segments are listed on the Verification page.</div>'; camOn = false; }
  if (live) {
    $("#cam-note").textContent = "(live Gazebo camera; every frame shown is a recorded frame)";
    const o = vid.open_segment, st = $("#cam-stat");
    if (st) st.textContent = `${vid.status} - ${vid.fps} fps, ${vid.frames} frames recorded` + (o ? `, open segment ${o.segment_id}: ${o.frames} frames, ${o.committed_blocks} committed blocks` : "") + (vid.topic ? ` - topic ${vid.topic}` : "");
  } else if (!camOn) $("#cam-note").textContent = "";
}
function drawMap(n, e) {
  const c = $("#map"), g = c.getContext("2d"), W = c.width, H = c.height, R = Math.max(200, ...track.map((p) => Math.hypot(p[0], p[1]) * 1.15));
  const k = Math.min(W, H) / 2 / R, X = (east) => W / 2 + east * k, Y = (north) => H / 2 - north * k;
  g.clearRect(0, 0, W, H); g.lineWidth = 1; g.font = "11px system-ui";
  [50, 100].forEach((r) => { g.strokeStyle = "#22304a"; g.beginPath(); g.arc(W / 2, H / 2, r * k, 0, 7); g.stroke(); });
  g.strokeStyle = "#ff5d5d"; g.setLineDash([6, 5]); g.beginPath(); g.arc(W / 2, H / 2, 150 * k, 0, 7); g.stroke(); g.setLineDash([]);
  g.fillStyle = "#ff8d8d"; g.fillText("geofence 150 m", W / 2 + 150 * k * 0.71 + 4, H / 2 - 150 * k * 0.71);
  g.fillStyle = "#93a1b8"; g.fillText("N", W / 2 - 4, 14); g.fillText("Home", W / 2 + 7, H / 2 + 14);
  g.fillStyle = "#e6ebf4"; g.fillRect(W / 2 - 3, H / 2 - 3, 6, 6);
  g.strokeStyle = "#4aa3ff"; g.lineWidth = 2; g.beginPath(); track.forEach((p, i) => (i ? g.lineTo(X(p[1]), Y(p[0])) : g.moveTo(X(p[1]), Y(p[0])))); g.stroke();
  const out = Math.hypot(n, e) > 150; g.fillStyle = out ? "#ff5d5d" : "#2fbf71"; g.beginPath(); g.arc(X(e), Y(n), 6, 0, 7); g.fill();
}
function drawAlt() {
  const c = $("#altchart"), g = c.getContext("2d"), W = c.width, H = c.height, max = Math.max(140, ...alts.map((a) => a[1] * 1.1));
  const t0 = alts[0][0], t1 = Math.max(alts[alts.length - 1][0], t0 + 60000), X = (t) => 34 + ((t - t0) / (t1 - t0)) * (W - 44), Y = (a) => H - 16 - (a / max) * (H - 26);
  g.clearRect(0, 0, W, H); g.font = "11px system-ui"; g.fillStyle = "#93a1b8"; [0, 60, 120].forEach((a) => g.fillText(a, 6, Y(a) + 4));
  g.strokeStyle = "#ff5d5d"; g.setLineDash([6, 5]); g.beginPath(); g.moveTo(34, Y(120)); g.lineTo(W - 10, Y(120)); g.stroke(); g.setLineDash([]);
  g.strokeStyle = "#4aa3ff"; g.lineWidth = 2; g.beginPath(); alts.forEach((a, i) => (i ? g.lineTo(X(a[0]), Y(a[1])) : g.moveTo(X(a[0]), Y(a[1])))); g.stroke();
}

// ---------------------------------------------------------------- alerts
function beep() { try { const a = new AudioContext(), o = a.createOscillator(); o.frequency.value = 880; o.connect(a.destination); o.start(); o.stop(a.currentTime + 0.25); } catch (e) {} }
function alertCategory(a) {
  switch (a.alert) {
    case "MISSING_RECEIPT":
    case "RECORDING_INTERRUPTED":
    case "EVIDENCE_SEGMENT_MISSING":
    case "CLOCK_REFERENCE_UNAVAILABLE":
      return "Evidence availability";
    case "INVALID_RECEIPT":
    case "BROKEN_CHAIN":
      return "Evidence integrity";
    case "TIMESTAMP_INCONSISTENCY":
      return "Timing consistency";
    default:
      return "Security finding";
  }
}

function renderAlerts() {
  if (!S) return;
  const rules = [...S.rule_alerts].reverse(), sec = [...S.security_alerts].reverse();
  const unit = (a) => (a.rule === "operating_time" ? "" : " m"), val = (a, x) => (a.rule === "operating_time" ? esc(x) : mm(x));
  $("#alerts").innerHTML = (rules.map((a) => `<div class="alert ${a.status !== "active" ? "resolved" : ""}"><b>${esc(a.text)}</b>
    <div class="kv"><span>Violation ID</span><span>${esc(a.violation_id)} (${a.rule_id}) - ${badge(a.status, a.status === "active" ? "Violation" : "pending")}</span>
    <span>Measured / allowed</span><span>${val(a, a.peak)}${unit(a)} / ${val(a, a.threshold)}${unit(a)} - exceeded by ${val(a, a.exceeded_by)}${unit(a)}</span>
    <span>Recorded vehicle time</span><span>${stamp(a.vehicle_utc_ms)}</span>
    <span>Detected (collector time)</span><span>${stamp(a.detected_utc_ms)} (${a.detection_latency_ms} ms after the first sample beyond the limit)</span>
    <span>Duration</span><span>${(a.duration_ms / 1000).toFixed(1)} s</span>
    <span>Evidence source</span><span>${esc(a.evidence_source)}</span><span>Evidence trust</span><span>${esc(a.evidence_trust)}</span>
    <span>Nature</span><span>provisional live observation; the final decision is made after landing</span></div></div>`).join("")
    + sec.map((a) => `<div class="alert sec ${a.status === "resolved" ? "resolved" : ""}"><b>${esc(a.alert.replace(/_/g, " "))}</b>
    <div class="kv"><span>Category</span><span>${esc(alertCategory(a))}</span>
    <span>Alert ID</span><span>${esc(a.alert_id)} - ${esc(a.status)}</span>
    <span>What</span><span>${esc(a.detail || "")}</span>
    <span>Affected evidence</span><span>${esc(a.segment_id || a.source || (a.seq ? "checkpoint " + a.seq : "-"))}</span>
    <span>Detected</span><span>${stamp(a.detected_utc_ms || a.t_utc_ms)}${a.last_verified_intact_utc_ms ? " (last verified intact " + clock(a.last_verified_intact_utc_ms) + ")" : ""}</span>
    <span>Detected by</span><span>${esc(a.mechanism || "-")}</span>
    <span>Relative to checkpoint</span><span>${esc((a.phase || "-").replace(/_/g, " "))}</span>
    <span>Still eligible</span><span>${a.eligible === false ? "Excluded from eligible evidence" : a.eligible === true ? "Eligible" : "Not reported"}</span>
    <span>Effect on decisions</span><span>${esc(a.effect || "security finding only; never a rule violation by itself")}</span></div></div>`).join("")) || '<div class="muted">No alerts.</div>';
  const active = [...rules.filter((a) => a.status === "active").map((a) => ["rule", a.violation_id, a.text]), ...sec.filter((a) => a.status !== "resolved").slice(0, 3).map((a) => ["sec", a.alert_id, alertCategory(a).toUpperCase() + " - " + a.alert.replace(/_/g, " ") + (a.segment_id ? " (" + a.segment_id + ")" : "")])];
  const liveNow = !["IDLE", "COMPLETED", "FAILED"].includes(S.state);
  $("#banner").innerHTML = !liveNow ? "" : active.map((a) => `<div class="alarm ${a[0]}">${esc(a[2])}<small>${a[0] === "rule" ? "provisional live observation" : "security or availability finding - not a mission-rule decision"}</small></div>`).join("");
  active.forEach((a) => { if (!beeped.has(a[1])) { beeped.add(a[1]); if ($("#sound").checked) beep(); } });
}

// ---------------------------------------------------------------- evidence security
function receiptCell(r, state) {
  if (!r.receipt) {
    const ended = ["COMPLETED", "FAILED", "IDLE"].includes(state);
    return badge(ended ? "Receipt missing" : "Receipt pending",
                 ended ? "MISSING_RECEIPT" : "pending") +
      "<br><span class='muted'>No server receipt available; anchoring not established.</span>";
  }

  const status = r.receipt.anchoring_status;
  let note = "";

  if (status === "late")
    note = "Late receipt; receipt time does not establish capture time.";
  else if (status === "after_reconnect")
    note = "Received after reconnect; assess timing separately.";

  return badge(status || "Not reported", status || "pending") +
    "<br>Server received: " + stamp(r.receipt.server_received_utc_ms) +
    (note ? "<br><span class='muted'>" + esc(note) + "</span>" : "");
}

function renderEvidence() {
  if (!S) return;
  const o = S.open_segment, f = S.flight;
  $("#ev-open").innerHTML = o ? `<div class="ring">${S.countdown_s == null ? "-" : S.countdown_s.toFixed(0)} s</div><div class="muted">until the next signed checkpoint (interval ${f.interval_s} s - ${esc(f.interval_label)})</div>
    <div class="kv2" style="margin-top:8px"><span>Flight / session</span><span class="mono">${esc(f.flight_id)} / ${esc(f.session_id)}</span>
    <span>Open segment</span><span>${esc(o.segment_id)} (#${o.seq}), started ${clock(o.start_utc_ms)}</span>
    <span>Records / bytes committed</span><span>${o.records} records, ${o.committed_bytes} bytes in ${o.committed_blocks} blocks</span>
    <span>Latest block SHA-256</span><span class="mono">${esc(o.last_block_sha256 || "-")}</span>
    <span>Rolling chain value</span><span class="mono">${esc(o.chain || "-")}</span>
    <span>On-disk re-verification</span><span>${S.monitor.cycles} cycles, last took ${S.monitor.last_cycle_ms} ms</span>
    <span>Video</span><span>${esc(f.video)}${S.video && S.video.open_segment ? ` - open ${esc(S.video.open_segment.segment_id)}: ${S.video.open_segment.frames} frames, ${S.video.open_segment.committed_bytes} bytes in ${S.video.open_segment.committed_blocks} blocks, latest block <span class="mono">${esc((S.video.open_segment.last_block_sha256 || "-").slice(0, 16))}…</span>` : ""}</span><span>Signing key</span><span class="mono">${esc(S.key_ids.collector)} (test key)</span></div>` : '<div class="muted">No recording is active.</div>';
  const c = S.counters;
  $("#ev-counters").innerHTML = c ? `<div class="kv2"><span>Link status</span><span>${esc(f.mavlink_signing || "-")}</span>
    <span>Signature valid</span><span>${c.valid}</span><span>Unsigned</span><span>${c.unsigned}</span>
    <span>Bad signature</span><span>${c.bad_signature}</span><span>Stale / replayed</span><span>${c.stale_timestamp}</span>
    <span>CRC errors</span><span>${c.crc_error}</span><span>Simulator-truth frames filtered</span><span>${c.sim_truth_filtered}</span></div>
    <p class="muted">MAVLink 2 signing authenticates messages with a shared secret. It is not Ed25519 and does not encrypt telemetry.</p>` : '<div class="muted">-</div>';
  $("#ev-table").innerHTML = S.checkpoints.length ? `<table><tr><th>#</th><th>Segments</th><th>Checkpoint digest</th><th>Signature</th><th>Transmission</th><th>Server receipt</th><th>Details</th></tr>` +
    [...S.checkpoints].reverse().map((r) => `<tr><td>${r.seq}${r.final ? " (final)" : ""}</td>
      <td>${r.segments.map((s) => `${esc(s.segment_id)}<br>${short(s.sha256)} ${s.status === "ok" ? "" : badge("FAILED before submission", "FAILED")}`).join("<br>")}</td>
      <td>${short(r.checkpoint_digest)}</td><td>Ed25519 ${short(r.signature)}<br><span class="muted">${esc(r.signing_key_id)}</span></td>
      <td>${esc(r.transmission)}${r.attempts > 1 ? " (" + r.attempts + " attempts)" : ""}</td>
      <td>${receiptCell(r, S.state)}</td>
      <td><details><summary>inspect</summary><div class="kv2"><span>Checkpoint SHA-256</span><span class="mono">${esc(r.checkpoint_digest)}</span>
        <span>Previous checkpoint</span><span class="mono">${esc(r.prev_checkpoint_digest)}</span>
        <span>Linked to previous receipt</span><span>${r.anchor_link === "receipt" ? "yes (digest + server nonce)" : "no - built without a receipt"}</span>
        <span>Signature (base64)</span><span class="mono">${esc(r.signature)}</span>
        ${r.segments.map((s) => `<span>${esc(s.segment_id)}</span><span class="mono">${esc(s.sha256)}<br>${s.size} bytes, ${s.records ?? "-"} records<br>Recorded interval: ${stamp(s.start_utc_ms)} to ${stamp(s.end_utc_ms)}<br>First committed ${esc(s.first_committed)}</span>`).join("")}
        ${r.receipt ? `<span>Receipt digest</span><span class="mono">${esc(r.receipt.receipt_digest)}</span><span>Server key</span><span class="mono">${esc(r.receipt.server_key_id)}</span><span>Receipt signature</span><span class="mono">${esc(r.receipt.signature)}</span>` : ""}</div></details></td></tr>`).join("") + "</table>" : '<div class="muted">No checkpoint yet.</div>';
}

// ---------------------------------------------------------------- verification and decisions
function c9cell(b, name, rule) {
  const c = b.c9 && b.c9[name];
  if (!c || c.status !== "ingested") return badge(c && c.status === "failed" ? "failed" : "not executed", "pending") + (c && c.detail ? `<br><span class="muted">${esc(c.detail)}</span>` : "");
  const rows = c.result.rule_outputs.filter((r) => r.rule_id === rule && r.output_kind !== "not_applicable");
  return (rows.map((r) => `<span class="muted">${esc(r.output_kind)}:</span> ${esc(r.original_output.slice(0, 60))}`).join("<br>") || "") + (rows.length ? "<br>" : "") + badge("N/A", "na") + ' <span class="muted">no formal decision</span>';
}
function singleLogCell(b, rule) {
  const c = b.c9 && b.c9.single_log_check;
  if (!c) return badge("Not reported", "pending");
  if (c.execution_status === "failed" || c.status === "failed")
    return badge("Execution failed", "FAILED") + "<br>" + esc(c.execution_reason || c.detail || "");
  if (c.status !== "ingested")
    return badge("Unavailable", "pending") + "<br>" + esc(c.execution_reason || c.detail || "");
  const rows = c.result.rule_outputs.filter(r => r.rule_id === rule);
  const decision = rows.find(r => r.output_kind === "decision");
  if (decision) return badge(decision.original_output);
  if (rows.some(r => r.output_kind === "not_applicable"))
    return badge("N/A", "na");
  return badge("Not reported", "pending");
}

function ruleCell(x) { return x ? badge(x.outcome || x) : badge("Not reported", "pending"); }
function renderReport(rep) {
  const v = rep.verification, d = rep.decisions.B3, ev = rep.evaluation && rep.evaluation.reference, fl = rep.flight || {};
  const names = { altitude: "R1 Altitude", geofence: "R2 Geofence", operating_time: "R3 Operating time" };
  const cards = Object.entries(d.rules).map(([k, r]) => `<div class="card decision"><h4>${names[k]}</h4><div class="big">${badge(r.outcome)}</div>
    <div class="kv2"><span>Rule</span><span>${esc(r.rule_definition || "")}</span>
    <span>Measured</span><span>${r.max_measured_mm ? Object.entries(r.max_measured_mm).map(([s, p]) => `${esc(s)}: max ${mm(p)} m`).join("; ") : r.measured ? esc(r.measured.start_local + " to " + r.measured.end_local + " (" + (r.clock || "") + ")") : "-"}</span>
    <span>Evidence used</span><span>${esc((r.sources_used || []).join(", ") || "none")}</span>
    <span>Evidence excluded</span><span>${(r.sources_excluded || []).map((e) => esc(e.source + ": " + e.why)).join("<br>") || "none"}</span>
    <span>Violation interval</span><span>${r.violation_interval ? "boot time " + (r.violation_interval.from_t / 1000).toFixed(1) + " s to " + (r.violation_interval.to_t / 1000).toFixed(1) + " s, peak " + mm(r.violation_interval.peak) + " m" : "-"}</span>
    <span>Reason</span><span><b>${esc(r.reason_code)}</b> - ${esc(r.reason)}</span></div></div>`).join("");
  const segs = v.segments.map((s) => `<tr><td>${esc(s.segment_id)}<br><span class="muted">first committed ${esc(s.first_committed)}</span></td><td>${short(s.expected_sha256)}</td><td>${short(s.recomputed_sha256)}</td>
    <td>${badge(s.hash_comparison)}</td><td>${badge(s.signature)}</td><td>${badge(s.receipt)}</td><td>${badge(s.anchoring)}</td><td>${badge(s.result)}<br><span class="muted">${esc(s.explanation)}</span></td></tr>`).join("");
  const trust = Object.entries(d.trust_state || {}).filter(([k]) => k !== "cross_source").map(([src, t]) => ["integrity", "collection_time", "measurement_quality_altitude", "measurement_quality_position"]
    .map((dim) => `<tr><td>${esc(src)}</td><td>${esc(dim.replace(/_/g, " "))}</td><td>${t[dim] ? badge(t[dim].state) : "-"}</td><td>${esc(t[dim] ? t[dim].reason : "")}</td></tr>`).join("")
    + (t.sensor_cross_check ? `<tr><td>${esc(src)}</td><td>sensor cross-check (GPS / BARO / EKF origin)</td><td>${badge(t.sensor_cross_check.state)}</td><td>${esc(t.sensor_cross_check.detail || "consistent")}</td></tr>` : "")).join("");
  const cs = (d.trust_state || {}).cross_source || {};
  const b = rep.baselines, cmp = ["altitude", "geofence", "operating_time"].map((k) => `<tr><td>${names[k]}</td>
    <td>${singleLogCell(b, k)}</td>
    ${["B0", "B1", "B2", "B3"].map((x) => `<td>${ruleCell(rep.decisions[x].rules[k])}</td>`).join("")}
    <td>${c9cell(b, "mission_planner", k)}</td><td>${c9cell(b, "gryphon", k)}</td><td>${ev && ev.rule_breached ? (ev.rule_breached[k] == null ? "-" : ev.rule_breached[k] ? "rule breached" : "not breached") : "-"}</td></tr>`).join("");
  $("#report").innerHTML = `<div class="card"><h3>Flight ${esc(rep.flight_id)} <small>${esc(rep.mode === "live" ? "report written when the flight was finalized" : rep.mode)}${rep.evidence_dir !== rep.flight_id ? " - case " + esc(rep.evidence_dir) : ""}</small></h3>
    <div id="report-context" data-flight="${esc(rep.flight_id)}" data-kind="${rep.reverification ? "reverification" : rep.evidence_dir !== rep.flight_id ? "case" : ""}" style="margin:6px 0"></div>
    <div class="kv2"><span>Receipts taken from</span><span>${esc(v.summary.basis || (v.session.server_export === "available" ? "live checkpoint server export" : "no receipts available"))}${rep.reverification && rep.reverification.saved_as ? " - saved as " + esc(rep.reverification.saved_as) : ""}</span>
    <span>Evidence integrity</span><span>${badge(v.summary.evidence_integrity)} ${v.summary.verified}/${v.summary.segments} segments verified; session ${v.session.complete ? "complete" : "INCOMPLETE"}; policy ${v.policy.bound_to_run ? "verified and bound to this run" : "NOT TRUSTED"}</span>
    <span>Mission outcome</span><span>${badge(d.mission)} (Violation if any rule is; Compliant only if all three are)</span>
    <span>Clock</span><span>${esc((d.clock || {}).mode === "simulation" ? "SIMULATION CLOCK, declared offset " + d.clock.declared_offset_s + " s" : "real time")}</span>
    <span>Landing to final decision</span><span>${rep.landing_to_decision_ms ? (rep.landing_to_decision_ms / 1000).toFixed(1) + " s" : "-"} (verification ${rep.processing.c4_verification_ms} ms)</span>
    <span>Video evidence</span><span>${rep.video ? esc(rep.video.status) + (rep.video.segments ? ` (${rep.video.verified}/${rep.video.segments} verified) ` + v.segments.filter((s) => s.source === "video").map((s) => `<a href="/api/flights/${esc(rep.evidence_dir === rep.flight_id ? rep.flight_id : rep.flight_id)}/video/${esc(s.segment_id.split("/")[1])}" target="_blank">${esc(s.segment_id.split("/")[1])}</a>`).join(" ") : "") : "-"}</span>
    <span>Integrity findings</span><span>${esc([...new Set(v.findings.map((x) => x.code))].join(", ") || "none")}</span>
    ${rep.lab ? `<span>Automated test outcome</span><span>${badge(rep.lab.test_outcome.split(" ")[0])} ${esc(rep.lab.test_outcome)} (expected ${esc(rep.lab.expected_finding)}) - this is the test result, not the compliance decision</span>` : ""}
    <span>Export</span><span><a href="/api/flights/${esc(rep.flight_id)}" target="_blank">JSON</a> · <a href="/api/export/${esc(rep.flight_id)}.csv" target="_blank">CSV</a></span></div></div>
    <div class="decisions" style="margin:12px 0">${cards}</div>
    <div class="card"><h3>Post-flight verification (C4) <small>expected = anchored digest; recomputed = SHA-256 of the preserved bytes now</small></h3>
      <table><tr><th>Evidence</th><th>Expected hash</th><th>Recomputed hash</th><th>Hash comparison</th><th>Signature</th><th>Receipt</th><th>Anchoring</th><th>Result</th></tr>${segs}</table></div>
    <div class="card" style="margin-top:12px"><h3>Evidence trust states (C5, C6)</h3><table><tr><th>Source</th><th>Dimension</th><th>State</th><th>Reason</th></tr>${trust}
      <tr><td>telemetry vs onboard log</td><td>source consistency (altitude / position)</td><td>${badge(cs.altitude || "Unknown")} ${badge(cs.position || "Unknown")}</td><td>${cs.pairs || 0} aligned pairs; max difference ${mm(cs.max_altitude_diff_mm)} m altitude, ${mm(cs.max_position_diff_mm)} m position. Both come from one controller: agreement is recording consistency, not physical truth.</td></tr></table></div>
    <div class="card" style="margin-top:12px"><h3>Baseline comparison (C9)</h3><table><tr><th>Rule</th><th>A3 single-log checker</th><th>B0 rule-only (3 rules)</th><th>B1 integrity-only</th><th>B2 cross-log-only</th><th>B3 DroneGuard</th><th>Mission Planner</th><th>GRYPHON</th><th>Reference truth (evaluation only)</th></tr>${cmp}</table>
      <p class="muted">Mission Planner and GRYPHON give observations and logged warnings, not rule decisions (C9 contract): their outputs are ingested unchanged when present for this flight, shown as observations, and never counted as Compliant, Violation or Inconclusive. "not executed" means no output of that tool was provided for this flight.</p></div>
    <div class="card evalnote" style="margin-top:12px"><b>Evaluation layer only.</b> ${ev ? `Simulation reference: max altitude ${mm(ev.max_altitude_above_home_mm)} m, max distance ${mm(ev.max_distance_from_home_mm)} m, armed ${esc((ev.armed_interval || {}).start_local || "-")} to ${esc((ev.armed_interval || {}).end_local || "-")} (${esc(ev.clock_mode)} clock). Source: ${esc(ev.source)}.` : "No reference truth captured."} It is never an input to the decisions above.</div>
    <div class="card" style="margin-top:12px"><h3>Limitations</h3><ul>${rep.limitations.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>`;
}
let shownReport = null;
async function loadReport(id, jump = true) { const rep = await api("/api/flights/" + id); if (!rep.error) { shownReport = id; renderReport(rep); reportContext(); if (jump) show("decisions"); } }

// ---------------------------------------------------------------- lab, evaluation, history
function renderLabLive() {
  if (!S) return;
  const on = S.flight && S.flight.lab_mode && !["IDLE", "COMPLETED", "FAILED"].includes(S.state);
  document.querySelectorAll("[data-lab]").forEach((b) => b.disabled = !on);
  $("#lab-live").innerHTML = (on ? "" : '<p class="muted">Start the simulation with "Security Lab session" ticked to enable these. Official flights cannot be altered from here.</p>') +
    (S.lab.length ? `<table><tr><th>Injection</th><th>Target</th><th>Injected</th><th>Automated test outcome</th><th>Detected by (real detector)</th><th>Relative to checkpoint</th><th>Detection latency</th></tr>` + S.lab.map((r) => `<tr><td>${esc(r.action)}${r.source && r.source !== "telemetry" ? " [" + esc(r.source) + "]" : ""}</td><td>${esc(r.target || "-")}</td><td>${clock(r.injected_utc_ms)}</td>
      <td>${r.expected_alert ? (r.outcome ? badge(r.outcome.split(" ")[0]) + " expected " + esc(r.expected_alert) + (r.expected_change ? " / " + esc(r.expected_change) : "") : badge("waiting", "pending") + " for " + esc(r.expected_alert)) : "no live alert expected (judged by the final decision)"}</td><td>${esc(r.detected_by || "-")}</td><td>${esc((r.detected_phase || "-").replace(/_/g, " "))}</td><td>${r.detection_latency_ms != null ? r.detection_latency_ms + " ms" : "-"}</td></tr>`).join("") + "</table>" : "");
}
async function loadLab() {
  const [flights, kinds] = await Promise.all([api("/api/flights"), api("/api/lab/cases")]);
  $("#lab-flight").innerHTML = flights.filter((f) => f.mission).map((f) => `<option value="${esc(f.flight_id)}">${esc(f.flight_id)} - ${esc(f.scenario || "manual")}</option>`).join("");
  $("#lab-kind").innerHTML = Object.entries(kinds).map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join("");
}
$("#b-derive").onclick = async () => {
  $("#lab-offline").innerHTML = '<p class="muted">Creating an isolated copy and running the real verification pipeline…</p>';
  const rep = await api("/api/lab/derive", { flight_id: $("#lab-flight").value, kind: $("#lab-kind").value });
  if (rep.error) { $("#lab-offline").innerHTML = `<p>${esc(rep.error)}</p>`; return; }
  $("#lab-offline").innerHTML = `<p>${badge(rep.lab.test_outcome.split(" ")[0])} ${esc(rep.lab.test_outcome)}. Findings: ${esc(rep.lab.findings.join(", "))}. The full result is on the Verification &amp; Decisions page.</p>`;
  renderReport(rep); reportContext();
};
async function loadEval() {
  const e = await api("/api/evaluation"), r = (x) => (x.value == null ? "N/A" : (x.value * 100).toFixed(1) + "%") + ` <span class="muted">(${x.numerator}/${x.denominator})</span>`;
  const cps = e.overhead.flatMap((o) => o.checkpoints), avg = (k) => { const v = cps.map((c) => c[k]).filter((x) => x != null); return v.length ? (v.reduce((a, b) => a + b, 0) / v.length).toFixed(2) + " ms (n=" + v.length + ")" : "-"; };
  const lat = e.overhead.flatMap((o) => o.rule_alert_latency_ms), l2d = e.overhead.map((o) => o.landing_to_decision_ms).filter(Boolean);
  $("#eval").innerHTML = `<div class="card"><h3>Decision quality by variant <small>each value shows numerator / denominator; N/A = zero denominator</small></h3><table>
    <tr><th>Variant</th><th>Instances</th><th>Cases (independent flights)</th><th>False compliance rate</th><th>Violation detection rate</th><th>False violation rate</th><th>Inconclusive rate</th><th>Decision coverage</th></tr>` +
    Object.entries(e.metrics).map(([k, m]) => `<tr><td><b>${esc(k)}</b></td><td>${m.instances}</td><td>${m.cases} (${m.independent_parent_flights})</td><td>${r(m.false_compliance_rate)}</td><td>${r(m.violation_detection_rate)}</td><td>${r(m.false_violation_rate)}</td><td>${r(m.inconclusive_decision_rate)}</td><td>${r(m.decision_coverage)}</td></tr>`).join("") + `</table>
    <p class="muted">${esc(e.note)}</p></div>
    <div class="card" style="margin-top:12px"><h3>Processing overhead and latency (measured)</h3><div class="kv2">
      <span>Segment hash (pre-submission)</span><span>${avg("hash_ms")}</span><span>Ed25519 signing</span><span>${avg("sign_ms")}</span>
      <span>Submit to verified receipt</span><span>${avg("finalize_to_receipt_ms")}</span><span>Receipt verification</span><span>${avg("receipt_verify_ms")}</span>
      <span>Checkpoint size on the wire</span><span>${avg("checkpoint_bytes").replace(" ms", " bytes")}</span>
      <span>Live rule alert latency</span><span>${lat.length ? lat.join(", ") + " ms" : "-"}</span>
      <span>Landing to final decision</span><span>${l2d.length ? l2d.map((x) => (x / 1000).toFixed(1)).join(", ") + " s" : "-"}</span></div></div>
    ${alertQuality(e.alert_quality, r)}
    <div class="card" style="margin-top:12px"><h3>Cases <small>scored against what the reference says happened, never against the scenario name</small></h3><table><tr><th>Case</th><th>Kind</th><th>Scenario objective</th><th>Reference truth (breached)</th><th>B0 rule-only</th><th>B1 integrity-only</th><th>B3 DroneGuard</th><th>Evidence integrity</th><th>Test outcome</th></tr>` +
    e.cases.map((c) => { const o = (v) => c.outcomes[v] ? ["altitude", "geofence", "operating_time"].map((k) => badge(c.outcomes[v][k])).join(" ") : "-"; const ob = c.objective; return `<tr><td class="mono">${esc(c.case)}</td><td>${esc(c.kind)}</td><td>${ob ? badge(ob.status.replace(/_/g, " "), ob.status === "ACHIEVED" ? "VERIFIED" : ob.status === "NOT_ACHIEVED" ? "FAILED" : "na") + (ob.status === "NOT_ACHIEVED" ? "<br><span class='muted'>" + Object.entries(ob.rules).filter(([, x]) => x.result !== "as intended" && x.intended_breach != null).map(([k, x]) => esc(k + ": " + x.result)).join("; ") + "</span>" : "") : "-"}</td><td>${["altitude", "geofence", "operating_time"].map((k) => c.truth[k] == null ? "?" : c.truth[k] ? "yes" : "no").join(" / ")}</td><td>${o("B0")}</td><td>${o("B1")}</td><td>${o("B3")}</td><td>${badge(c.integrity)}</td><td>${esc(c.test_outcome || "-")}</td></tr>`; }).join("") + "</table></div>";
}
function alertQuality(q, r) {
  if (!q) return "";
  const s = q.security, list = (xs) => xs.length ? xs.map((x) => esc(typeof x === "string" ? x : x.flight_id + " " + x.alert)).join(", ") : "none";
  const rule = (k, label) => `<tr><td>${label}</td><td>${r(q.rule[k].false_alert_rate)}</td><td>${list(q.rule[k].false_alerts)}</td><td>${r(q.rule[k].missed_alert_rate)}</td><td>${list(q.rule[k].missed_alerts)}</td></tr>`;
  return `<div class="card" style="margin-top:12px"><h3>Live alert quality <small>false alarms and misses, against the reference truth and the injection records</small></h3>
    <div class="kv2"><span>Security alerts in clean flights (nothing injected)</span><span><b>${s.false_alarms_in_clean_flights}</b> false alarm(s) in ${s.clean_flights} flights, ${s.clean_recording_minutes} min of recording, ${s.clean_monitor_cycles} monitor cycles - per flight ${r(s.false_alarms_per_clean_flight)}, per cycle ${r(s.false_alarms_per_monitor_cycle)}. ${list(s.false_alarm_list)}</span>
    <span>Security alerts in Security Lab flights</span><span>${s.lab_alerts_attributed_to_an_injection} attributed to an injection made before them; <b>${s.lab_alerts_unattributed}</b> unattributed (false alarms): ${list(s.lab_unattributed_list)}</span></div>
    <table><tr><th>Live rule alerts</th><th>False alert rate</th><th>False alerts</th><th>Missed alert rate</th><th>Missed alerts</th></tr>
    ${rule("undisturbed", "Telemetry not disturbed")}${rule("telemetry_disturbed_before_collector", "Telemetry forged / blacked out / clock tampered before the collector (expected to mislead a live alert)")}</table></div>`;
}
$("#b-eval").onclick = loadEval;
async function loadHistory() {
  const flights = await api("/api/flights");
  $("#history").innerHTML = `<div class="card"><h3>Flights</h3><table><tr><th>Flight</th><th>Started</th><th>Scenario</th><th>Clock</th><th>Interval</th><th>Altitude / Geofence / Time</th><th>Evidence integrity</th><th></th></tr>` +
    flights.map((f) => `<tr><td class="mono">${esc(f.flight_id)}${f.lab_mode ? " [lab]" : ""}</td><td>${stamp(f.started_utc_ms)}</td><td>${esc(f.scenario || "manual")}</td><td>${esc(f.clock || "-")}</td><td>${f.interval_s} s</td>
      <td>${f.rules ? Object.values(f.rules).map((o) => badge(o)).join(" ") : badge("no report", "pending")}</td><td>${f.integrity ? badge(f.integrity) : "-"}</td><td>${f.mission ? `<button onclick="loadReport('${esc(f.flight_id)}')">Open</button> <button onclick="reverify('${esc(f.flight_id)}')" title="Runs C4-C7 again on the stored evidence. Uses the checkpoint server if it answers, otherwise the signed receipts kept with the evidence. Saved as a new report; the original is not changed.">Re-verify (stored evidence)</button>` : ""}</td></tr>`).join("") + "</table></div>";
}

async function reverify(id) { const rep = await api("/api/flights/" + id + "/reverify", {}); if (rep.error) alert(rep.error); else { shownReport = id; renderReport(rep); reportContext(); show("decisions"); } }

// ---------------------------------------------------------------- actions
const result = (r) => $("#cmdresult").textContent = r.ok === false ? "Refused: " + r.error : r.confirmed ? `Confirmed by vehicle: armed=${r.confirmed.armed}, mode=${r.confirmed.mode}, altitude=${(r.confirmed.rel_alt ?? 0).toFixed(1)} m` : "OK";
$("#b-start").onclick = async () => { const [mode, t] = $("#clock").value.split("|"); result(await api("/api/sim/start", { clock_mode: mode, sim_local_time: t || "19:00", lab_mode: $("#labmode").checked, fence_crossing: $("#crossing").checked, backend: $("#backend").value, lab_vehicle_clock: $("#labclock").checked && $("#labmode").checked ? "19:00" : null })); };
$("#b-stop").onclick = async () => result(await api("/api/sim/stop", {}));
$("#b-mission").onclick = async () => result(await api("/api/mission/" + $("#scenario").value, {}));
$("#b-goto").onclick = async () => result(await api("/api/flight/goto", { north: +$("#gn").value, east: +$("#ge").value, alt: +$("#ga").value }));
document.querySelectorAll("[data-cmd]").forEach((b) => b.onclick = async () => result(await api("/api/flight/" + b.dataset.cmd, b.dataset.cmd === "takeoff" ? { alt: +$("#toalt").value } : {})));
document.querySelectorAll("[data-nudge]").forEach((b) => b.onclick = async () => { const [f, r, d] = b.dataset.nudge.split(",").map(Number), s = +$("#nspeed").value; result(await api("/api/flight/nudge", { forward: f * s, right: r * s, down: d * Math.min(s, 2.5), duration: +$("#ndur").value })); });
document.querySelectorAll("[data-lab]").forEach((b) => b.onclick = async () => { const body = b.dataset.args ? JSON.parse(b.dataset.args) : {}; if (b.dataset.src) body.source = $("#lab-source").value; const r = await api("/api/lab/live/" + b.dataset.lab, body); if (r.error) alert(r.error); refreshSoon(); });
$("#b-shutdown").onclick = async () => { if (confirm("Stop the simulation, finalize any open recording and close DroneGuard?")) { await api("/api/shutdown", {}); document.body.innerHTML = "<p style='padding:40px'>DroneGuard has been shut down. You can close this tab.</p>"; } };
async function loadBackend() { const b = await api("/api/backend"); $("#backend").value = b.default; const p = b.gazebo.problems; $("#backend-note").innerHTML = p.length ? "Gazebo backend not ready on this machine: " + p.map(esc).join("; ") + ". Run scripts/setup_gazebo_harmonic.sh once." : "Gazebo backend ready (" + esc(b.gazebo.world.split("/").pop()) + (b.gazebo.gui ? ", 3D window opens with the simulation" : "") + ")."; }

// ---------------------------------------------------------------- feed
function logLine(t, text) { const el = $("#log"); el.insertAdjacentHTML("afterbegin", `<div>${clock(t)}  ${esc(text)}</div>`); while (el.children.length > 300) el.lastChild.remove(); }
function connect() {
  const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");
  ws.onmessage = (m) => {
    const e = JSON.parse(m.data), d = e.data;
    if (e.kind === "telemetry") { if (S) { Object.assign(S, d); } live(d); if ($("#page-evidence").classList.contains("on")) renderEvidence(); return; }
    if (e.kind === "state") logLine(e.t_utc_ms, "STATE " + d.state + (d.detail ? " - " + d.detail : ""));
    else if (e.kind === "rule_alert") logLine(e.t_utc_ms, (d.status === "active" ? "ALERT " : "ALERT " + d.status + " ") + d.text);
    else if (e.kind === "security_alert") logLine(e.t_utc_ms, "SECURITY " + d.alert + " " + (d.segment_id || "") + " " + (d.status || ""));
    else if (e.kind === "checkpoint_created") logLine(e.t_utc_ms, `CHECKPOINT ${d.seq} signed, digest ${d.checkpoint_digest.slice(0, 16)}…`);
    else if (e.kind === "checkpoint_status") logLine(e.t_utc_ms, `CHECKPOINT ${d.seq}: ${d.transmission}` + (d.receipt ? " (" + d.receipt.anchoring_status + ")" : ""));
    else if (e.kind === "vehicle_event") logLine(e.t_utc_ms, "VEHICLE " + d.event);
    else if (e.kind === "statustext") logLine(e.t_utc_ms, "FC: " + d.text);
    else if (e.kind === "log") logLine(e.t_utc_ms, d.text);
    else if (e.kind === "command_result") { result(d); logLine(e.t_utc_ms, "COMMAND " + d.command + (d.ok ? " confirmed" : " refused: " + d.error)); }
    else if (e.kind === "lab_injected") logLine(e.t_utc_ms, "LAB injection " + d.action);
    else if (e.kind === "lab_result") logLine(e.t_utc_ms, `LAB test outcome: ${d.outcome} (${d.detection_latency_ms} ms)`);
    else if (e.kind === "flight_completed") loadReport(d.flight_id);
    refreshSoon();
  };
  ws.onclose = () => setTimeout(connect, 1500);
}
(async () => { await refresh(); $("#scenario").innerHTML = Object.entries(S.scenarios).map(([k, v]) => `<option value="${k}">${esc(v.title)} - sim clock ${v.sim_local_time}</option>`).join(""); connect(); setInterval(refresh, 3000); loadBackend(); })();
