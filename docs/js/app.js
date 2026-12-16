/* Casebook — single-page app. Hash routes, progress in localStorage, Python in a Web Worker. */
"use strict";

const BASE = new URL(".", document.baseURI).href;
const PHASES = {
  1: "Foundations", 2: "Real exports", 3: "Linking", 4: "Time and place", 5: "Networks, money and text", 6: "Casework",
};
const TYPES = { build: "Build", fix: "Fix", predict: "Predict", translate: "Translate", brief: "Brief" };
const TAGS = {
  "rows-extra": "More rows than expected: duplicates, or a join that multiplied rows",
  "rows-missing": "Fewer rows than expected: a filter too strict, or a join that dropped rows",
  columns: "Missing or misnamed columns",
  value: "Values not right: aggregation level, filter, or calculation",
  type: "The result has the wrong type",
  naming: "The expected variable was not defined",
  error: "A check could not run on the result",
};
const UNLOCK_CHECKS = 3;
const UNLOCK_MINUTES = 15;

/* ------------------------------------------------------------------ utilities */
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const md = (s) => (window.marked ? marked.parse(s || "") : `<pre>${esc(s)}</pre>`);
const fmtBytes = (b) => (b > 1e6 ? (b / 1e6).toFixed(1) + " MB" : Math.max(1, Math.round(b / 1e3)) + " kB");
const fmtInt = (n) => Number(n).toLocaleString("en-GB");
const cache = {};
async function getJSON(path) {
  if (!cache[path]) {
    cache[path] = fetch(BASE + path).then((r) => {
      if (!r.ok) throw new Error(`${path}: ${r.status}`);
      return r.json();
    });
  }
  return cache[path];
}

/* ------------------------------------------------------------------ progress store */
const Store = {
  key: "casebook.v1",
  ok: true,
  mem: null,
  load() {
    if (this.mem) return this.mem;
    let d = null;
    try { d = JSON.parse(localStorage.getItem(this.key) || "null"); } catch (e) { this.ok = false; }
    this.mem = d || { version: 1, started: new Date().toISOString(), ex: {}, mistakes: {}, days: [] };
    this.mem.ex ||= {}; this.mem.mistakes ||= {}; this.mem.days ||= [];
    return this.mem;
  },
  save() {
    try { localStorage.setItem(this.key, JSON.stringify(this.mem)); this.ok = true; }
    catch (e) { this.ok = false; }
  },
  ex(id) {
    const d = this.load();
    d.ex[id] ||= { status: "new", checks: 0, changedChecks: 0, seconds: 0, hints: 0, solutionSeen: false };
    return d.ex[id];
  },
  touchDay() {
    const d = this.load();
    const today = new Date().toISOString().slice(0, 10);
    if (!d.days.includes(today)) { d.days.push(today); this.save(); }
  },
};

/* ------------------------------------------------------------------ Python runner */
const Runner = {
  worker: null, seq: 0, pending: new Map(), ready: null, onstatus: () => {},
  start() {
    if (this.worker) return this.ready;
    this.worker = new Worker(BASE + "js/worker.js");
    this.worker.onmessage = (e) => {
      const m = e.data;
      if (m.type === "status") { this.status = m.text; this.onstatus(m.text); return; }
      const p = this.pending.get(m.id);
      if (!p) return;
      this.pending.delete(m.id);
      m.ok ? p.resolve(m.data) : p.reject(new Error(m.error));
    };
    this.ready = this.call("init", { base: BASE });
    return this.ready;
  },
  call(cmd, args) {
    const id = ++this.seq;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.worker.postMessage({ id, cmd, args });
    });
  },
  async ensure(files, packages) { await this.start(); return this.call("ensure", { base: BASE, files, packages }); },
  stop() {
    if (!this.worker) return;
    this.worker.terminate();
    this.worker = null;
    for (const p of this.pending.values()) p.reject(new Error("Stopped. Python is restarting; run again when it is ready."));
    this.pending.clear();
    this.start();
  },
};

/* ------------------------------------------------------------------ course data */
let COURSE = null;
async function course() {
  if (!COURSE) COURSE = (await getJSON("course.json")).exercises.sort((a, b) => a.id - b.id);
  return COURSE;
}
function isDone(e) { const s = Store.load().ex[e.id]; return s && s.status === "passed"; }
async function nextExercise() {
  const list = await course();
  return list.find((e) => !isDone(e)) || null;
}
function statusLabel(id) {
  const s = Store.load().ex[id];
  if (!s || s.status === "new") return `<span class="st">not started</span>`;
  if (s.status === "passed") return `<span class="st passed">done${s.solutionSeenBeforePass ? " · with solution" : ""}</span>`;
  return `<span class="st attempted">attempted</span>`;
}

