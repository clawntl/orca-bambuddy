"""HTML for the plugin's pages. Self-contained: OrcaSlicer injects window.orca, the theme
variables (--orca-bg, --orca-fg, --orca-muted, --orca-border, --orca-accent, --orca-font), the
data-orca-theme="dark|light" attribute and element defaults into every plugin page
(WebViewHostDialog.cpp: host_theme_vars_css, element_defaults_user_script).

The design: OrcaSlicer's surfaces, font and density, with Bambuddy's green as the one accent.
The strings are raw: the JavaScript in them has its own backslashes.
"""

import json

_STYLE = r"""
<style>
  :root { --bb: #009438; --bb-soft: color-mix(in srgb, var(--bb) 14%, transparent);
          --bad: #d0453a; --warn: #c98a12; --surface: color-mix(in srgb, var(--orca-fg, #222) 4%, var(--orca-bg, #fff));
          --line: var(--orca-border, #d6d6d6); --muted: var(--orca-muted, #808080); }
  [data-orca-theme=dark], [data-theme=dark] { --bb: #00ae42; --bad: #ef6a5f; --warn: #e5a83a; }
  body { font-family: var(--orca-font, system-ui, sans-serif); font-size: 13px; margin: 0; padding: 0 16px 24px; }
  .muted { color: var(--muted); } .small { font-size: 12px; }
  .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .grow { flex: 1; }
  .ok { color: var(--bb); } .warn { color: var(--warn); } .error, .bad { color: var(--bad); }
  body button { font: inherit; border-radius: 6px; padding: 5px 12px; cursor: pointer; color: var(--orca-fg);
                background: transparent; border: 1px solid var(--line); }
  body button:hover { border-color: var(--bb); filter: none; }
  body button.primary { background: var(--bb); border-color: var(--bb); color: #fff; }
  body button.primary:hover { filter: brightness(1.08); }
  body button.danger { color: var(--bad); }
  body button.armed { background: var(--bad); border-color: var(--bad); color: #fff; }
  body button.sm { padding: 2px 9px; font-size: 12px; }
  body button.icon { padding: 3px 7px; min-width: 28px; }
  body button:disabled { opacity: .45; cursor: default; }
  body input[type=text], body input[type=password], body input[type=number], body select, body textarea {
    font: inherit; color: var(--orca-fg); background: var(--orca-bg); border: 1px solid var(--line); border-radius: 6px; padding: 4px 8px; }
  body input:focus, body select:focus, body textarea:focus { outline: none; border-color: var(--bb); }
  input[type=checkbox], input[type=radio] { accent-color: var(--bb); }
  textarea { width: 100%; box-sizing: border-box; font-family: monospace; }

  header { position: sticky; top: 0; z-index: 5; background: var(--orca-bg); padding: 12px 0 0; }
  .brand { display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 15px; }
  .logo { width: 22px; height: 22px; border-radius: 6px; background: var(--bb); display: grid; place-items: center; color: #fff; font-size: 13px; font-weight: 700; }
  .chip { display: inline-flex; align-items: center; gap: 6px; padding: 2px 9px; border-radius: 999px; font-size: 12px;
          border: 1px solid var(--line); color: var(--muted); font-weight: 400; }
  .chip .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--muted); }
  .chip.on .dot { background: var(--bb); } .chip.off .dot { background: var(--bad); }
  nav { display: flex; gap: 2px; margin-top: 10px; border-bottom: 1px solid var(--line); }
  nav button.tab { border: 0; border-bottom: 2px solid transparent; border-radius: 0; padding: 7px 14px; color: var(--muted); }
  nav button.tab:hover { color: var(--orca-fg); border-bottom-color: var(--line); }
  nav button.tab.active { color: var(--orca-fg); border-bottom-color: var(--bb); font-weight: 600; }
  .badge { display: inline-block; min-width: 16px; padding: 0 5px; margin-left: 5px; border-radius: 999px; background: var(--bb-soft);
           color: var(--bb); font-size: 11px; font-weight: 600; text-align: center; }
  .badge:empty { display: none; }
  section.view { display: none; padding-top: 14px; } section.view.active { display: block; }
  h3 { font-size: 13px; margin: 18px 0 8px; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); font-weight: 600; }
  .card { background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; }
  .notice { margin: 10px 0 0; } .notice:empty { display: none; }
  #toast { position: fixed; right: 16px; bottom: 16px; max-width: 420px; z-index: 9; padding: 9px 14px; border-radius: 8px;
           background: var(--orca-bg); border: 1px solid var(--line); box-shadow: 0 4px 18px rgba(0,0,0,.18); display: none; }
  #toast.ok { border-left: 4px solid var(--bb); } #toast.error { border-left: 4px solid var(--bad); }

  .cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 10px; }
  .pcard { margin: 0; cursor: pointer; transition: border-color .15s; }
  .pcard:hover { border-color: color-mix(in srgb, var(--bb) 45%, var(--line)); }
  .pcard.sel { border-color: var(--bb); box-shadow: 0 0 0 1px var(--bb) inset; }
  .ph { display: flex; justify-content: space-between; gap: 8px; align-items: flex-start; }
  .pname { font-weight: 600; font-size: 14px; }
  .pill { padding: 2px 9px; border-radius: 999px; font-size: 11px; font-weight: 600; white-space: nowrap;
          background: color-mix(in srgb, var(--muted) 16%, transparent); color: var(--muted); }
  .pill.run { background: var(--bb-soft); color: var(--bb); }
  .pill.ok { background: var(--bb-soft); color: var(--bb); }
  .pill.warn { background: color-mix(in srgb, var(--warn) 16%, transparent); color: var(--warn); }
  .pill.bad, .pill.off { background: color-mix(in srgb, var(--bad) 14%, transparent); color: var(--bad); }
  .job { margin-top: 10px; }
  .jobname { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .bar { height: 6px; border-radius: 3px; background: color-mix(in srgb, var(--muted) 20%, transparent); overflow: hidden; margin: 6px 0 4px; }
  .bar > i { display: block; height: 100%; background: var(--bb); border-radius: 3px; }
  .slots { display: flex; flex-wrap: wrap; gap: 6px 10px; margin-top: 10px; }
  .slot { display: flex; align-items: center; gap: 5px; font-size: 11px; max-width: 136px; }
  .slot b { color: var(--muted); font-weight: 600; }
  .slot .sn { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sw { width: 14px; height: 14px; border-radius: 50%; flex: none; border: 1px solid color-mix(in srgb, var(--orca-fg) 25%, transparent); }
  .sw.empty { background: repeating-linear-gradient(45deg, transparent 0 3px, var(--line) 3px 4px); }
  .slot.active .sw { box-shadow: 0 0 0 2px var(--orca-bg), 0 0 0 3.5px var(--bb); }
  .meta { margin-top: 8px; display: flex; gap: 12px; flex-wrap: wrap; }
  .strip { margin-top: 10px; padding: 7px 10px; border-radius: 8px; display: flex; gap: 8px; align-items: center; }
  .strip.warn { background: color-mix(in srgb, var(--warn) 12%, transparent); color: var(--orca-fg); }
  .strip.err { background: color-mix(in srgb, var(--bad) 10%, transparent); color: var(--orca-fg); }
  .strip.plain { background: color-mix(in srgb, var(--muted) 9%, transparent); }
  img.cam { width: 100%; border-radius: 8px; display: block; margin-top: 10px; background: #000; min-height: 40px; cursor: zoom-in; }
  img.cam:not([src]) { display: none; }
  img.cam.large { position: fixed; inset: 20px; width: auto; height: auto; max-width: calc(100% - 40px); max-height: calc(100% - 40px);
                  margin: auto; z-index: 20; object-fit: contain; cursor: zoom-out; box-shadow: 0 0 0 100vmax rgba(0,0,0,.7); }

  .seg { display: inline-flex; border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }
  .seg button { border: 0; border-radius: 0; padding: 4px 12px; }
  .seg button.active { background: var(--bb-soft); color: var(--bb); font-weight: 600; }
  .qlist { display: flex; flex-direction: column; gap: 8px; }
  .qrow { display: grid; grid-template-columns: 52px 1fr auto; gap: 12px; align-items: center; margin: 0; padding: 9px 12px; }
  .thumb { width: 52px; height: 52px; border-radius: 8px; background: color-mix(in srgb, var(--muted) 12%, transparent);
           display: grid; place-items: center; overflow: hidden; color: var(--muted); font-size: 20px; }
  .thumb img { width: 100%; height: 100%; object-fit: cover; }
  .qname { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .qside { display: flex; flex-direction: column; align-items: flex-end; gap: 6px; }
  .qacts { display: flex; gap: 4px; flex-wrap: wrap; justify-content: flex-end; }
  .qacts select { font-size: 12px; padding: 2px 6px; }
  .blank { padding: 22px; text-align: center; color: var(--muted); border: 1px dashed var(--line); border-radius: 10px; }

  .form { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 8px 14px; align-items: center; }
  .form > label:nth-child(odd) { color: var(--muted); }
  .form input[type=text], .form input[type=password], .form input[type=number], .form select { width: 100%; max-width: 420px; box-sizing: border-box; }
  .actions { display: flex; gap: 6px; flex-wrap: wrap; }
  .actions label { display: inline-flex; gap: 6px; align-items: center; padding: 5px 11px; border: 1px solid var(--line); border-radius: 8px; cursor: pointer; }
  .actions label:has(input:checked) { border-color: var(--bb); background: var(--bb-soft); }
  .actions input { margin: 0; }
  progress { width: 100%; height: 6px; accent-color: var(--bb); }
  details > summary { cursor: pointer; font-weight: 600; margin: 4px 0; }
  table.plain { width: 100%; border-collapse: collapse; }
  table.plain td, table.plain th { padding: 5px 8px; border-bottom: 1px solid var(--line); text-align: left; font-size: 12px; }
  .test div { margin: 2px 0; }
</style>
"""

