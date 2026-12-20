/* GitHub Pages version: runs WeanAge's Python engine in the browser with Pyodide.
   weanage.zip is the src/weanage package, built by .github/workflows/pages.yml. */
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const engine = (async () => {
  const py = await loadPyodide();
  await py.loadPackage(["numpy", "scipy", "micropip"]);
  // openpyxl is not bundled with Pyodide. The Pages build ships its wheels (listed in wheels.json) beside this file.
  const wheels = await fetch("wheels.json");
  if (!wheels.ok) throw new Error(`wheels.json could not be downloaded (${wheels.status}).`);
  const base = new URL("wheels/", self.location.href).href;
  await py.pyimport("micropip").install((await wheels.json()).map(w => base + w), { deps: false });
  const zip = await fetch("weanage.zip");
  if (!zip.ok) throw new Error(`weanage.zip could not be downloaded (${zip.status}).`);
  py.unpackArchive(await zip.arrayBuffer(), "zip", { extractDir: "/home/pyodide/weanage_pkg" });
  py.runPython("import sys\nsys.path.insert(0, '/home/pyodide/weanage_pkg')\nfrom weanage.web.api import handle_json");
  return py.globals.get("handle_json");
})();

engine.then(() => postMessage({ engine: "ready" }), e => postMessage({ engine: "failed", error: String(e.message || e) }));

onmessage = async e => {
  const { id, path, body } = e.data;
  try {
    const handle = await engine;
    // A JavaScript null reaches Python as JsNull, not None, so a request without a body leaves the argument out.
    postMessage({ id, out: body === null ? handle(path) : handle(path, body) });
  } catch (err) {
    postMessage({ id, error: String(err.message || err) });
  }
};