/* ------------------------------------------------------------------ router */
const routes = [
  [/^#?\/?$/, viewToday], [/^#\/today$/, viewToday], [/^#\/course$/, viewCourse], [/^#\/ex\/(\d+)$/, viewExercise],
  [/^#\/cases$/, viewCases], [/^#\/data$/, viewData], [/^#\/data\/(.+)$/, viewDataset], [/^#\/reference$/, viewReference],
  [/^#\/reference\/(.+)$/, viewReference], [/^#\/progress$/, viewProgress], [/^#\/about$/, viewAbout],
];
let current = { route: null, exId: null };
async function route() {
  const h = location.hash || "#/today";
  for (const [re, fn] of routes) {
    const m = h.match(re);
    if (m) {
      current = { route: h, exId: null };
      const tab = h.split("/")[1] || "today";
      $$("nav.main a").forEach((a) => a.classList.toggle("active", a.dataset.tab === (tab === "ex" ? "course" : tab)));
      const main = $("main");
      main.innerHTML = `<p class="muted">Loading…</p>`;
      try { await fn(main, ...m.slice(1)); }
      catch (e) { main.innerHTML = `<div class="notice">Something went wrong: ${esc(e.message)}</div>`; console.error(e); }
      window.scrollTo(0, 0);
      updateDayCount();
      return;
    }
  }
  location.hash = "#/today";
}
window.addEventListener("hashchange", route);

async function updateDayCount() {
  const list = await course();
  const done = list.filter(isDone).length;
  $(".daycount").textContent = `${done} of ${list.length} done`;
}

/* ------------------------------------------------------------------ views: today */
async function viewToday(main) {
  const list = await course();
  const next = await nextExercise();
  const done = list.filter(isDone).length;
  const d = Store.load();
  const pct = Math.round((100 * done) / list.length);
  let html = `<p class="meta">${new Date().toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</p>`;
  if (!next) {
    html += `<h1>All done</h1><p class="lede">You have finished every exercise. The case files and the reference notes stay here to come back to.</p>`;
  } else {
    html += `<div class="today-card">
      <p class="meta">Exercise ${next.id} of ${list.length} · Week ${next.week} · ${PHASES[next.phase] || ""}</p>
      <h2>${esc(next.title)}</h2>
      <p><span class="typetag sc">${TYPES[next.type]}</span>${next.lang === "sql" ? "SQL" : next.type === "brief" ? "Writing" : "Python"} · about ${next.minutes} minutes</p>
      <p><a class="btn primary" href="#/ex/${next.id}" style="text-decoration:none">Start today's exercise</a></p>
    </div>`;
  }
  html += `<div class="progressbar" title="${pct}%"><span style="width:${pct}%"></span></div>
    <p class="muted">${done} of ${list.length} exercises done · practised on ${d.days.length} day${d.days.length === 1 ? "" : "s"}.</p>`;
  const attempted = list.filter((e) => (Store.load().ex[e.id] || {}).status === "attempted" && (!next || e.id !== next.id));
  if (attempted.length) {
    html += `<h2>Unfinished</h2><ul class="exlist">${attempted.map(exRow).join("")}</ul>`;
  }
  html += `<h2>How a session works</h2>
    <div class="prose"><ol>
    <li>Read the task and look at the data. Every dataset has a codebook in the <a href="#/data">Data Library</a>.</li>
    <li>Write the code as one short script. Every run starts from a clean state, so the script must do everything itself.</li>
    <li>Press <span class="sc">Check</span>. The checks test your result, not how you wrote the code.</li>
    <li>Stuck? Hints open one at a time. The solution unlocks after ${UNLOCK_CHECKS} checked attempts with changed code, or ${UNLOCK_MINUTES} minutes of work.</li>
    </ol>
    <p>The editor has no autocomplete on purpose. Keep the <a href="https://pandas.pydata.org/docs/reference/index.html" target="_blank" rel="noopener">pandas reference</a> and the <a href="https://www.sqlite.org/lang.html" target="_blank" rel="noopener">SQLite documentation</a> open in another tab instead.</p></div>`;
  main.innerHTML = html;
  if (!Store.ok) main.insertAdjacentHTML("afterbegin", `<div class="notice">Your browser does not allow this site to store progress. Everything works, but progress is lost when you close the tab.</div>`);
}

function exRow(e) {
  return `<li><span class="num">${e.id}</span><a href="#/ex/${e.id}">${esc(e.title)}</a>${statusLabel(e.id)}</li>`;
}

/* ------------------------------------------------------------------ views: course */
async function viewCourse(main) {
  const list = await course();
  const byPhase = {};
  for (const e of list) ((byPhase[e.phase] ||= {})[e.week] ||= []).push(e);
  let html = `<h1>Course</h1><p class="lede">Eighteen weeks in six phases, five exercises a week. Work through them in order; each builds on the ones before.</p>`;
  for (const [ph, weeks] of Object.entries(byPhase)) {
    html += `<section class="phase"><h2>Phase ${ph}: ${PHASES[ph]}</h2>`;
    for (const [wk, exs] of Object.entries(weeks)) {
      html += `<div class="weekrow"><div class="wk sc">Week ${wk}</div><ul class="exlist">${exs.map((e) => `<li><span class="num">${e.id}</span><a href="#/ex/${e.id}">${esc(e.title)}</a><span class="st">${TYPES[e.type]}${e.lang === "sql" ? " · sql" : ""} · ${statusLabel(e.id).replace(/<[^>]+>/g, "")}</span></li>`).join("")}</ul></div>`;
    }
    html += `</section>`;
  }
  main.innerHTML = html;
}

/* ------------------------------------------------------------------ views: exercise */
let timer = null;
async function viewExercise(main, idStr) {
  const id = Number(idStr);
  const list = await course();
  const meta = list.find((e) => e.id === id);
  if (!meta) { main.innerHTML = `<p>No exercise ${id}.</p>`; return; }
  const ex = await getJSON(`exercises/${String(id).padStart(3, "0")}.json`);
  const st = Store.ex(id);
  st.opened ||= new Date().toISOString();
  Store.touchDay();
  Store.save();
  current.exId = id;
  const catalog = await getJSON("data/catalog.json");
  const idx = list.findIndex((e) => e.id === id);
  const prev = list[idx - 1], next = list[idx + 1];
  const langName = ex.lang === "sql" ? "SQL" : ex.type === "brief" ? "Writing" : "Python";

  main.innerHTML = `
    <p class="meta">Week ${ex.week} · Exercise ${ex.id} of ${list.length} · Phase ${ex.phase}: ${PHASES[ex.phase]}</p>
    <h1>${esc(ex.title)}</h1>
    <p><span class="typetag sc">${TYPES[ex.type]}</span><span class="muted">${langName} · about ${ex.minutes} minutes</span></p>
    <div class="exercise">
      <div class="brief">
        <div class="tabs" role="tablist">
          <button data-t="task" class="active">Task</button>
          <button data-t="data">Data</button>
          ${ex.hints.length ? `<button data-t="hints">Hints <span class="count">${st.hints}/${ex.hints.length}</span></button>` : ""}
          ${ex.type !== "brief" && ex.type !== "predict" ? `<button data-t="solution">Solution</button>` : ""}
          <button data-t="notes">Notes</button>
        </div>
        <div class="tabpanel active prose" data-p="task">${ex.new ? `<details class="newbox" open><summary class="sc">New in this exercise</summary>${md(ex.new)}</details>` : ""}${md(ex.task)}</div>
        <div class="tabpanel prose" data-p="data">${dataPanel(ex, catalog)}</div>
        <div class="tabpanel prose" data-p="hints"></div>
        <div class="tabpanel prose" data-p="solution"></div>
        <div class="tabpanel" data-p="notes"><p class="muted">Notes for yourself, kept in this browser.</p><textarea class="notes">${esc(st.notes || "")}</textarea></div>
      </div>
      <div class="work"></div>
    </div>
    <hr>
    <p class="meta">${prev ? `<a href="#/ex/${prev.id}">← ${esc(prev.title)}</a>` : ""}${prev && next ? " &nbsp;·&nbsp; " : ""}${next ? `<a href="#/ex/${next.id}">${esc(next.title)} →</a>` : ""}</p>`;

  const tabs = $$(".brief .tabs button", main);
  const show = (t) => {
    tabs.forEach((b) => b.classList.toggle("active", b.dataset.t === t));
    $$(".brief .tabpanel", main).forEach((p) => p.classList.toggle("active", p.dataset.p === t));
    if (t === "hints") renderHints(main, ex);
    if (t === "solution") renderSolution(main, ex);
  };
  tabs.forEach((b) => b.addEventListener("click", () => show(b.dataset.t)));
  $(".notes", main).addEventListener("input", (e) => { Store.ex(id).notes = e.target.value; Store.save(); });

  const work = $(".work", main);
  if (ex.type === "brief") renderBrief(work, ex);
  else if (ex.type === "predict") renderPredict(work, ex);
  else renderEditor(work, ex);

  clearInterval(timer);
  timer = setInterval(() => {
    if (current.exId !== id || document.visibilityState !== "visible") return;
    Store.ex(id).seconds += 15;
    Store.save();
  }, 15000);
}

function dataPanel(ex, catalog) {
  const setup = ex.setup ? `<h3>Prepared before your code runs</h3><pre><code>${esc(ex.setup)}</code></pre>` : "";
  if (!ex.data.length) return `<p class="muted">This exercise brings its own data.</p>` + setup;
  const seen = new Set();
  return setup + ex.data.map((f) => {
    const c = catalog.find((d) => d.file === f || (d.file.endsWith("/") && f.startsWith(d.file)));
    if (!c || seen.has(c.slug)) return `<p><code>data/${esc(f)}</code></p>`;
    seen.add(c.slug);
    const cols = c.columns ? `<p class="muted">${c.columns.map((x) => `<code>${esc(x)}</code>`).join(" ")}</p>` : "";
    return `<h3>${esc(c.title)}</h3><p><code>data/${esc(f)}</code> · ${c.rows ? fmtInt(c.rows) + " rows · " : ""}${fmtBytes(c.bytes)} · <a href="#/data/${c.slug}">codebook</a></p>${cols}`;
  }).join("");
}

function renderHints(main, ex) {
  const st = Store.ex(ex.id);
  const p = $('[data-p="hints"]', main);
  let html = ex.hints.slice(0, st.hints).map((h, i) => `<div class="hint"><span class="sc muted">Hint ${i + 1}</span><br>${md(h)}</div>`).join("");
  if (st.hints < ex.hints.length) {
    html += `<p><button class="btn small">${st.hints ? "Next hint" : "Show the first hint"}</button></p>
      <p class="muted">Hints go from a direction, to a method, to nearly the code.</p>`;
  } else html += `<p class="muted">No more hints.</p>`;
  p.innerHTML = html;
  const b = $("button", p);
  if (b) b.addEventListener("click", () => {
    st.hints += 1; Store.save();
    const tab = $('.tabs button[data-t="hints"] .count', main);
    if (tab) tab.textContent = `${st.hints}/${ex.hints.length}`;
    renderHints(main, ex);
  });
}

function unlocked(ex) {
  const st = Store.ex(ex.id);
  return st.status === "passed" || st.changedChecks >= UNLOCK_CHECKS || st.seconds >= UNLOCK_MINUTES * 60;
}

function renderSolution(main, ex) {
  const st = Store.ex(ex.id);
  const p = $('[data-p="solution"]', main);
  if (!unlocked(ex)) {
    p.innerHTML = `<div class="locked">The solution unlocks after a real attempt: ${UNLOCK_CHECKS} checked runs with changed code
      (you have ${st.changedChecks}), or ${UNLOCK_MINUTES} minutes on this exercise (you have ${Math.floor(st.seconds / 60)}).</div>`;
    return;
  }
  if (!st.solutionSeen) {
    p.innerHTML = `<p>The solution is available.${st.status === "passed" ? "" : " Looking now is fine, but try one more time first if you are close."}</p><p><button class="btn">Show the solution</button></p>`;
    $("button", p).addEventListener("click", () => {
      st.solutionSeen = true;
      if (st.status !== "passed") st.solutionSeenBeforePass = true;
      Store.save(); renderSolution(main, ex);
    });
    return;
  }
  p.innerHTML = `<pre><code>${esc(ex.solution)}</code></pre>${md(ex.explanation)}`;
}

/* ------------------------------------------------------------------ editor */
function makeEditor(host, value, lang, readOnly = false) {
  const ta = document.createElement("textarea");
  ta.className = "code";
  ta.value = value;
  ta.spellcheck = false;
  ta.setAttribute("autocapitalize", "off");
  ta.setAttribute("autocomplete", "off");
  host.appendChild(ta);
  if (!window.CodeMirror) return { getValue: () => ta.value, setValue: (v) => (ta.value = v), on: (ev, f) => ta.addEventListener("input", f), ta };
  const cm = CodeMirror.fromTextArea(ta, {
    mode: lang === "sql" ? "text/x-sqlite" : "python", lineNumbers: true, indentUnit: 4, tabSize: 4, matchBrackets: true,
    readOnly, viewportMargin: Infinity, lineWrapping: false,
    extraKeys: {
      Tab: (c) => (c.somethingSelected() ? c.indentSelection("add") : c.replaceSelection("    ", "end")),
      "Shift-Tab": (c) => c.indentSelection("subtract"),
    },
  });
  cm.getInputField().setAttribute("autocorrect", "off");
  cm.getInputField().setAttribute("spellcheck", "false");
  return cm;
}

function renderEditor(work, ex) {
  const st = Store.ex(ex.id);
  work.innerHTML = `
    <div class="editor-wrap"></div>
    <div class="toolbar">
      <button class="btn run">Run</button>
      <button class="btn primary check">Check</button>
      <button class="btn small stop" hidden>Stop</button>
      <button class="btn small reset" title="Put the starter code back">Reset</button>
      <span class="kbd">Ctrl/⌘ + Enter runs · Shift + Enter checks</span>
      <span class="status"></span>
    </div>
    <div class="output"></div>`;
  const ed = makeEditor($(".editor-wrap", work), st.code ?? ex.starter, ex.lang);
  let saveT = null;
  ed.on("change", () => { clearTimeout(saveT); saveT = setTimeout(() => { Store.ex(ex.id).code = ed.getValue(); Store.save(); }, 400); });
  const statusEl = $(".status", work);
  const out = $(".output", work);
  const btns = $$(".run, .check", work);
  const stopBtn = $(".stop", work);
  Runner.onstatus = (t) => { statusEl.textContent = t === "Ready" ? "" : t; };
  if (!Runner.worker) statusEl.textContent = "Python loads the first time you run (about 10–20 seconds).";
  if (st.status === "passed") out.innerHTML = `<p class="verdict ok">Done. You passed this exercise${st.passedAt ? " on " + new Date(st.passedAt).toLocaleDateString("en-GB") : ""}.</p>`;

  async function go(check) {
    const code = ed.getValue();
    btns.forEach((b) => (b.disabled = true));
    stopBtn.hidden = false;
    out.innerHTML = `<p class="muted">${Runner.worker ? "Running…" : "Starting Python…"}</p>`;
    try {
      await Runner.ensure(ex.data, ex.packages || (ex.data.some((f) => f.endsWith(".xlsx")) ? ["openpyxl"] : []));
      const rep = await Runner.call("run", { id: ex.id, code, lang: ex.lang, setup: ex.setup });
      let html = renderReport(rep);
      if (check && !rep.error) {
        const res = await Runner.call("check", { id: ex.id, check: ex.check, solution: ex.solution, lang: ex.lang, setup: ex.setup });
        html = renderChecks(res, ex, code) + html;
      } else if (check && rep.error) {
        html = `<p class="verdict bad">Your code stopped with an error, so it could not be checked.</p>` + html;
        recordCheck(ex, code, false, ["error"]);
      }
      out.innerHTML = html;
    } catch (e) {
      out.innerHTML = `<pre class="error">${esc(e.message)}</pre>`;
    } finally {
      btns.forEach((b) => (b.disabled = false));
      stopBtn.hidden = true;
    }
  }
  $(".run", work).addEventListener("click", () => go(false));
  $(".check", work).addEventListener("click", () => go(true));
  stopBtn.addEventListener("click", () => Runner.stop());
  $(".reset", work).addEventListener("click", () => {
    if (confirm("Replace your code with the starter code?")) ed.setValue(ex.starter);
  });
  const keys = (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); go(false); }
    else if (e.key === "Enter" && e.shiftKey) { e.preventDefault(); go(true); }
  };
  work.addEventListener("keydown", keys);
}

function renderReport(rep) {
  let html = "";
  if (rep.stdout) html += `<pre class="stdout">${esc(rep.stdout)}</pre>`;
  if (rep.error) html += `<pre class="error">${esc(rep.error)}</pre>`;
  for (const f of rep.figures || []) html += `<img alt="figure" src="${f}">`;
  if (rep.result) html += `<div class="scroll">${rep.result}</div>`;
  if (!html) html = `<p class="muted">The code ran without output.</p>`;
  return html;
}

function recordCheck(ex, code, passed, tags) {
  const st = Store.ex(ex.id);
  st.checks += 1;
  if (code !== (st.lastChecked ?? ex.starter)) st.changedChecks += 1;
  st.lastChecked = code;
  if (passed && st.status !== "passed") { st.status = "passed"; st.passedAt = new Date().toISOString(); }
  else if (!passed && st.status === "new") st.status = "attempted";
  const m = Store.load().mistakes;
  for (const t of tags) if (t) m[t] = (m[t] || 0) + 1;
  Store.save();
  updateDayCount();
}

function renderChecks(res, ex, code) {
  const tags = res.results.filter((r) => !r.ok).map((r) => r.tag);
  recordCheck(ex, code, res.passed, res.passed ? [] : tags);
  const items = res.results.map((r) => `<li class="${r.ok ? "ok" : "bad"}">${esc(r.msg).replace(/`([^`]+)`/g, "<code>$1</code>")}</li>`).join("");
  const head = res.passed
    ? `<p class="verdict ok">All checks pass.</p><p class="muted">Read the solution and the explanation in the Solution tab: there is often a second way of doing it.</p>`
    : `<p class="verdict bad">Not yet.</p>`;
  return head + `<ul class="checks">${items}</ul>`;
}

/* ------------------------------------------------------------------ predict */
function renderPredict(work, ex) {
  const st = Store.ex(ex.id);
  work.innerHTML = `<div class="editor-wrap"></div>
    <div class="prose"><p><strong>${esc(ex.prompt || "What will the code produce?")}</strong></p>
    <p>Write down your prediction first. Then run the code and compare.</p>
    <p><input class="predict" type="text" inputmode="decimal" value="${esc(st.prediction ?? "")}" aria-label="Your prediction">
    <button class="btn primary go">Run and compare</button> <span class="status"></span></p></div>
    <div class="output"></div>`;
  makeEditor($(".editor-wrap", work), ex.code, "python", true);
  const out = $(".output", work);
  const statusEl = $(".status", work);
  Runner.onstatus = (t) => { statusEl.textContent = t === "Ready" ? "" : t; };
  if (st.status === "passed") out.innerHTML = `<p class="verdict ok">Done.</p>` + md(ex.explanation);
  $(".go", work).addEventListener("click", async () => {
    const guess = $(".predict", work).value.trim();
    if (!guess) { statusEl.textContent = "Write a prediction first."; return; }
    st.prediction = guess; Store.save();
    out.innerHTML = `<p class="muted">Running…</p>`;
    try {
      await Runner.ensure(ex.data, []);
      const r = await Runner.call("predict", { code: ex.code, setup: ex.setup, expr: ex.expr });
      if (r.error) { out.innerHTML = `<pre class="error">${esc(r.error)}</pre>`; return; }
      const actual = r.value;
      const num = Number(guess.replace(/[, _]/g, ""));
      const right = typeof actual === "number" ? Math.abs(num - actual) < 1e-9 : String(actual) === guess;
      st.checks += 1;
      st.status = "passed";
      st.passedAt ||= new Date().toISOString();
      st.predictedRight = right;
      Store.save(); updateDayCount();
      out.innerHTML = `<p class="verdict ${right ? "ok" : "bad"}">${right ? "Right." : "Not quite."} The answer is <code>${esc(typeof actual === "number" ? fmtInt(actual) : actual)}</code>; you said <code>${esc(guess)}</code>.</p>`
        + renderReport(r.report) + `<h3>Why</h3>` + md(ex.explanation);
    } catch (e) { out.innerHTML = `<pre class="error">${esc(e.message)}</pre>`; }
  });
}

/* ------------------------------------------------------------------ brief */
function renderBrief(work, ex) {
  const st = Store.ex(ex.id);
  work.innerHTML = `<p class="muted">Write your text here. It is saved in this browser.</p>
    <textarea class="brief">${esc(st.brief || "")}</textarea>
    <div class="toolbar"><button class="btn primary cmp">Compare with the model answer</button><span class="status"></span></div>
    <div class="output prose"></div>`;
  const ta = $("textarea", work);
  const statusEl = $(".status", work);
  const words = () => (ta.value.trim().match(/\S+/g) || []).length;
  const upd = () => { statusEl.textContent = `${words()} words`; };
  upd();
  ta.addEventListener("input", () => { st.brief = ta.value; Store.save(); upd(); });
  const reveal = () => {
    const out = $(".output", work);
    const checked = st.checklist || [];
    out.innerHTML = `<h3>Model answer</h3>${md(ex.model_answer)}<h3>Checklist</h3>
      <p class="muted">Tick what your own text does.</p>
      <div class="checklist">${ex.checklist.map((c, i) => `<label><input type="checkbox" data-i="${i}" ${checked[i] ? "checked" : ""}> ${md(c).replace(/^<p>|<\/p>\s*$/g, "")}</label>`).join("")}</div>
      <p><button class="btn done">Mark as done</button></p>`;
    $$("input[type=checkbox]", out).forEach((cbx) => cbx.addEventListener("change", () => {
      st.checklist ||= []; st.checklist[cbx.dataset.i] = cbx.checked; Store.save();
    }));
    $(".done", out).addEventListener("click", () => {
      st.status = "passed"; st.passedAt ||= new Date().toISOString(); Store.save(); updateDayCount();
      $(".done", out).replaceWith(Object.assign(document.createElement("p"), { className: "verdict ok", textContent: "Done." }));
    });
  };
  if (st.revealed) reveal();
  $(".cmp", work).addEventListener("click", () => {
    if (words() < (ex.min_words || 60)) { statusEl.textContent = `Write at least ${ex.min_words || 60} words first (${words()} now).`; return; }
    st.revealed = true; if (st.status === "new") st.status = "attempted"; Store.save(); reveal();
  });
}

/* ------------------------------------------------------------------ cases */
async function viewCases(main) {
  const cases = await getJSON("cases.json");
  const list = await course();
  let html = `<h1>Case Files</h1><p class="lede">Longer cases that run over several sessions. Each starts with a briefing and ends with a written finding. They unlock in order as you reach them in the course, but you can read the briefings now.</p>`;
  for (const c of cases) {
    const exs = list.filter((e) => e.case === c.case);
    html += `<section class="phase"><h2>${esc(c.title)}</h2><p class="meta">Weeks ${esc(c.weeks)} · ${exs.length} sessions</p>
      <div class="prose">${md(c.body)}</div><ul class="exlist">${exs.map(exRow).join("")}</ul></section>`;
  }
  main.innerHTML = html;
}

/* ------------------------------------------------------------------ data library */
async function viewData(main) {
  const cat = await getJSON("data/catalog.json");
  const groups = {};
  for (const d of cat) (groups[d.group] ||= []).push(d);
  const total = cat.reduce((a, d) => a + d.bytes, 0);
  let html = `<h1>Data Library</h1><p class="lede">Every dataset describes <em>Veldhaven</em>, an invented port city. All people, companies, numbers, plates, vessels and accounts are fictional, generated by one simulation so that they can be linked across sources.</p>
    <p class="muted">${cat.length} datasets, ${fmtBytes(total)} in all. Inside an exercise they are under <code>data/</code>.</p><div class="grid2">`;
  for (const [g, ds] of Object.entries(groups)) {
    html += `<div class="dsgroup"><h3>${esc(g)}</h3><ul class="dslist">${ds.map((d) => `<li><a href="#/data/${d.slug}">${esc(d.title)}</a><span class="size">${d.rows ? fmtInt(d.rows) + " rows · " : ""}${fmtBytes(d.bytes)}</span></li>`).join("")}</ul></div>`;
  }
  main.innerHTML = html + `</div>`;
}

async function viewDataset(main, slug) {
  const cat = await getJSON("data/catalog.json");
  const d = cat.find((x) => x.slug === slug);
  if (!d) { main.innerHTML = `<p>No dataset called ${esc(slug)}.</p>`; return; }
  const link = (f) => `<a href="${BASE}data/${f}" download>${esc(f)}</a>`;
  let html = `<p class="meta"><a href="#/data">Data Library</a> · ${esc(d.group)}</p><h1>${esc(d.title)}</h1>
    <dl class="facts"><dt>File</dt><dd>${d.files ? d.files.map((f) => link(f.name) + ` <span class="muted">(${fmtBytes(f.bytes)})</span>`).join("<br>") : `<code>data/${esc(d.file)}</code> · ${link(d.file)}`}</dd>
    ${d.rows ? `<dt>Rows</dt><dd>${fmtInt(d.rows)}${d.sheets ? ` across ${d.sheets} sheets` : ""}</dd>` : ""}
    <dt>Size</dt><dd>${fmtBytes(d.bytes)}</dd>
    ${d.sep && d.sep !== "," ? `<dt>Separator</dt><dd><code>${esc(d.sep)}</code></dd>` : ""}</dl>
    <div class="prose">${md(d.body)}</div>`;
  if (d.preview) html += `<h2>First rows</h2><div class="scroll">${d.preview}</div>`;
  main.innerHTML = html;
}

/* ------------------------------------------------------------------ reference */
async function viewReference(main, slug) {
  const notes = await getJSON("reference.json");
  if (slug) {
    const n = notes.find((x) => x.slug === slug);
    if (!n) { main.innerHTML = `<p>Not found.</p>`; return; }
    main.innerHTML = `<p class="meta"><a href="#/reference">Reference</a></p><h1>${esc(n.title)}</h1><div class="prose">${md(n.body)}</div>`;
    return;
  }
  main.innerHTML = `<h1>Reference</h1><p class="lede">Short notes on the things that go wrong most often, with links to the official documentation. Not a solution bank.</p>
    <ul class="exlist">${notes.map((n, i) => `<li><span class="num">${i + 1}</span><a href="#/reference/${n.slug}">${esc(n.title)}</a><span class="st">${esc(n.topic || "")}</span></li>`).join("")}</ul>`;
}

/* ------------------------------------------------------------------ progress */
async function viewProgress(main) {
  const list = await course();
  const d = Store.load();
  let html = `<h1>Progress</h1><p class="lede">Stored in this browser only. Export it to move to another device.</p>`;
  html += `<table class="list"><tr><th>Phase</th><th>Done</th><th>Attempted</th><th>Solution seen first</th><th>Time</th></tr>`;
  for (const ph of Object.keys(PHASES)) {
    const exs = list.filter((e) => String(e.phase) === ph);
    if (!exs.length) continue;
    const s = exs.map((e) => d.ex[e.id] || {});
    const mins = Math.round(s.reduce((a, x) => a + (x.seconds || 0), 0) / 60);
    html += `<tr><td>${ph}. ${PHASES[ph]}</td><td>${s.filter((x) => x.status === "passed").length} / ${exs.length}</td>
      <td>${s.filter((x) => x.status === "attempted").length}</td><td>${s.filter((x) => x.solutionSeenBeforePass).length}</td><td>${mins} min</td></tr>`;
  }
  html += `</table>`;
  const ms = Object.entries(d.mistakes).sort((a, b) => b[1] - a[1]);
  html += `<h2>What goes wrong most often</h2>`;
  html += ms.length ? `<table class="list"><tr><th>Kind of failed check</th><th>Times</th></tr>${ms.map(([t, n]) => `<tr><td>${esc(TAGS[t] || t)}</td><td>${n}</td></tr>`).join("")}</table>`
    : `<p class="muted">Nothing yet.</p>`;
  const pr = list.filter((e) => e.type === "predict").map((e) => d.ex[e.id]).filter((x) => x && x.status === "passed");
  if (pr.length) html += `<p>Predictions right: ${pr.filter((x) => x.predictedRight).length} of ${pr.length}.</p>`;
  html += `<h2>Move or reset</h2><p><button class="btn exp">Export progress</button> <label class="btn" style="display:inline-block">Import progress<input type="file" accept="application/json" class="imp" hidden></label> <button class="btn small rst">Reset everything</button></p>`;
  main.innerHTML = html;
  $(".exp", main).addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(Store.load(), null, 1)], { type: "application/json" });
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: `casebook-progress-${new Date().toISOString().slice(0, 10)}.json` });
    a.click();
  });
  $(".imp", main).addEventListener("change", async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      const data = JSON.parse(await f.text());
      if (!data.ex) throw new Error("not a progress file");
      if (!confirm("Replace the progress in this browser with the imported file?")) return;
      Store.mem = data; Store.save(); route();
    } catch (err) { alert("Could not import: " + err.message); }
  });
  $(".rst", main).addEventListener("click", () => {
    if (confirm("Delete all progress, code and notes in this browser? This cannot be undone.")) {
      try { localStorage.removeItem(Store.key); } catch (e) {}
      Store.mem = null; route();
    }
  });
}

/* ------------------------------------------------------------------ about */
async function viewAbout(main) {
  main.innerHTML = `<h1>About</h1><div class="prose">
  <p class="lede">Casebook is a self-study course in investigative data analysis: one exercise a day, about fifteen to thirty minutes, for eighteen weeks.</p>
  <p>It is meant for students who can write a little Python and want to become fluent at the part of data work that is hard to learn from tutorials: messy exports, joins that quietly go wrong, time zones, and turning an analysis into a careful written finding.</p>
  <h2>The data</h2>
  <p>All data describes <em>Veldhaven</em>, an invented port city with a container terminal, a reefer terminal, a distribution park and an industrial estate. A seeded simulation generates its inhabitants, companies, phones, cars, vessels and bank accounts, and the things they do over six months. Hidden in the ordinary activity are a few storylines, and some innocent coincidences that look like storylines.</p>
  <p>Nothing in the data is real. Number plates always contain a vowel or a Q, which real Dutch plates never do. Phone numbers come from a fictional range. Coordinates lie in the North Sea. Only the origin ports of cargo are real places.</p>
  <h2>How it works</h2>
  <p>Python (pandas, numpy, matplotlib, networkx) and SQL (SQLite) run in your browser through Pyodide. There is no server and no account. Progress, code and notes stay in your browser's local storage. The site keeps working offline once it has loaded, though each dataset is downloaded the first time an exercise uses it.</p>
  <h2>Rules for yourself</h2>
  <ul><li>No autocomplete and no assistant. The official documentation is allowed and encouraged.</li>
  <li>Write the whole script each time. No hidden state between runs.</li>
  <li>When the checks pass, read the explanation anyway.</li></ul>
  <h2>Sources and licence</h2>
  <p>Code under the MIT licence, exercises and data under CC BY 4.0. Source on <a href="https://github.com/JeroenK98/casebook-data-drills">GitHub</a>.</p></div>`;
}

/* ------------------------------------------------------------------ start */
if ("serviceWorker" in navigator && location.protocol === "https:") {
  navigator.serviceWorker.register(BASE + "sw.js").catch(() => {});
}
if (window.marked) marked.setOptions({ mangle: false, headerIds: false });
route();