_THEME_JS = r"""
// OrcaSlicer 2.5.0 stamps data-orca-theme; otherwise judge the background it set.
(function () {
  const de = document.documentElement;
  if (de.hasAttribute("data-orca-theme")) return;
  const m = getComputedStyle(document.body || de).backgroundColor.match(/\d+/g);
  if (m && (0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]) < 128) de.setAttribute("data-theme", "dark");
})();
"""

_SETTINGS_FORM = r"""
<div class="form">
  <label for="base_url">Bambuddy URL</label>
  <input type="text" id="base_url" placeholder="http://192.168.1.50:8000">
  <label for="api_key">API key</label>
  <input type="password" id="api_key" autocomplete="off">
  <label for="cf_access_enabled">Cloudflare Access</label>
  <label><input type="checkbox" id="cf_access_enabled"> Send a Cloudflare Access service token</label>
  <label for="cf_client_id" class="cf">Client ID</label>
  <input type="text" id="cf_client_id" class="cf" autocomplete="off">
  <label for="cf_client_secret" class="cf">Client secret</label>
  <input type="password" id="cf_client_secret" class="cf" autocomplete="off">
  <label for="extra_headers">Extra HTTP headers</label>
  <div>
    <textarea id="extra_headers" rows="2" autocomplete="off" spellcheck="false"
      data-empty="optional, for a reverse proxy: Name: value (one per line)"></textarea>
    <div class="muted small">Sent with every request; values are kept secret.</div>
  </div>
  <label for="default_action">Default action</label>
  <select id="default_action">
    <option value="print">Print now (starts when the printer is free)</option>
    <option value="queue">Add to queue (start manually in Bambuddy)</option>
    <option value="store">Store only (library)</option>
  </select>
  <label for="ask_action">Ask on every send</label>
  <label><input type="checkbox" id="ask_action"> Show the send choices when Print or Send is pressed</label>
  <label for="printer_selection">Printer choice</label>
  <select id="printer_selection">
    <option value="auto">Preselect the best matching printer</option>
    <option value="manual">Always choose myself</option>
  </select>
  <label for="remember_printer">Remember printer</label>
  <label><input type="checkbox" id="remember_printer"> Per printer preset</label>
  <label for="duplicate_policy">Identical file in library</label>
  <select id="duplicate_policy">
    <option value="reuse">Reuse the existing file</option>
    <option value="keep">Upload another copy</option>
  </select>
  <label for="export_folder">Export folder</label>
  <input type="text" id="export_folder" placeholder="~/Downloads">
  <label for="verify_tls">TLS</label>
  <label><input type="checkbox" id="verify_tls"> Verify the server certificate</label>
  <label for="ca_file">CA file</label>
  <input type="text" id="ca_file" placeholder="optional, PEM file for a self-signed certificate">
  <label for="timeout_s">Timeout (s)</label>
  <input type="number" id="timeout_s" min="3" max="120">
  <label for="upload_limit_mb">Upload limit (MB)</label>
  <input type="number" id="upload_limit_mb" min="0" placeholder="0 = automatic">
  <label for="poll_interval_s">Status refresh (s)</label>
  <input type="number" id="poll_interval_s" min="2" max="120">
</div>
"""

_SETTINGS_JS = r"""
const SECRET = ["api_key", "cf_client_secret", "extra_headers"];
const FIELDS = ["base_url","api_key","cf_access_enabled","cf_client_id","cf_client_secret","extra_headers","default_action",
  "ask_action","printer_selection","remember_printer","duplicate_policy","export_folder","verify_tls","ca_file",
  "timeout_s","upload_limit_mb","poll_interval_s","folder_id","cost_center_id","auto_off_after"];
function fillSettings(s) {
  for (const k of FIELDS) {
    const el = document.getElementById(k); if (!el) continue;
    if (SECRET.includes(k)) {
      const names = k === "extra_headers" && (s.extra_header_names || []).length ? s.extra_header_names.join(", ") + " " : "";
      el.value = ""; el.placeholder = s["has_" + k] ? `saved ${names}- leave empty to keep` : (el.dataset.empty || "");
      continue;
    }
    if (el.type === "checkbox") el.checked = !!s[k]; else el.value = s[k] ?? "";
  }
  toggleCf();
}
function readSettings() {
  const out = {};
  for (const k of FIELDS) {
    const el = document.getElementById(k); if (!el) continue;
    out[k] = el.type === "checkbox" ? el.checked : (el.type === "number" ? Number(el.value || 0) : el.value);
  }
  return out;
}
function toggleCf() {
  const on = document.getElementById("cf_access_enabled").checked;
  document.querySelectorAll(".cf").forEach(e => e.style.display = on ? "" : "none");
}
document.getElementById("cf_access_enabled").addEventListener("change", toggleCf);
"""

