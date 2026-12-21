"use strict";
/* WeanAge interface. Talks to the local Python server (src/weanage/web/server.py). */
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const on = (s, ev, fn) => $(s).addEventListener(ev, fn);
const rows = (data, num = []) => data.map(r => `<tr>${r.map((c, i) => `<td${num.includes(i) ? ' class="n"' : ""}>${c}</td>`).join("")}</tr>`).join("");
const opts = (list, sel) => list.map(o => `<option${o === sel ? " selected" : ""}>${o}</option>`).join("");
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const f1 = x => x == null ? "none" : x.toFixed(1);
const range = (a, b) => a == null || b == null ? "none" : `${f1(a)} to ${f1(b)}`;
const METHODS = ["Logistic", "Piecewise linear", "Exponential", "Two-phase", "Elbow (WEAN-style)"];

/* ---------- static content ---------- */
const REQUIRED = [["specimen_id", "SIC01-M2"], ["species, tooth", "cattle, M2"], ["tooth_status", "complete, forming at death, root truncated, cusp missing or fragment"],
  ["position, position_from", "3, cusp"], ["slice_width_mm", "1"], ["age_at_death_months", "22, or 20 to 24"], ["d15N", "7.9"]];
const OPTIONAL = [["individual_id, site, sex", "SIC01, unknown"], ["position_unit", "slice or mm"], ["cervix_position", "14"], ["replicate", "1"],
  ["d13C, cn_ratio, pct_C, pct_N, collagen_yield_pct", "−21.3, 3.2"]];
$("#req tbody").innerHTML = rows(REQUIRED);
$("#optc tbody").innerHTML = rows(OPTIONAL);
$("#brown").innerHTML = rows([["M1", "in utero", "2 to 3", "13"], ["M2", "1", "12 to 13", "24 to 25"], ["M3", "9 to 10", "23 to 24", "38"]], [1, 2, 3]);
$("#toothLabels").innerHTML = [[18, "Cusp: crown starts", "M2 at 1 month"], [108, "Cervix: crown complete", "M2 at 12 to 13 months"], [180, "Apex: root complete", "M2 at 24 to 25 months"]]
  .map(([y, a, b]) => `<text x="156" y="${y}">${a}</text><text x="156" y="${y + 15}" style="fill:var(--muted)">${b}</text>`).join("");
$("#wearT").innerHTML = rows([["M1", 52, 6, `<input class="wp" id="mM1" inputmode="decimal" value="180" style="width:70px" aria-label="M for M1, months" aria-describedby="m-help">`],
  ["M2", 62, 18, `<input class="wp" id="mM2" inputmode="decimal" value="168" style="width:70px" aria-label="M for M2, months" aria-describedby="m-help">`],
  ["M3", "64 to 67", 26, `<input class="wp" id="mM3" inputmode="decimal" value="150" style="width:70px" aria-label="M for M3, months" aria-describedby="m-help">`]], [1, 2]);
$("#models").innerHTML = METHODS.map((m, i) => `<label class="opt"><input type="checkbox" class="method" value="${m}" checked ${i ? "" : "disabled"}><span>${m}${i ? "" : " (headline)"}</span></label>`).join("");

