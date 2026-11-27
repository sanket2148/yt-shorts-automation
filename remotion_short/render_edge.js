// render_edge.js - same as `python remotion_short/render_edge.py`.
// The Python script builds the props (metadata + voice length) and runs the Remotion CLI.
const path = require('path');
const {spawnSync} = require('child_process');

const root = path.resolve(__dirname, '..');
const venvPython = path.join(root, '.venv', 'Scripts', 'python.exe');
const python = require('fs').existsSync(venvPython) ? venvPython : 'python';

const result = spawnSync(python, [path.join(__dirname, 'render_edge.py')], {stdio: 'inherit', cwd: root});
if (result.error) {
  console.error('[remotion] ERROR:', result.error.message);
  process.exit(1);
}
process.exit(result.status);