_PAGE_BODY = r"""</head><body>
<header>
  <div class="row">
    <div class="brand"><span class="logo">B</span>Bambuddy</div>
    <span id="conn" class="chip"><span class="dot"></span><span id="conn-text">Connecting</span></span>
    <span id="server" class="muted small"></span>
    <span class="grow"></span>
    <button id="btn-refresh" class="icon" title="Refresh">&#8635;</button>
    <button id="btn-test">Test connection</button>
    <button id="btn-open" class="primary">Open Bambuddy</button>
  </div>
  <nav>
    <button class="tab active" data-view="printers">Printers</button>
    <button class="tab" data-view="queue">Queue<span id="queue-badge" class="badge"></span></button>
    <button class="tab" data-view="send">Send</button>
    <button class="tab" data-view="setup">Setup</button>
  </nav>
</header>
<div id="test" class="card test notice" style="display:none"></div>

<section id="view-printers" class="view active">
  <div id="printers-error" class="strip err notice" style="display:none"></div>
  <div id="printers" class="cards"></div>
  <h3>Recent sends</h3>
  <div id="jobs" class="muted">Nothing sent in this session.</div>
</section>

<section id="view-queue" class="view">
  <div class="row" style="margin-bottom:10px">
    <div class="seg"><button id="q-active" class="active">Active</button><button id="q-history">History</button></div>
    <span class="grow"></span><span id="q-note" class="muted small"></span>
  </div>
  <div id="queue-error" class="strip err" style="display:none"></div>
  <div id="queue" class="qlist"></div>
  <div id="history" class="qlist" style="display:none"></div>
  <div class="row" style="justify-content:center;margin-top:10px"><button id="btn-more" style="display:none">Show more</button></div>
</section>

<section id="view-send" class="view">
  <div class="card">
    <div class="muted small">Export with <i>File &gt; Export &gt; Export plate sliced file</i> into <span id="folder"></span>,
      or enter the path of a .gcode.3mf file. OrcaSlicer's own Print and Send buttons do the same when the printer
      preset uses the Bambuddy printer agent (see Setup).</div>
    <div class="row" style="margin-top:8px"><select id="files" class="grow"></select><button id="btn-files">Refresh</button></div>
    <div class="row" style="margin-top:6px"><input type="text" id="path" placeholder="/path/to/plate.gcode.3mf" class="grow">
      <button id="btn-load">Load</button></div>
    <div id="file-info" class="muted" style="margin-top:8px"></div>
  </div>
  <div id="send-form" class="card" style="display:none">
    <div class="form">
      <label>Action</label>
      <div class="actions">
        <label><input type="radio" name="action" value="print"> Print now</label>
        <label><input type="radio" name="action" value="queue"> Add to queue</label>
        <label><input type="radio" name="action" value="store"> Store only</label>
      </div>
      <label for="target">Printer</label><select id="target"></select>
      <label for="plate" id="plate-label">Plate</label><select id="plate"></select>
      <label for="send-folder" class="opt-folder">Library folder</label><select id="send-folder" class="opt-folder"></select>
      <label for="send-cc" class="opt-cc">Cost centre</label><select id="send-cc" class="opt-cc"></select>
      <label class="opt-power">Power</label>
      <label class="opt-power"><input type="checkbox" id="send-off"> Switch the printer off when the print is done</label>
    </div>
    <div id="reason" class="muted small" style="margin-top:8px"></div>
    <div id="check" class="small"></div>
    <div class="row" style="margin-top:10px"><button id="btn-send" class="primary">Send to Bambuddy</button>
      <span id="send-result"></span></div>
    <progress id="progress" max="100" value="0" style="display:none;margin-top:8px"></progress>
    <div id="progress-text" class="muted small"></div>
  </div>
</section>

<section id="view-setup" class="view">
  <h3>Connection</h3>
  <div class="card">
"""

_PAGE_SETUP = r"""
    <div class="row" style="margin-top:12px"><button id="btn-save" class="primary">Save</button>
      <label><input type="checkbox" id="clear_api_key"> Forget the saved API key</label>
      <label><input type="checkbox" id="clear_cf_client_secret"> Forget the saved Cloudflare secret</label>
      <label><input type="checkbox" id="clear_extra_headers"> Forget the saved extra headers</label>
      <span id="saved"></span></div>
  </div>

  <h3>Send defaults</h3>
  <div class="card">
    <div class="form">
      <label for="folder_id">Library folder</label><select id="folder_id"><option value="0">Top level</option></select>
      <label for="cost_center_id" class="opt-cc">Cost centre</label><select id="cost_center_id" class="opt-cc"></select>
      <label for="auto_off_after">Power</label>
      <label><input type="checkbox" id="auto_off_after"> Preselect "switch off when done" for printers with a smart plug</label>
    </div>
    <div class="row" style="margin-top:10px"><button id="btn-save-defaults" class="primary">Save</button><span id="saved-defaults"></span></div>
  </div>

  <h3>OrcaSlicer's Print and Send buttons</h3>
  <div class="card">
    <div class="small">Enable <i>Preferences &gt; Developer &gt; Use printer agents instead of print hosts</i>, then select a
      printer preset whose <i>Printer Agent</i> is <b>Bambuddy</b>. Your Bambuddy printers appear in the print dialog and
      the Device tab.</div>
    <div class="small muted" style="margin-top:6px">This creates one "&lt;system preset&gt; - Bambuddy" user preset per nozzle
      size for the models of your Bambuddy printers, so OrcaSlicer's nozzle size switch keeps the Bambuddy agent. They also
      add a <b>Device (Web)</b> tab next to the Device tab with Bambuddy itself, as for a Klipper printer with Mainsail
      (they turn on <i>Use 3rd-party print host</i> with your Bambuddy address as the device UI; printing still goes
      through the agent). OrcaSlicer loads them at its next start; select one of them afterwards.</div>
    <div id="presets" style="margin-top:8px"></div>
    <div class="row" style="margin-top:8px"><button id="btn-presets-create" class="primary">Create or update presets</button>
      <button id="btn-presets-remove">Remove the plugin's presets</button><button id="btn-presets-check">Check</button></div>
    <div id="presets-result" class="small" style="margin-top:6px"></div>
    <div id="presets-tls" class="strip warn small" style="margin-top:8px;display:none">Bambuddy uses HTTPS with a certificate
      the plugin trusts through its own settings (CA file, or certificate checks off). OrcaSlicer's Device (Web) tab uses
      Windows' certificate store instead and shows <i>Your connection isn't private</i>.
      Import your CA certificate into Windows (Current User, Trusted Root Certification Authorities) and restart
      OrcaSlicer.</div>
  </div>

  <h3>Filaments for Bambuddy</h3>
  <div class="card">
    <div class="muted small">Bambuddy's built-in presets are Bambu's filaments only. This writes the filaments ticked in
      OrcaSlicer's filament list for the selected printer (Elegoo, FilAr, COEX, addnorth and others) to a file you import in
      Bambuddy under <i>Profiles &gt; Local &gt; Import</i>. Slots set to these presets (with <i>Configure AMS Slot</i> or by
      assigning a spool) then sync back into OrcaSlicer as the same filament.</div>
    <div class="row" style="margin-top:8px"><button id="btn-export-fil">Export ticked filaments</button>
      <button id="btn-show-fil" style="display:none">Show in folder</button></div>
    <div id="fil-result" style="margin-top:6px"></div>
  </div>
</section>
<div id="toast"></div>
<script>
"""

