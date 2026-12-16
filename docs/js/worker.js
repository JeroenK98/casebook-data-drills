/* Runs Python in a Web Worker, so the page stays responsive and a runaway script can be stopped. */
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
importScripts(PYODIDE + "pyodide.js");

let py = null;
let cb = null;
const loaded = new Set();
const extras = new Set();

function status(text) { postMessage({ type: "status", text }); }

async function init(base) {
  status("Loading Python…");
  py = await loadPyodide({ indexURL: PYODIDE });
  status("Loading pandas, numpy, matplotlib, networkx…");
  await py.loadPackage(["pandas", "numpy", "matplotlib", "networkx", "sqlite3"]);
  const src = await (await fetch(base + "py/casebook.py", { cache: "no-cache" })).text();
  py.FS.mkdirTree("/home/pyodide/lib");
  py.FS.mkdirTree("/home/pyodide/data/messages");
  py.FS.writeFile("/home/pyodide/lib/casebook.py", src);
  py.runPython("import sys, os; sys.path.insert(0, '/home/pyodide/lib'); os.chdir('/home/pyodide'); import casebook");
  cb = py.pyimport("casebook");
  status("Ready");
}

async function ensure(base, files, packages) {
  for (const p of packages || []) {
    if (extras.has(p)) continue;
    status(`Installing ${p}…`);
    await py.loadPackage("micropip");
    const micropip = py.pyimport("micropip");
    await micropip.install(p);
    extras.add(p);
  }
  for (const f of files || []) {
    if (loaded.has(f)) continue;
    status(`Loading ${f}…`);
    const r = await fetch(base + "data/" + f);
    if (!r.ok) throw new Error(`Could not load data/${f} (${r.status})`);
    const buf = new Uint8Array(await r.arrayBuffer());
    py.FS.writeFile("/home/pyodide/data/" + f, buf);
    loaded.add(f);
  }
  status("Ready");
}

function toJs(x) {
  const v = x.toJs({ dict_converter: Object.fromEntries, create_pyproxies: false });
  if (x.destroy) x.destroy();
  return v;
}

onmessage = async (e) => {
  const { id, cmd, args } = e.data;
  try {
    let data = null;
    if (cmd === "init") { await init(args.base); }
    else if (cmd === "ensure") { await ensure(args.base, args.files, args.packages); }
    else if (cmd === "run") {
      status("Running…");
      data = toJs(cb.run_user(args.id, args.code, args.lang, args.setup));
      status("Ready");
    } else if (cmd === "check") {
      status("Checking…");
      data = toJs(cb.run_checks(args.id, args.check, args.solution, args.lang, args.setup));
      status("Ready");
    } else if (cmd === "predict") {
      status("Running…");
      data = toJs(cb.predict(args.code, args.setup, args.expr));
      status("Ready");
    }
    postMessage({ id, ok: true, data });
  } catch (err) {
    status("Ready");
    const msg = err && err.message ? err.message
      : err && err.errno !== undefined ? `File system error ${err.errno} while preparing the data.`
      : typeof err === "object" ? JSON.stringify(err) : String(err);
    postMessage({ id, ok: false, error: msg });
  }
};
