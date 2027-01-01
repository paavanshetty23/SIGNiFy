// Runs the Python sentence engine (models/web_engine.py) away from the page, so nothing freezes.
let engine;

async function start(base) {
  const { loadPyodide } = await import(/* @vite-ignore */ `${base}pyodide/pyodide.mjs`);
  const fetched = async (path) => {
    const response = await fetch(`${base}data/${path}`);
    if (!response.ok) throw new Error('The sentence engine could not be downloaded. Check your connection and try again.');
    return response;
  };
  const [python, bundle, words] = await Promise.all([
    loadPyodide({ indexURL: `${base}pyodide/` }),
    fetched('engine.zip').then((response) => response.arrayBuffer()),
    fetched('words.json').then((response) => response.text()),
  ]);
  python.unpackArchive(bundle, 'zip', { extractDir: '/engine' });
  python.runPython('import sys\nsys.path.insert(0, "/engine")');
  const module = python.pyimport('web_engine');
  module.start(words);
  return { module, fetched };
}

async function build({ base, text, mode, tone }) {
  engine ??= start(base);
  // A failed download must not block the next try.
  const { module, fetched } = await engine.catch((error) => { engine = undefined; throw error; });
  const { plan, need } = JSON.parse(module.plan(text, mode, tone));
  if (!plan.can_render) return { plan };
  const motions = await Promise.all(need.map((word) => fetched(`signs/${word.toLowerCase().split(/\s+/).join('-')}.sign.json`).then((response) => response.text())));
  return JSON.parse(module.render(`[${motions.join(',')}]`));
}

let queue = Promise.resolve();
self.onmessage = ({ data }) => {
  queue = queue.then(async () => {
    try {
      self.postMessage({ id: data.id, result: await build(data) });
    } catch (error) {
      self.postMessage({ id: data.id, error: String(error?.message || error).trim().split('\n').pop() });
    }
  });
};