_PAGE_JS = r"""
const $ = id => document.getElementById(id);
const post = m => orca.postMessage(m);
const rid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
let printers = [], focus = null, targets = [], file = null, serverUrl = "", settings = {};
let view = "printers", queueItems = [], queueToken = "", canReorder = false, qmode = "active";
let history = {items: [], total: 0, offset: 0}, sendOptions = {folders: [], billing: {enabled: false, cost_centers: []}, plug: null};
let pending = new Set(), snapshots = {}, presetsLoaded = false, saveTarget = "saved";
const STATE = {IDLE: ["Idle", ""], PREPARE: ["Preparing", "run"], RUNNING: ["Printing", "run"], PAUSE: ["Paused", "warn"],
               FINISH: ["Finished", "ok"], FAILED: ["Failed", "bad"], SLICING: ["Slicing", "run"]};
function esc(s) { return String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c])); }
function color(c) { return /^#[0-9a-fA-F]{6}$/.test(c || "") ? c : null; }
function fmtMin(m) { if (m == null) return ""; m = Math.round(m); const h = Math.floor(m / 60); return h ? `${h} h ${m % 60} min` : `${m} min`; }
function busy(p) { return p.online && ["RUNNING", "PAUSE", "PREPARE"].includes(p.state); }
function toast(text, ok) {
  const t = $("toast"); t.textContent = text; t.className = ok ? "ok" : "error"; t.style.display = "block";
  clearTimeout(toast.timer); toast.timer = setTimeout(() => t.style.display = "none", ok ? 5000 : 9000);
}

// ---- navigation ----
function show(v) {
  view = v;
  document.querySelectorAll("nav .tab").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  document.querySelectorAll("section.view").forEach(s => s.classList.toggle("active", s.id === "view-" + v));
  if (v === "queue") { qmode === "history" ? post({type: "history", offset: 0}) : post({type: "queue"}); }
  if (v === "send") { post({type: "list_exports"}); requestOptions(); }
  if (v === "setup") { requestOptions(); if (!presetsLoaded) post({type: "presets"}); }
}
document.querySelectorAll("nav .tab").forEach(b => b.onclick = () => show(b.dataset.view));

// ---- two-step confirmation for anything that cannot be undone ----
function confirmed(btn) {
  if (!btn.dataset.confirm) return true;
  if (btn.classList.contains("armed")) { btn.classList.remove("armed"); btn.textContent = btn.dataset.label; return true; }
  btn.dataset.label = btn.textContent; btn.textContent = btn.dataset.confirm; btn.classList.add("armed");
  setTimeout(() => { if (btn.classList.contains("armed")) { btn.classList.remove("armed"); btn.textContent = btn.dataset.label; } }, 4000);
  return false;
}

// ---- printers ----
function slotHtml(s) {
  const c = color(s.color);
  return `<div class="slot${s.active ? " active" : ""}" title="${esc(s.label)}: ${esc(s.empty ? "empty" : s.name + (s.type && s.type !== s.name ? " (" + s.type + ")" : ""))}">` +
    `<span class="sw${s.empty ? " empty" : ""}"${c ? ` style="background:${c}"` : ""}></span><b>${esc(s.label)}</b>` +
    `<span class="sn">${s.empty ? '<span class="muted">empty</span>' : esc(s.name)}</span></div>`;
}
function printerCard(p) {
  const [label, cls] = p.online === false ? ["Offline", "off"] : p.errors.length ? ["Error", "bad"] : (STATE[p.state] || [p.state || "Unknown", ""]);
  const pct = busy(p) && p.progress != null ? p.progress : null;
  let h = `<div class="card pcard${p.id === focus ? " sel" : ""}" data-id="${p.id}">
    <div class="ph"><div><div class="pname">${esc(p.name)}</div><div class="muted small">${esc(p.model || "")}${p.location ? " &middot; " + esc(p.location) : ""}</div></div>
    <span class="pill ${cls}">${esc(label)}</span></div>`;
  if (busy(p) || (p.job && ["FINISH", "FAILED"].includes(p.state))) {
    const bits = [pct != null ? pct + " %" : "", p.layers ? `layer ${p.layer ?? 0} / ${p.layers}` : "", p.state === "RUNNING" && p.remaining_min ? fmtMin(p.remaining_min) + " left" : "", p.stage && p.state !== "IDLE" ? p.stage : ""].filter(Boolean);
    h += `<div class="job"><div class="jobname">${esc(p.job || "")}</div>` +
      (pct != null ? `<div class="bar"><i style="width:${Math.max(0, Math.min(100, pct))}%"></i></div>` : "") +
      `<div class="muted small">${bits.map(esc).join(" &middot; ")}</div></div>`;
  }
  if (p.slots && p.slots.length) h += `<div class="slots">${p.slots.map(slotHtml).join("")}</div>`;
  const temps = [p.nozzle_temp != null ? `Nozzle ${Math.round(p.nozzle_temp)} &deg;C` : "", p.bed_temp != null ? `Bed ${Math.round(p.bed_temp)} &deg;C` : ""].filter(Boolean);
  if (temps.length && p.online) h += `<div class="meta muted small">${temps.join("<span>&middot;</span>")}</div>`;
  for (const e of p.errors) h += `<div class="strip err small">${esc(e.text || "HMS " + e.code)}</div>`;
  if (p.awaiting_plate_clear) {
    h += `<div class="strip warn small"><span class="grow">Waiting for the plate to be cleared.</span>` +
      (p.can_clear_plate ? `<button class="sm" data-act="clear_plate" data-pid="${p.id}" data-confirm="Confirm: plate is clear">Plate is clear</button>` : "") + `</div>`;
  }
  const pw = p.power;
  if (pw) {
    const st = !pw.reachable ? "not reachable" : pw.state === "ON" ? "on" : pw.state === "OFF" ? "off" : "unknown";
    const watts = pw.power_w != null ? ` &middot; ${Math.round(pw.power_w)} W` : "";
    let btn = "";
    if (pw.controllable && p.can_switch_power && pw.reachable) {
      btn = pw.state === "ON"
        ? `<button class="sm danger" data-act="power_off" data-pid="${p.id}" data-plug="${pw.id}" data-confirm="Confirm: switch off"${busy(p) ? " disabled title=\"Not during a print\"" : ""}>Switch off</button>`
        : `<button class="sm" data-act="power_on" data-pid="${p.id}" data-plug="${pw.id}">Switch on</button>`;
    }
    h += `<div class="strip plain small"><span class="grow">&#9211; ${esc(pw.name)}: ${st}${watts}</span>${btn}</div>`;
  }
  if (p.id === focus) {
    h += `<img class="cam" id="snap" alt="" title="Click to enlarge"${snapshots[p.id] ? ` src="${snapshots[p.id]}"` : ""}>` +
      `<div class="row small" style="margin-top:6px"><span id="snap-error" class="error grow"></span><button class="sm" data-act="snapshot" data-pid="${p.id}">Refresh camera</button></div>`;
  }
  return h + "</div>";
}
function renderPrinters() {
  if (document.querySelector("img.cam.large")) return;  // do not close the enlarged camera
  $("printers").innerHTML = printers.length ? printers.map(printerCard).join("") : `<div class="blank">No printers yet.</div>`;
}
$("printers").addEventListener("click", ev => {
  if (ev.target.closest("button")) return;
  if (ev.target.classList.contains("cam")) { ev.target.classList.toggle("large"); return; }
  const card = ev.target.closest(".pcard"); if (!card) return;
  const id = Number(card.dataset.id); if (id === focus) return;
  focus = id; renderPrinters(); post({type: "select", printer_id: focus}); post({type: "snapshot", printer_id: focus});
});

// ---- actions (printers and queue) ----
document.addEventListener("click", ev => {
  const b = ev.target.closest("button[data-act]"); if (!b || b.disabled) return;
  const act = b.dataset.act, pid = Number(b.dataset.pid), item = Number(b.dataset.item);
  if (act === "snapshot") { post({type: "snapshot", printer_id: pid}); return; }
  if (!confirmed(b)) return;
  const request_id = rid(); pending.add(request_id); b.disabled = true;
  if (["clear_plate", "power_on", "power_off"].includes(act)) {
    post({type: "printer_action", action: act, printer_id: pid, plug_id: Number(b.dataset.plug) || undefined, confirmed: true, request_id});
  } else if (act === "up" || act === "down") {
    const order = queueItems.filter(i => i.status === "pending").map(i => i.id), n = order.indexOf(item), m = act === "up" ? n - 1 : n + 1;
    if (n < 0 || m < 0 || m >= order.length) { b.disabled = false; return; }
    [order[n], order[m]] = [order[m], order[n]];
    post({type: "queue_action", action: "reorder", order, token: queueToken, request_id});
  } else {
    post({type: "queue_action", action: act, item_id: item, confirmed: true, request_id, from_history: qmode === "history"});
  }
});
document.addEventListener("change", ev => {
  const s = ev.target.closest("select[data-move]"); if (!s || !s.value) return;
  const [kind, value] = s.value.split(":");
  const request_id = rid(); pending.add(request_id); s.disabled = true;
  post({type: "queue_action", action: "move", item_id: Number(s.dataset.move), request_id,
        printer_id: kind === "p" ? Number(value) : undefined, target_model: kind === "m" ? value : undefined});
});

// ---- queue ----
function chip(i) {
  if (i.status === "printing") return [`Printing${i.progress != null ? " " + i.progress + " %" : ""}`, "run"];
  if (i.status === "pending") return i.controls.includes("resume") ? ["Held", "warn"] : i.manual_start ? ["Waits for start", "warn"] : ["Queued", ""];
  return {completed: ["Completed", "ok"], failed: ["Failed", "bad"], cancelled: ["Cancelled", ""], skipped: ["Skipped", ""]}[i.status] || [i.status, ""];
}
function queueRow(i, idx, pendingCount) {
  const [label, cls] = chip(i), c = i.controls;
  const meta = [i.printer, i.time_s ? fmtMin(i.time_s / 60) : "", i.weight_g ? Math.round(i.weight_g) + " g" : "", i.filament,
                i.owner ? "by " + i.owner : "", i.batch ? "batch " + i.batch : "", i.power_off ? "power off after" : "",
                i.finished ? new Date(i.finished).toLocaleString() : ""].filter(Boolean);
  let acts = "";
  if (canReorder && i.status === "pending" && pendingCount > 1) {
    acts += `<button class="sm icon" data-act="up" data-item="${i.id}" title="Move up"${idx === 0 ? " disabled" : ""}>&#9650;</button>` +
            `<button class="sm icon" data-act="down" data-item="${i.id}" title="Move down"${idx === pendingCount - 1 ? " disabled" : ""}>&#9660;</button>`;
  }
  if (c.includes("start")) acts += `<button class="sm primary" data-act="start" data-item="${i.id}">Start</button>`;
  if (c.includes("resume")) acts += `<button class="sm" data-act="resume" data-item="${i.id}">Resume queue</button>`;
  if (c.includes("move") && (i.targets || []).length)
    acts += `<select data-move="${i.id}" title="Move to another printer"><option value="">Move to...</option>${i.targets.map(t => `<option value="p:${t.printer_id}">${esc(t.label)}</option>`).join("")}${i.model ? `<option value="m:${esc(i.model)}">Any ${esc(i.model)}</option>` : ""}</select>`;
  if (c.includes("retry")) acts += `<button class="sm" data-act="retry" data-item="${i.id}">Print again</button>`;
  if (c.includes("cancel")) acts += `<button class="sm danger" data-act="cancel" data-item="${i.id}" data-confirm="Confirm cancel">Cancel</button>`;
  if (c.includes("stop")) acts += `<button class="sm danger" data-act="stop" data-item="${i.id}" data-confirm="Confirm stop">Stop print</button>`;
  const note = i.error ? `<div class="small error">${esc(i.error)}</div>` : i.waiting && i.status === "pending" ? `<div class="small warn">${esc(i.waiting)}</div>` : "";
  const bar = i.status === "printing" && i.progress != null ? `<div class="bar"><i style="width:${Math.max(0, Math.min(100, i.progress))}%"></i></div>` : "";
  return `<div class="card qrow"><div class="thumb">${i.thumbnail && /^data:image\/(png|jpeg|webp);base64,/.test(i.thumbnail) ? `<img src="${i.thumbnail}" alt="">` : "&#9638;"}</div>
    <div style="min-width:0"><div class="qname">${esc(i.name)}${i.plate ? ` <span class="muted">&middot; plate ${i.plate}</span>` : ""}</div>
    <div class="muted small">${meta.map(esc).join(" &middot; ")}</div>${bar}${note}</div>
    <div class="qside"><span class="pill ${cls}">${esc(label)}</span><div class="qacts">${acts}</div></div></div>`;
}
function renderQueue() {
  const pendingItems = queueItems.filter(i => i.status === "pending");
  let n = 0;
  $("queue").innerHTML = queueItems.length ? queueItems.map(i => queueRow(i, i.status === "pending" ? n++ : 0, pendingItems.length)).join("") :
    `<div class="blank">The queue is empty.</div>`;
  $("queue-badge").textContent = queueItems.length || "";
  $("q-note").textContent = canReorder || !pendingItems.length ? "" : "Reordering needs the queue:update_all permission.";
}
function renderHistory() {
  $("history").innerHTML = history.items.length ? history.items.map(i => queueRow(i, 0, 0)).join("") : `<div class="blank">No finished prints.</div>`;
  $("btn-more").style.display = qmode === "history" && history.items.length < history.total ? "" : "none";
}
function setQmode(m) {
  qmode = m; $("q-active").classList.toggle("active", m === "active"); $("q-history").classList.toggle("active", m === "history");
  $("queue").style.display = m === "active" ? "" : "none"; $("history").style.display = m === "history" ? "" : "none";
  $("btn-more").style.display = "none"; $("q-note").textContent = "";
  if (m === "history") post({type: "history", offset: 0}); else post({type: "queue"});
}
$("q-active").onclick = () => setQmode("active");
$("q-history").onclick = () => setQmode("history");
$("btn-more").onclick = () => post({type: "history", offset: history.items.length});

// ---- send ----
function requestOptions() { const t = targets.find(t => t.id === $("target").value); post({type: "send_options", printer_id: t && t.printer_id || null}); }
function fillOptions(m) {
  sendOptions = m;
  const folders = '<option value="0">Top level</option>' + m.folders.map(f => `<option value="${f.id}">${esc(f.label)}</option>`).join("");
  for (const id of ["send-folder", "folder_id"]) { const el = $(id), keep = el.dataset.filled ? el.value : String(settings.folder_id || 0); el.dataset.filled = "1"; el.innerHTML = folders; el.value = m.folders.some(f => String(f.id) === keep) ? keep : "0"; }
  if (!$("send-folder").dataset.touched) $("send-folder").value = m.folders.some(f => f.id === settings.folder_id) ? String(settings.folder_id) : "0";
  document.querySelectorAll(".opt-folder").forEach(e => e.style.display = m.folders.length ? "" : "none");
  const b = m.billing || {}, cc = (b.cost_centers || []);
  const ccs = '<option value="0">Choose a cost centre...</option>' + cc.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
  for (const id of ["send-cc", "cost_center_id"]) { const el = $(id), keep = el.dataset.filled ? el.value : String(settings.cost_center_id || 0); el.dataset.filled = "1"; el.innerHTML = ccs; el.value = cc.some(c => String(c.id) === keep) ? keep : "0"; }
  document.querySelectorAll(".opt-cc").forEach(e => e.style.display = b.enabled ? "" : "none");
  if (b.enabled && b.error) toast(b.error, false);
  document.querySelectorAll(".opt-power").forEach(e => e.style.display = m.plug && action() !== "store" ? "" : "none");
  if (!$("send-off").dataset.touched) $("send-off").checked = !!settings.auto_off_after;
}
$("send-folder").onchange = () => $("send-folder").dataset.touched = "1";
$("send-off").onchange = () => $("send-off").dataset.touched = "1";
$("btn-files").onclick = () => post({type: "list_exports"});
$("files").onchange = () => { if ($("files").value) { $("path").value = $("files").value; post({type: "describe", path: $("files").value}); } };
$("btn-load").onclick = () => $("path").value && post({type: "describe", path: $("path").value.trim()});
$("target").onchange = () => { post({type: "check", path: file && file.path, target: targets.find(t => t.id === $("target").value) || null, action: action()}); requestOptions(); };
document.querySelectorAll("input[name=action]").forEach(r => r.onchange = () => { $("target").onchange(); fillOptions(sendOptions); });
function action() { const r = document.querySelector("input[name=action]:checked"); return r ? r.value : null; }
$("btn-send").onclick = () => {
  if (!file) return;
  const cc = Number($("send-cc").value) || 0;
  if (sendOptions.billing && sendOptions.billing.enabled && action() !== "store" && !cc) { toast("Choose a cost centre: Bambuddy's billing is on.", false); return; }
  $("send-result").textContent = ""; $("progress").style.display = ""; $("progress").value = 0; $("btn-send").disabled = true;
  post({type: "send", path: file.path, action: action(), plate: $("plate").value, remember_key: file.printer_preset,
        target: targets.find(t => t.id === $("target").value) || null, folder_id: Number($("send-folder").value) || 0,
        cost_center_id: cc || undefined, auto_off_after: sendOptions.plug && action() !== "store" ? $("send-off").checked : undefined});
};

// ---- setup ----
$("btn-save").onclick = () => {
  const s = readSettings();
  for (const k of SECRET) s["clear_" + k] = $("clear_" + k).checked;
  saveTarget = "saved"; post({type: "save_settings", settings: s});
};
$("btn-save-defaults").onclick = () => {
  saveTarget = "saved-defaults";
  post({type: "save_settings", settings: {folder_id: Number($("folder_id").value) || 0, cost_center_id: Number($("cost_center_id").value) || 0,
                                          auto_off_after: $("auto_off_after").checked}});
  $("saved-defaults").textContent = "";
};
$("btn-presets-create").onclick = () => { $("presets-result").textContent = "Writing..."; post({type: "presets", action: "create"}); };
$("btn-presets-remove").onclick = ev => { if (confirmed(ev.target)) post({type: "presets", action: "remove"}); };
$("btn-presets-remove").dataset.confirm = "Confirm: remove";
$("btn-presets-check").onclick = () => post({type: "presets"});
$("btn-export-fil").onclick = () => { $("fil-result").textContent = "Exporting..."; post({type: "export_filaments"}); };
$("btn-show-fil").onclick = () => post({type: "show_filament_export"});
$("btn-test").onclick = () => { $("test").style.display = ""; $("test").textContent = "Testing..."; post({type: "test"}); };
$("btn-open").onclick = () => serverUrl && post({type: "open_bambuddy"});
$("btn-refresh").onclick = () => { post({type: "refresh"}); if (view === "queue") show("queue"); };
function setServer(s) {
  settings = s; serverUrl = (s.base_url || "").replace(/\/+$/, "");
  $("server").textContent = serverUrl || "not configured";
  // The plugin's CA settings do not reach OrcaSlicer's WebView2/WebKit views.
  $("presets-tls").style.display = /^https:/i.test(serverUrl) && (s.ca_file || s.verify_tls === false) ? "" : "none";
}
function renderPresets(m) {
  presetsLoaded = true;
  const NAMES = {ready: ["Ready", "ok"], restart: ["Restart OrcaSlicer", "warn"], missing: ["Missing", ""],
    update: ["Update", "warn"], conflict: ["Name taken", "bad"]};
  $("presets").innerHTML = m.error ? `<div class="strip warn small">${esc(m.error)}</div>` : m.rows.length ?
    `<table class="plain"><tr><th>Model</th><th>Nozzle</th><th>Preset</th><th></th></tr>${m.rows.map(r => {
      const [t, c] = NAMES[r.state] || [r.state, ""];
      return `<tr><td>${esc(r.model)}</td><td>${esc(r.variant)} mm</td><td>${esc(r.name)}</td><td><span class="pill ${c}">${t}</span></td></tr>`;
    }).join("")}</table>` : `<div class="muted small">OrcaSlicer has no system presets for these printer models.</div>`;
  $("btn-presets-create").disabled = !m.rows.some(r => r.state === "missing" || r.state === "update");
  $("btn-presets-remove").disabled = !m.owned;
  $("presets-result").innerHTML = m.message ? `<span class="ok">${esc(m.message)}</span>` : "";
}

orca.onMessage(m => {
  if (m.type === "init") {
    fillSettings(m.settings); setServer(m.settings);
    $("folder").textContent = m.export_folder; focus = m.focus;
    if (!serverUrl) show("setup");
    renderJobs(m.jobs);
  } else if (m.type === "printers") {
    printers = m.printers; if (m.focus != null && focus == null) focus = m.focus;
    $("printers-error").style.display = m.error ? "" : "none"; $("printers-error").textContent = m.error || "";
    $("conn").className = "chip " + (m.error ? "off" : "on"); $("conn-text").textContent = m.error ? "Not connected" : "Connected";
    renderPrinters();
  } else if (m.type === "focus") { focus = m.printer_id; renderPrinters(); post({type: "snapshot", printer_id: focus}); }
  else if (m.type === "snapshot") {
    if (m.data) snapshots[m.printer_id] = m.data;
    if (m.printer_id !== focus) return;
    const img = $("snap"); if (img && m.data) img.src = m.data;
    const er = $("snap-error"); if (er) er.textContent = m.error || "";
  } else if (m.type === "test") {
    $("test").style.display = "";
    $("test").innerHTML = m.lines.map(([lvl, text]) => `<div class="${lvl === "info" ? "muted" : lvl}">${lvl === "ok" ? "&#10003;" : lvl === "warn" ? "!" : lvl === "info" ? "&#8505;" : "&#10007;"} ${esc(text)}</div>`).join("");
  } else if (m.type === "saved") {
    const target = $(saveTarget);
    target.textContent = m.ok ? (m.notice ? "Saved. " + m.notice : "Saved.") : (m.error || "Not saved.");
    target.className = m.ok && !m.notice ? "ok" : m.ok ? "warn" : "error";
    if (m.ok) {  // on failure keep what the user typed, so it can be corrected
      for (const k of SECRET) $("clear_" + k).checked = false;
      fillSettings(m.settings); setServer(m.settings); fillOptions(sendOptions);
    }
  } else if (m.type === "job") { upsertJob(m.job); }
  else if (m.type === "queue") {
    queueItems = m.items || []; queueToken = m.token || ""; canReorder = !!m.can_reorder;
    $("queue-error").style.display = m.error ? "" : "none"; $("queue-error").textContent = m.error || "";
    renderQueue();
  } else if (m.type === "history") {
    history = {items: m.offset ? history.items.concat(m.items) : m.items, total: m.total, offset: m.offset};
    $("queue-error").style.display = m.error && qmode === "history" ? "" : "none"; $("queue-error").textContent = m.error || "";
    renderHistory();
  } else if (m.type === "action_result") {
    pending.delete(m.request_id); toast(m.message || (m.ok ? "Done." : "Failed."), m.ok);
    if (m.scope === "queue") renderQueue();
  } else if (m.type === "send_options") { fillOptions(m); }
  else if (m.type === "presets") { renderPresets(m); }
  else if (m.type === "exports") {
    $("folder").textContent = m.folder;
    $("files").innerHTML = `<option value="">${m.files.length ? "Recent exports..." : "No .gcode.3mf files in the folder"}</option>` +
      m.files.map(f => `<option value="${esc(f)}">${esc(f.split(/[\\/]/).pop())}</option>`).join("");
  } else if (m.type === "file") {
    file = m.file ? Object.assign({path: m.path}, m.file) : null;
    $("send-form").style.display = file ? "" : "none";
    $("file-info").innerHTML = m.error ? `<span class="error">${esc(m.error)}</span>` : file ?
      `<b>${esc(file.filename)}</b>: sliced for ${esc(file.sliced_model || "an unknown printer")} (${esc(file.printer_preset || "")}), plates ${file.plates.join(", ")}` +
      (file.prediction_s ? `, ${fmtMin(file.prediction_s / 60)}` : "") + (file.weight_g ? `, ${file.weight_g} g` : "") : "";
    if (file) {
      $("plate").innerHTML = (file.plates.length > 1 ? '<option value="all">All plates</option>' : "") + file.plates.map(i => `<option value="${i}">${i}</option>`).join("");
      $("plate").style.display = $("plate-label").style.display = file.plates.length > 1 ? "" : "none";
    }
  } else if (m.type === "targets") {
    targets = m.targets;
    $("target").innerHTML = '<option value="">Choose a printer...</option>' + targets.map(t => `<option value="${esc(t.id)}">${esc(t.label)}${t.model && !t.target_model ? " - " + esc(t.model) : ""}${t.location ? " - " + esc(t.location) : ""}${t.online === false ? " (offline)" : t.state && t.state !== "IDLE" ? " (" + esc((STATE[t.state] || [t.state])[0]) + ")" : ""}${t.compatible === false ? " - wrong model" : ""}</option>`).join("");
    $("target").value = m.selected || "";
    $("reason").textContent = m.error || m.reason || "";
    if (m.default_action && !action()) document.querySelector(`input[name=action][value=${m.default_action}]`).checked = true;
    $("target").onchange();
  } else if (m.type === "check") {
    $("check").className = "small " + (m.level === "block" ? "error" : m.level || ""); $("check").textContent = m.message || "";
    $("btn-send").disabled = m.level === "block";
  } else if (m.type === "filaments_exported") {
    $("btn-show-fil").style.display = m.ok ? "" : "none";
    if (!m.ok) { $("fil-result").innerHTML = `<span class="error">${esc(m.error)}</span>`; return; }
    const n = m.exported.length, notes = [];
    if (m.built_in) notes.push(`${m.built_in} ticked filament${m.built_in === 1 ? " is" : "s are"} built into Bambuddy already.`);
    if (m.unknown.length) notes.push(`Not exported, unknown to this plugin version: ${m.unknown.map(esc).join(", ")}.`);
    $("fil-result").innerHTML = (n ? `<div class="ok">${n} filament${n === 1 ? "" : "s"} written to ${esc(m.path)}</div>` +
      `<div class="muted small">${m.exported.map(esc).join(", ")}</div>` :
      `<div class="warn">No filaments to export. Tick library filaments in OrcaSlicer's filament list for this printer first.</div>`) +
      notes.map(t => `<div class="muted small">${t}</div>`).join("");
  } else if (m.type === "progress") { $("progress").value = m.pct; $("progress-text").textContent = m.text; }
  else if (m.type === "send_result") {
    $("progress").style.display = "none"; $("progress-text").textContent = ""; $("btn-send").disabled = false;
    $("send-result").innerHTML = `<span class="${m.ok ? "ok" : "error"}">${esc(m.message)}</span>`;
  }
});
let jobs = [];
function renderJobs(list) {
  jobs = list || jobs;
  const NAMES = {queued: "queued", staged: "waiting for manual start", started: "started", first_layer: "first layer done", error: "error", removed: "removed"};
  $("jobs").innerHTML = jobs.length ? jobs.map(j => `<div class="card small" style="padding:7px 12px;margin-bottom:6px"><b>${esc(j.label)}</b> &rarr; ${esc(j.target)}
    <span class="muted">&middot; ${j.milestones.map(x => NAMES[x] || x).join(", ") || "sent"}</span></div>`).join("") : "Nothing sent in this session.";
}
function upsertJob(j) { const i = jobs.findIndex(x => x.id === j.id); if (i >= 0) jobs[i] = j; else jobs.unshift(j); renderJobs(); }
function beat() { post({type: "heartbeat", visible: !document.hidden}); }
document.addEventListener("visibilitychange", beat);
setInterval(() => { if (!document.hidden) beat(); }, 5000);
// The queue: while its page is open at the status interval, otherwise now and then for the badge.
let queueTick = 0;
setInterval(() => {
  if (document.hidden || !serverUrl) return;
  queueTick += 5;
  const every = view === "queue" && qmode === "active" ? Math.max(5, Number(settings.poll_interval_s) || 5) : 30;
  if (queueTick >= every) { queueTick = 0; post({type: "queue"}); }
}, 5000);
post({type: "ready"}); beat(); post({type: "queue"});
"""