/* ---------- theme ---------- */
let saved = null;
try { saved = localStorage.getItem("weanage-theme"); } catch (e) {}
const setDark = d => { document.documentElement.dataset.theme = d ? "dark" : "light"; $("#dark").checked = d; };
setDark(saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
on("#dark", "change", e => { setDark(e.target.checked); try { localStorage.setItem("weanage-theme", e.target.checked ? "dark" : "light"); } catch (err) {} });

function say(msg) { const t = $("#toast"); t.textContent = msg; t.hidden = false; clearTimeout(say.h); say.h = setTimeout(() => t.hidden = true, 3500); }

/* ---------- engine calls ----------
   config.js sets WEANAGE_MODE. "server": the local Python server answers over HTTP.
   "browser" (GitHub Pages): the same Python code runs in a Pyodide worker (worker.js). */
const MODE = window.WEANAGE_MODE;
if (MODE !== "server" && MODE !== "browser") throw new Error("config.js must set WEANAGE_MODE to server or browser");
let engine = MODE === "server" ? "ready" : "loading", engineError = null;
const waiting = new Map();
let worker = null, seq = 0;
if (MODE === "browser") {
  worker = new Worker("worker.js", { type: "module" });
  worker.onerror = e => { engine = "failed"; engineError = e.message || "The engine stopped with an error."; render(); };
  worker.onmessage = e => {
    const m = e.data;
    if (m.engine) { engine = m.engine; engineError = m.error || null; render(); return; }
    const w = waiting.get(m.id); waiting.delete(m.id);
    if (m.error) w.bad(new Error(m.error)); else w.ok(m.out);
  };
}
async function call(path, body) {
  if (MODE === "server") {
    const r = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    return { status: r.status, blob: await r.blob() };
  }
  const out = JSON.parse(await new Promise((ok, bad) => {
    const id = ++seq; waiting.set(id, { ok, bad });
    worker.postMessage({ id, path, body: body === undefined ? null : JSON.stringify(body) });
  }));
  return { status: out.status, blob: new Blob([Uint8Array.from(atob(out.body), c => c.charCodeAt(0))], { type: out.ctype }) };
}
async function post(path, body, asFile) {
  const r = await call(path, body);
  if (r.status !== 200) throw new Error(JSON.parse(await r.blob.text()).error);
  if (asFile) { saveBlob(r.blob, asFile); return; }
  return JSON.parse(await r.blob.text());
}
function saveBlob(blob, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const readFile = f => new Promise((ok, bad) => { const r = new FileReader(); r.onload = () => ok(r.result.split(",")[1]); r.onerror = bad; r.readAsDataURL(f); });

/* ---------- sub-tabs ---------- */
function showTab(man) {
  $("#tabImp").ariaSelected = !man; $("#tabMan").ariaSelected = man;
  $("#tabImp").tabIndex = man ? -1 : 0; $("#tabMan").tabIndex = man ? 0 : -1;
  $("#pImp").hidden = man; $("#pMan").hidden = !man;
}
on("#tabImp", "click", () => showTab(false));
on("#tabMan", "click", () => showTab(true));
on(".subtabs", "keydown", e => { if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return; const man = !$("#pMan").hidden; showTab(!man); $(man ? "#tabImp" : "#tabMan").focus(); });
showTab(false);

/* ---------- state ---------- */
const STEPS = ["Data", "Settings", "Results"];
let step = 1, teeth = [], example = false, known = [], results = null, validation = {}, shown = 0, busy = false, lastError = null;

function settings() {
  const m = { M1: num($("#mM1").value), M2: num($("#mM2").value), M3: num($("#mM3").value) };
  return { age_sd: num($("#sSD").value), wear: $("input[name=wear]:checked").value, m, sex: $("#sSex").value,
    methods: $$(".method:checked").map(c => c.value), qc: $("#sQC").value, d15N_sd: num($("#sPrec").value) };
}
const num = v => v === "" || v == null ? null : Number(String(v).replace(",", "."));
const individuals = () => [...new Set(teeth.map(t => t.individual_id || t.specimen_id))];

function blockers() {
  const out = [];
  if (!teeth.length) return ["Add at least one tooth to continue."];
  for (const ind of individuals()) if (!teeth.some(t => (t.individual_id || t.specimen_id) === ind && t.age_at_death)) out.push(`Enter an age at death for ${ind}.`);
  const s = settings();
  const noM = [...new Set(teeth.map(t => t.tooth))].sort().filter(k => k in s.m && (s.m[k] == null || isNaN(s.m[k])));
  if (s.wear === "gaastra" && noM.length) out.push(`Fill in M for ${noM.join(" and ")}, or choose the linear rate.`);
  if (s.age_sd == null || isNaN(s.age_sd) || s.age_sd <= 0) out.push("Age uncertainty must be a positive number.");
  if (s.d15N_sd == null || isNaN(s.d15N_sd) || s.d15N_sd <= 0) out.push("δ15N precision must be a positive number.");
  return out;
}

function render() {
  const ready = teeth.length > 0, block = blockers(), canResults = ready && !block.length;
  $("#steps").innerHTML = STEPS.map((s, i) => `<li><button class="tab" data-go="${i + 1}" ${i + 1 === step ? 'aria-current="step"' : ""} ${(i && !ready) || (i === 2 && !canResults) ? "disabled" : ""}>${i + 1} ${s}</button></li>`).join("");
  $$("main > section").forEach(s => s.hidden = +s.dataset.step !== step);
  $("#back").disabled = step === 1;
  $("#next").disabled = engine !== "ready" || busy || step === 3 || !ready || (step === 2 && !canResults);
  $("#next").textContent = step < 3 ? `Next: ${STEPS[step]}` : "Next";
  const slices = teeth.reduce((a, t) => a + t.slices.length, 0);
  const s = settings();
  $("#stat").innerHTML = engine === "loading" ? "Loading the analysis engine. The first visit takes a minute or two while it downloads."
    : engine === "failed" ? `<b>The analysis engine could not load. ${esc(engineError)} Reload the page to try again.</b>`
    : busy ? "Running the analysis." : !ready ? "No data loaded. <b>Add at least one tooth to continue.</b>"
    : `${teeth.length} teeth, ${slices} slices. Brown 1960. ${s.wear === "gaastra" ? "Gaastra" : "Linear"} wear. ${s.methods.length} methods.${example ? " Simulated example." : ""}`
      + (step >= 2 && block.length ? ` <b>${esc(block[0])}</b>` : "")
      + (lastError ? ` <b>${esc(lastError)}</b>` : "");
}
const go = async n => {
  if (n === 3) {
    busy = true; render();
    try { await analyse(); lastError = null; } catch (e) { busy = false; lastError = e.message; render(); return; }
    busy = false;
  }
  step = n; render(); $("#main").focus({ preventScroll: true });
};
on("#steps", "click", e => { const b = e.target.closest("[data-go]"); if (b && !b.disabled) go(+b.dataset.go); });
on("#back", "click", () => go(step - 1));
on("#next", "click", () => go(step + 1));
const changed = () => { lastError = null; render(); };
$$("input[name=wear], .method, #sSD, #sPrec, #sSex, #sQC, .wp").forEach(el => el.addEventListener("input", changed));
$$("input[name=wear], .method").forEach(el => el.addEventListener("change", changed));

/* ---------- teeth list ---------- */
const PART = { "root truncated": "crown only", "cusp missing": "from the cervix", fragment: "needs an anchor" };
function showTeeth(issues = []) {
  $("#specTable tbody").innerHTML = teeth.map((t, i) => `<tr><td>${esc(t.specimen_id)}</td><td>${esc(t.tooth)}</td><td class="n">${t.slices.length}</td><td>${esc(t.status)}</td><td>Brown 1960 ${esc(t.tooth)}, ${PART[t.status] || "crown and root"}</td><td style="white-space:nowrap"><button class="lk" data-edit="${i}">Edit</button> &nbsp; <button class="lk" data-rm="${i}">Remove</button></td></tr>`).join("")
    || `<tr><td colspan="6" class="muted">None</td></tr>`;
  $("#issues").innerHTML = issues.map(m => `<li>${esc(m)}</li>`).join("") || `<li class="muted" style="list-style:none;margin-left:-20px">None</li>`;
}
function addTeeth(list, isExample, issues = []) {
  for (const t of list) teeth = teeth.filter(x => x.specimen_id !== t.specimen_id).concat([t]);
  example = isExample; results = null; lastError = null;
  const extra = teeth.filter(t => t.status === "root truncated").map(t => `${t.specimen_id} root slices are plotted but not dated (truncated root).`);
  showTeeth([...issues, ...extra]); render();
}
on("#loadExample", "click", async () => { const d = await post("/api/example"); teeth = []; addTeeth(d.teeth, true); say("Loaded the simulated example"); });
on("#getTemplate", "click", () => post("/api/template", undefined, "weanage_template.xlsx").catch(e => say(e.message)));

/* ---------- spreadsheet import ---------- */
let pending = null;
const mapKey = head => "weanage-map:" + head.join("\n");
async function takeFile(f) {
  if (!f) return;
  if (!/\.(csv|xlsx)$/i.test(f.name)) return showTeeth([`Error: ${f.name} cannot be read. Use a .csv or .xlsx file.`]);
  try {
    pending = { name: f.name, data: await readFile(f) };
    const info = await post("/api/import", pending);
    let remembered = null;
    try { remembered = JSON.parse(localStorage.getItem(mapKey(info.headings))); } catch (e) {}
    const mapping = remembered || info.mapping;
    $("#map tbody").innerHTML = info.headings.map((h, i) => `<tr><td>${esc(h)}</td><td><select data-h="${esc(h)}" aria-label="Use ${esc(h)} as">${opts(info.options, mapping[h] || "Ignore")}</select></td><td>${esc(info.first[i])}</td></tr>`).join("");
    $("#mapNote").textContent = `${info.separator === ";" ? "Semicolon" : info.separator === "\t" ? "Tab" : "Comma"} separator and decimal ${info.decimal === "," ? "comma" : "point"} detected.`;
    $("#mapBlock").hidden = false;
    pending.headings = info.headings;
    await applyMapping();
  } catch (e) { showTeeth([`Error: ${e.message}`]); }
}
async function applyMapping() {
  const mapping = Object.fromEntries($$("#map select").map(s => [s.dataset.h, s.value]));
  try { localStorage.setItem(mapKey(pending.headings), JSON.stringify(mapping)); } catch (e) {}
  try {
    const d = await post("/api/import", { name: pending.name, data: pending.data, mapping });
    addTeeth(d.teeth, false); say(`Read ${d.teeth.length} teeth from ${pending.name}`);
  } catch (e) { showTeeth(e.message.split("\n").map(m => `Error: ${m}`)); }
}
on("#map", "change", applyMapping);
on("#drop", "click", () => $("#file").click());
on("#drop", "keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("#file").click(); } });
on("#drop", "dragover", e => { e.preventDefault(); $("#drop").classList.add("over"); });
on("#drop", "dragleave", () => $("#drop").classList.remove("over"));
on("#drop", "drop", e => { e.preventDefault(); $("#drop").classList.remove("over"); takeFile(e.dataTransfer.files[0]); });
on("#file", "change", e => { takeFile(e.target.files[0]); e.target.value = ""; });

/* ---------- project files ---------- */
on("#openProject", "click", () => $("#projFile").click());
on("#projFile", "change", async e => {
  const f = e.target.files[0]; e.target.value = "";
  if (!f) return;
  try {
    const d = await post("/api/open-project", { name: f.name, data: await readFile(f) });
    teeth = []; addTeeth(d.teeth, false); loadSettings(d.settings); say(`Opened ${f.name}`);
  } catch (err) { showTeeth([`Error: ${err.message}`]); }
});
function loadSettings(s) {
  $("#sSD").value = s.age_sd; $(s.wear === "gaastra" ? "#wearG" : "#wearL").checked = true;
  $("#mM1").value = s.m.M1 ?? ""; $("#mM2").value = s.m.M2 ?? ""; $("#mM3").value = s.m.M3 ?? 150;
  $("#sSex").value = s.sex; $("#sQC").value = s.qc; $("#sPrec").value = s.d15N_sd;
  $$(".method").forEach(c => c.checked = c.disabled || s.methods.includes(c.value));
  render();
}

/* ---------- known-age set ---------- */
on("#importKnown", "click", () => $("#knownFile").click());
on("#knownFile", "change", async e => {
  const f = e.target.files[0]; e.target.value = "";
  if (!f) return;
  try {
    known = (await post("/api/known-age", { name: f.name, data: await readFile(f) })).animals;
    $("#knownNote").textContent = `${f.name}: ${known.length} animals loaded`;
  } catch (err) { say(err.message); }
});

/* ---------- spreadsheet grid ---------- */
const grid = $("#manual tbody");
const COLS = [["d15N", ""], ["d13C", "o"], ["cn_ratio", "o"], ["pct_C", "o"], ["pct_N", "o"], ["replicate", "o"]];
const LABEL = { d15N: "δ15N", d13C: "δ13C", cn_ratio: "C:N", pct_C: "%C", pct_N: "%N", replicate: "Replicate" };
function addRow(v = {}) {
  const pos = v.position ?? ([...grid.rows].reduce((m, r) => Math.max(m, +r.dataset.pos), 0) + 1);
  grid.insertAdjacentHTML("beforeend", `<tr data-pos="${pos}"><td class="rn"></td>${COLS.map(([k, c]) => `<td class="${c}"><input inputmode="decimal" data-k="${k}" value="${esc(v[k] ?? "")}"></td>`).join("")}<td><button class="lk del">Delete</button></td></tr>`);
  number();
}
/* Each row keeps its slice position. Deleting a row never renumbers the others, so their ages stay correct. */
function number() {
  [...grid.rows].forEach(r => {
    const n = r.dataset.pos;
    r.cells[0].textContent = n;
    r.querySelectorAll("input").forEach(i => i.ariaLabel = `${LABEL[i.dataset.k]}, slice ${n}`);
    r.querySelector(".del").ariaLabel = `Delete slice ${n}`;
  });
}
for (let i = 0; i < 3; i++) addRow();
on("#addRow", "click", () => { addRow(); grid.lastChild.querySelector("input").focus(); });
grid.addEventListener("click", e => { if (e.target.matches(".del")) { e.target.closest("tr").remove(); number(); } });
grid.addEventListener("keydown", e => {
  if (e.key !== "Enter" || !e.target.dataset.k) return;
  e.preventDefault();
  const tr = e.target.closest("tr");
  if (!tr.nextElementSibling) addRow();
  tr.nextElementSibling.querySelector(`[data-k="${e.target.dataset.k}"]`).focus();
});
grid.addEventListener("paste", e => {
  const text = e.clipboardData.getData("text");
  if (!e.target.dataset.k || !/[\t\n]/.test(text)) return;
  e.preventDefault();
  let tr = e.target.closest("tr");
  const start = COLS.findIndex(([k]) => k === e.target.dataset.k);
  for (const line of text.trim().split(/\r?\n/)) {
    if (!tr) { addRow(); tr = grid.lastChild; }
    line.split("\t").forEach((v, i) => { const inp = tr.querySelector(`[data-k="${(COLS[start + i] || [])[0]}"]`); if (inp) inp.value = v.trim(); });
    tr = tr.nextElementSibling;
  }
});
on("#toggleCols", "click", e => { const wide = $("#manual").classList.toggle("wide"); e.target.textContent = wide ? "Fewer columns" : "More columns"; e.target.ariaExpanded = wide; });
const caption = () => $("#slCap").textContent = $("#mFrom").value ? `Slices, numbered from the ${$("#mFrom").value.toLowerCase()}` : "Slices";
on("#mFrom", "change", caption);

/* ---------- inline errors ---------- */
let errN = 0;
function flag(el, msg) {
  el.ariaInvalid = "true";
  el.insertAdjacentHTML("afterend", `<span class="ferr" id="ferr${++errN}">${msg}</span>`);
  el.setAttribute("aria-describedby", "ferr" + errN);
}
function unflag(el) {
  if (el.ariaInvalid !== "true") return;
  el.nextElementSibling.remove(); el.removeAttribute("aria-invalid"); el.removeAttribute("aria-describedby");
}
on("#pMan", "input", e => unflag(e.target));
on("#pMan", "change", e => unflag(e.target));

function parseAge(text) {
  const parts = String(text).replace(/,/g, ".").replace(/to/g, "-").replace(/[–—]/g, "-").split("-").map(s => s.trim()).filter(Boolean).map(Number);
  if (!parts.length || parts.some(isNaN) || parts.length > 2 || parts[0] > parts[parts.length - 1]) return null;
  return [parts[0], parts[parts.length - 1]];
}

on("#addTooth", "click", () => {
  $$("#pMan [aria-invalid]").forEach(unflag);
  const v = s => $(s).value.trim(), issues = [];
  const req = [["Specimen ID", "#mSpec"], ["Species", "#mSpecies"], ["Tooth", "#mTooth"], ["Tooth status", "#mStatus"], ["Position measured from", "#mFrom"], ["Slice width", "#mWidth"], ["Age at death", "#mDeath"]];
  const missing = req.filter(([, s]) => !v(s));
  missing.forEach(([, s]) => flag($(s), "Required"));
  if (missing.length) return showTeeth([`Error: Fill in ${missing.map(([n]) => n).join(", ")}.`]);
  const death = parseAge(v("#mDeath")), width = num(v("#mWidth")), cervix = v("#mCervix") ? num(v("#mCervix")) : null;
  if (!death) { flag($("#mDeath"), "A number or a range such as 20 to 24"); issues.push("Error: Age at death must be a number or a range such as 20 to 24."); }
  if (isNaN(width) || width <= 0) { flag($("#mWidth"), "A positive number"); issues.push("Error: Slice width must be a positive number."); }
  const slices = [];
  [...grid.rows].forEach(r => {
    const get = k => r.querySelector(`[data-k="${k}"]`), pos = +r.dataset.pos;
    const d = get("d15N");
    if (!d.value.trim()) { flag(d, "Missing"); issues.push(`Error: ${v("#mSpec")}, slice ${pos}: δ15N is missing.`); return; }
    if (isNaN(num(d.value))) { flag(d, "Not a number"); issues.push(`Error: ${v("#mSpec")}, slice ${pos}: δ15N is not a number.`); return; }
    const opt = k => get(k).value.trim() ? num(get(k).value) : null;
    slices.push({ position: pos, d15N: num(d.value), d13C: opt("d13C"), cn_ratio: opt("cn_ratio"), pct_C: opt("pct_C"), pct_N: opt("pct_N"), collagen_yield_pct: null, replicate: get("replicate").value.trim() || null });
  });
  const n = [...grid.rows].reduce((m, r) => Math.max(m, +r.dataset.pos), 0), status = v("#mStatus");
  const more = (s, msg, issue) => { $("#moreFields").open = true; flag($(s), msg); issues.push(issue); };
  if (cervix !== null && cervix > n) more("#mCervix", `Only ${n} slices entered`, `Error: The cervix is at slice ${cervix}, but only ${n} slices are entered.`);
  if (status === "fragment") { flag($("#mStatus"), "Needs a known position or age"); issues.push("Error: A fragment needs at least one sample with a known position or age, which this version cannot take yet."); }
  if (v("#mFrom") !== "Cervix" && cervix === null) more("#mCervix", "Needed to date the slices", "Error: Enter the cervix position.");
  if (v("#mFrom") === "Cervix" && $("#mUnit").value === "slice") more("#mUnit", "Use mm when measuring from the cervix", "Error: Positions measured from the cervix must be in mm.");
  if (!n) issues.push("Error: Enter at least one slice.");
  if (issues.some(m => m.startsWith("Error"))) return showTeeth(issues);
  addTeeth([{ specimen_id: v("#mSpec"), species: v("#mSpecies"), tooth: v("#mTooth"), status, position_from: v("#mFrom").toLowerCase(), slices,
    individual_id: v("#mInd") || null, site: v("#mSite") || null, sex: null, position_unit: $("#mUnit").value, slice_width_mm: width, cervix_position: cervix, age_at_death: death }], false, issues);
  say(`Added ${v("#mSpec")}`);
});

on("#specTable", "click", e => {
  const rm = e.target.dataset.rm, ed = e.target.dataset.edit;
  if (rm) { const [t] = teeth.splice(rm, 1); results = null; showTeeth(); render(); say(`Removed ${t.specimen_id}`); }
  if (ed) {
    const t = teeth[ed];
    showTab(true); $$("#pMan [aria-invalid]").forEach(unflag);
    const from = t.position_from[0].toUpperCase() + t.position_from.slice(1);
    [["#mSpec", t.specimen_id], ["#mSpecies", t.species], ["#mTooth", t.tooth], ["#mStatus", t.status], ["#mFrom", from], ["#mInd", t.individual_id], ["#mSite", t.site],
      ["#mUnit", t.position_unit], ["#mWidth", t.slice_width_mm], ["#mCervix", t.cervix_position], ["#mDeath", t.age_at_death ? (t.age_at_death[0] === t.age_at_death[1] ? t.age_at_death[0] : `${t.age_at_death[0]} to ${t.age_at_death[1]}`) : ""]]
      .forEach(([s, x]) => $(s).value = x ?? "");
    grid.innerHTML = "";
    [...t.slices].sort((a, b) => a.position - b.position).forEach(s => addRow(s));
    caption(); $("#mSpec").focus(); say(`Editing ${t.specimen_id}. Press Add tooth to replace it.`);
  }
});

/* ---------- results ---------- */
async function analyse() {
  const d = await post("/api/analyse", { teeth, settings: settings(), known });
  results = d.results; validation = d.validation; shown = 0;
  $("#indPick").hidden = results.length < 2;
  $("#sInd").innerHTML = results.map((r, i) => `<option value="${i}">${esc(r.individual)}</option>`).join("");
  showResult();
}
on("#sInd", "change", e => { shown = +e.target.value; showResult(); });
const activeRefs = () => $$(".ref:checked").map(c => c.value);

function showResult() {
  const r = results[shown], h = r.headline, refs = r.references.filter(x => activeRefs().includes(x.name));
  $("#resTitle").textContent = `${r.individual}, ${r.teeth.join(", ")} joined`;
  const probs = refs.filter(x => r.probabilities[x.name] != null).map(x => `before ${x.kind === "Natural" ? "natural weaning" : "managed separation"} is ${r.probabilities[x.name].toFixed(2)}`);
  $("#summary").textContent = h.completion == null ? "The logistic fit gives no completion age within the sampled ages."
    : `Weaning completed at ${f1(h.completion)} months (95% interval ${range(h.low, h.high)}).`
      + (probs.length ? ` The probability that it ended ${probs.join(", and ")}.` : "")
      + (r.methods.filter(m => m.completion != null).length > 1 ? ` The ${r.methods.filter(m => m.completion != null).length} methods place completion between ${f1(r.spread[0])} and ${f1(r.spread[1])} months.` : "");
  $("#t1 tbody").innerHTML = rows([["Midpoint", f1(h.midpoint), range(h.mid_low, h.mid_high)], ["Completion", f1(h.completion), range(h.low, h.high)]], [1, 2]);
  $("#t2 tbody").innerHTML = rows(refs.map(x => [x.name, x.kind, x.low === x.high ? `${x.low}` : `${x.low} to ${x.high}`, r.probabilities[x.name] == null ? "none" : r.probabilities[x.name].toFixed(2)]), [2, 3]);
  $("#t2note").textContent = `Compared with completion. ${r.sex === "unknown" ? "Natural range pools both sexes. " : ""}${r.n_draws} draws.`;
  const val = n => validation[n] || [null, null];
  const sign = x => { if (x == null) return "none"; const t = Math.abs(x).toFixed(1); return (t === "0.0" ? "" : x > 0 ? "+" : "−") + t; };
  $("#methods tbody").innerHTML = rows(r.methods.map(m => [m.name, f1(m.completion), range(m.low, m.high), f1(val(m.name)[0]), sign(val(m.name)[1])]), [1, 2, 3, 4]);
  $("#t3note").textContent = known.length ? `Months. Error is the mean absolute difference from the known weaning age of ${known.length} animals. Bias is the mean signed difference.`
    : "Months. Error and bias need a known-age set, imported under Settings.";
  $("#warnings").innerHTML = r.warnings.map(w => `<li>${esc(w)}</li>`).join("");
  $("#notes").innerHTML = r.notes.map(w => `<li>${esc(w)}</li>`).join("");
  $("#cmpBox").hidden = results.length < 2;
  $("#cmpT tbody").innerHTML = rows(results.map(x => [esc(x.individual), f1(x.headline.completion), range(x.headline.low, x.headline.high)]), [1, 2]);
  drawChart(r, refs); drawForest(r, refs);
}

/* Natural weaning is drawn first in the lighter shade, managed separation on top in the darker one. */
const shade = x => x.kind === "Natural" ? "--ref" : "--band";
const byShade = refs => [...refs].sort((a, b) => (b.kind === "Natural") - (a.kind === "Natural"));
function ticks(lo, hi, step) { const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6)); return out; }
const MARK = { M1: (x, y) => `<circle cx="${x}" cy="${y}" r="3.6"/>`, M2: (x, y) => `<path d="M${x},${y - 4.4}l4.2,7.4h-8.4z"/>`, M3: (x, y) => `<rect x="${x - 3.2}" y="${y - 3.2}" width="6.4" height="6.4"/>` };

function drawChart(r, refs) {
  const W = 560, H = 340, L = 50, R = 12, T = 14, B = 46;
  const ages = r.points.map(p => p.age), ys = r.points.map(p => p.d15N);
  const x0 = Math.floor(Math.min(...ages) - 1), x1 = Math.ceil(Math.max(...ages) + 1);
  const y0 = Math.floor(Math.min(...ys) - 0.5), y1 = Math.ceil(Math.max(...ys) + 0.5);
  const X = a => L + (a - x0) / (x1 - x0) * (W - L - R), Y = v => T + (y1 - v) / (y1 - y0) * (H - T - B);
  const c = r.curve, mid = r.headline.midpoint;
  const band = c.low ? `<polygon points="${c.t.map((t, i) => `${X(t)},${Y(c.high[i])}`).join(" ")} ${c.t.map((t, i) => `${X(t)},${Y(c.low[i])}`).reverse().join(" ")}" fill="var(--muted)" opacity=".22"/>` : "";
  const xstep = x1 - x0 > 30 ? 6 : 4;
  $("#chart").innerHTML = `<rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="var(--bg)" stroke="var(--ink)"/>`
    + byShade(refs).map(x => { const a = X(Math.max(x.low, x0)), b = X(Math.min(x.high, x1)); return `<rect x="${a}" y="${T + 1}" width="${Math.max(b - a, 1.5)}" height="${H - T - B - 2}" fill="var(${shade(x)})"/>`; }).join("")
    + byShade(refs).map((x, k) => `<text x="${X(Math.min(Math.max(...refs.map(r => r.high)), x1)) + 4}" y="${T + 14 + k * 15}">${x.kind === "Natural" ? "natural" : "separation"} ${x.low === x.high ? x.low : `${x.low} to ${x.high}`}</text>`).join("")
    + ticks(y0, y1, 1).map(v => `<path stroke="var(--ink)" d="M${L - 5},${Y(v)}H${L}"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end">${v}</text>`).join("")
    + ticks(x0, x1, xstep).map(a => `<path stroke="var(--ink)" d="M${X(a)},${H - B}v5"/><text x="${X(a)}" y="${H - B + 18}" text-anchor="middle">${a}</text>`).join("")
    + `<text x="${(L + W - R) / 2}" y="${H - 8}" text-anchor="middle">Age at formation (months)</text><text transform="translate(14 ${(T + H - B) / 2}) rotate(-90)" text-anchor="middle">δ15N (‰ AIR)</text>`
    + `<clipPath id="cp"><rect x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}"/></clipPath><g clip-path="url(#cp)">${band}`
    + `<path d="${c.t.map((t, i) => `${i ? "L" : "M"}${X(t)},${Y(c.y[i])}`).join("")}" fill="none" stroke="var(--ink)" stroke-width="1.8"/>`
    + (mid != null ? `<path d="M${X(mid)},${T}V${H - B}" stroke="var(--ink)" stroke-dasharray="2 3"/>` : "")
    + `<g fill="var(--bg)" stroke="var(--ink)" stroke-width="1.3">${r.points.map(p => MARK[p.tooth](X(p.age), Y(p.d15N))).join("")}</g></g>`;
  const lx = W - R - 112, ly = T + 70, ts = [...new Set(r.points.map(p => p.tooth))];
  $("#chart").innerHTML += `<g fill="var(--bg)" stroke="var(--ink)" stroke-width="1.3">${ts.map((t, i) => MARK[t](lx, ly - 4 + i * 18)).join("")}</g>`
    + ts.map((t, i) => `<text x="${lx + 12}" y="${ly + i * 18}">${t}</text>`).join("");
}

function drawForest(r, refs) {
  const ms = r.methods.filter(m => m.completion != null);
  const W = 520, L = 132, R = 12, T = 6, rowH = 24, base = T + Math.max(ms.length, 1) * rowH + 4;
  $("#forest").setAttribute("viewBox", `0 0 ${W} ${base + 40}`);
  const vals = ms.flatMap(m => [m.completion, m.low, m.high]).concat(refs.flatMap(x => [x.low, x.high])).filter(v => v != null);
  const lo = Math.floor(Math.min(...vals)), hi = Math.ceil(Math.max(...vals));
  const X = a => L + (a - lo) / (hi - lo) * (W - L - R);
  $("#forest").innerHTML = byShade(refs).map(x => `<rect x="${X(x.low)}" y="${T}" width="${Math.max(X(x.high) - X(x.low), 1.5)}" height="${base - T}" fill="var(${shade(x)})"/>`).join("")
    + ms.map((m, i) => { const y = T + 12 + i * rowH; return `<text x="0" y="${y + 4}">${m.name}</text>` + (m.low != null ? `<path stroke="var(--ink)" stroke-width="1.3" d="M${X(m.low)},${y}H${X(m.high)}M${X(m.low)},${y - 4}v8M${X(m.high)},${y - 4}v8"/>` : "") + `<circle cx="${X(m.completion)}" cy="${y}" r="3.6" fill="var(--ink)"/>`; }).join("")
    + `<path stroke="var(--ink)" d="M${L},${base}H${W - R}"/>`
    + ticks(lo, hi, hi - lo > 12 ? 2 : 1).map(a => `<path stroke="var(--ink)" d="M${X(a)},${base}v5"/><text x="${X(a)}" y="${base + 18}" text-anchor="middle">${a}</text>`).join("")
    + `<text x="${(L + W - R) / 2}" y="${base + 34}" text-anchor="middle">Completion (months)</text>`;
}

/* ---------- figures and exports ---------- */
function svgText(svg) {
  const css = getComputedStyle(document.documentElement);
  let s = new XMLSerializer().serializeToString(svg);
  for (const v of ["--bg", "--ink", "--muted", "--band", "--ref", "--line", "--side"]) s = s.split(`var(${v})`).join(css.getPropertyValue(v).trim());
  return s.replace("<svg", `<svg xmlns="http://www.w3.org/2000/svg" font-family="Arial, sans-serif" font-size="12"`);
}
on("#saveFig", "click", () => {
  const prev = document.documentElement.dataset.theme;
  setDark(false);
  const s = svgText($("#chart")), name = `${results[shown].individual}_figure1`;
  setDark(prev === "dark");
  saveBlob(new Blob([s], { type: "image/svg+xml" }), name + ".svg");
  const img = new Image();
  img.onload = () => { const c = document.createElement("canvas"); c.width = 1120; c.height = 680; const g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height); c.toBlob(b => saveBlob(b, name + ".png")); };
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(s);
});
function figures() {
  const prev = document.documentElement.dataset.theme, out = {}, keep = shown;
  setDark(false);
  results.forEach((r, i) => { shown = i; showResult(); out[r.individual] = { fig1: svgText($("#chart")), fig2: svgText($("#forest")) }; });
  shown = keep; showResult(); setDark(prev === "dark");
  return out;
}
const exportBody = () => ({ results: results.map(r => ({ ...r, references: r.references.filter(x => activeRefs().includes(x.name)) })), settings: settings(), validation });
on("#expReport", "click", () => post("/api/report", { ...exportBody(), figures: figures() }, "weanage_report.html").catch(e => say(e.message)));
on("#expCSV", "click", () => post("/api/estimates", exportBody(), "weanage_estimates.csv").catch(e => say(e.message)));
on("#expProject", "click", () => post("/api/project", { teeth, settings: settings() }, "project.weanage").catch(e => say(e.message)));
$$(".ref").forEach(c => c.addEventListener("change", () => { if (results) showResult(); }));

showTeeth();
render();