PAGE_HTML = (
    "<!doctype html><html><head><meta charset='utf-8'>"
    + _STYLE
    + _PAGE_BODY
    + _SETTINGS_FORM
    + _PAGE_SETUP
    + _SETTINGS_JS
    + _THEME_JS
    + _PAGE_JS
    + "</script></body></html>"
)


_CHOOSER_BODY = r"""</head><body style="padding:14px 18px">
<div class="pname" id="title"></div>
<div id="where" class="muted small" style="margin-top:2px"></div>
<div class="form" style="margin-top:14px">
  <label>Action</label>
  <div class="actions">
    <label title="Starts as soon as the printer is free"><input type="radio" name="action" value="print"> Print now</label>
    <label title="Waits in Bambuddy for a manual start"><input type="radio" name="action" value="queue"> Add to queue</label>
    <label title="Upload to the Bambuddy library"><input type="radio" name="action" value="store"> Store only</label>
  </div>
  <label for="folder" class="opt-folder">Library folder</label><select id="folder" class="opt-folder"></select>
  <label for="cc" class="opt-cc">Cost centre</label><select id="cc" class="opt-cc"></select>
  <label class="opt-power">Power</label>
  <label class="opt-power"><input type="checkbox" id="off"> Switch the printer off when the print is done</label>
</div>
<div id="hint" class="small error" style="margin-top:8px"></div>
<label class="small muted" style="display:block;margin-top:12px"><input type="checkbox" id="dont_ask"> Don't ask again; use these choices
  (change it in the Bambuddy tab, Setup)</label>
<div class="row" style="margin-top:14px; justify-content:flex-end">
  <button id="cancel">Cancel</button><button id="ok" class="primary">Send to Bambuddy</button>
</div>
<script>
const ctx = """

_CHOOSER_JS = r""";
const $ = id => document.getElementById(id);
function esc(s) { return String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c])); }
const preset = ctx.preset || {}, billing = ctx.billing || {}, centers = billing.cost_centers || [];
$("title").textContent = ctx.file;
$("where").textContent = "Bambuddy printer: " + ctx.target;
(document.querySelector(`input[value=${preset.action || ctx.default}]`) || document.querySelector("input[value=print]")).checked = true;
$("folder").innerHTML = '<option value="0">Top level</option>' + (ctx.folders || []).map(f => `<option value="${f.id}">${esc(f.label)}</option>`).join("");
$("folder").value = String(preset.folder_id || 0);
$("cc").innerHTML = '<option value="0">Choose a cost centre...</option>' + centers.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
$("cc").value = String(preset.cost_center_id || 0);
$("off").checked = !!preset.auto_off_after;
function action() { return document.querySelector("input[name=action]:checked").value; }
function update() {
  document.querySelectorAll(".opt-folder").forEach(e => e.style.display = (ctx.folders || []).length ? "" : "none");
  document.querySelectorAll(".opt-cc").forEach(e => e.style.display = billing.enabled && action() !== "store" ? "" : "none");
  document.querySelectorAll(".opt-power").forEach(e => e.style.display = ctx.plug && action() !== "store" ? "" : "none");
  $("hint").textContent = billing.enabled && action() !== "store" && !centers.length ?
    (billing.error || "Bambuddy's billing is on, but this API key may print against no cost centre.") : "";
}
document.querySelectorAll("input[name=action]").forEach(r => r.onchange = update);
update();
$("ok").onclick = () => {
  const a = action(), cc = Number($("cc").value) || 0;
  if (billing.enabled && a !== "store" && !cc) { $("hint").textContent = "Choose a cost centre: Bambuddy's billing is on."; return; }
  orca.submit({action: a, folder_id: Number($("folder").value) || 0, cost_center_id: cc || null,
               auto_off_after: !!ctx.plug && a !== "store" && $("off").checked, dont_ask: $("dont_ask").checked});
};
$("cancel").onclick = () => orca.submit({action: null});
"""


def chooser_html(context: dict) -> str:
    """The choices of one Print/Send. ``context``: file, target, default, preset (the choice
    made without asking), folders, billing, plug (bool)."""
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        + _STYLE
        + _CHOOSER_BODY
        + json.dumps(context).replace("</", "<\\/")
        + _CHOOSER_JS
        + _THEME_JS
        + "</script></body></html>"
    )


CONFIG_HTML = (
    "<!doctype html><html><head><meta charset='utf-8'>"
    + _STYLE
    + "</head><body style='padding:12px 16px'><p class='muted'>Bambuddy connection settings. Use the <b>Bambuddy</b> tab "
      "to test the connection.</p>"
    + _SETTINGS_FORM
    + r"""<div class="row" style="margin-top:12px"><button id="save" class="primary">Save</button><span id="saved" class="ok"></span></div>
<script>
"""
    + _SETTINGS_JS
    + _THEME_JS
    + r"""
const current = (window.orca && orca.getConfig && orca.getConfig()) || {};
const shown = Object.assign({}, current);
for (const k of SECRET) { shown["has_" + k] = !!current[k]; }
shown.extra_header_names = (current.extra_headers || "").split("\n").map(l => l.split(":")[0].trim()).filter(Boolean);
fillSettings(Object.assign({default_action: "print", ask_action: true, printer_selection: "auto", remember_printer: true,
  duplicate_policy: "reuse", verify_tls: true, timeout_s: 15, upload_limit_mb: 0, poll_interval_s: 5}, shown));
document.getElementById("save").onclick = () => {
  const next = Object.assign({}, current, readSettings());
  for (const k of SECRET) if (!next[k]) next[k] = current[k] || "";
  orca.saveConfig(next);
  document.getElementById("saved").textContent = "Saved.";
};
</script></body></html>"""
)

