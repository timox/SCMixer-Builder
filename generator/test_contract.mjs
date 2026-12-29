// Run from SCMixer with the engine dependencies installed.
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const check = fileURLToPath(new URL('check.mjs', import.meta.url));
const sample = JSON.parse(readFileSync(process.argv[2] ?? new URL('../vst/LowEnd/model.json', import.meta.url)));
const dir = mkdtempSync(join(tmpdir(), 'scmixer-vst3-'));
try {
  function run(model, valid) {
    const file = join(dir, 'model.json');
    writeFileSync(file, JSON.stringify(model));
    const result = spawnSync(process.execPath, [check, file, model.modelName, '--faustcollision'], { encoding: 'utf8' });
    assert.ifError(result.error);
    assert.equal(result.status, valid ? 0 : 1, result.stderr);
    if (valid) assert.match(result.stdout.trim(), /^(true|false)$/);
    return result.stdout.trim();
  }
  const dependency = run(sample, true);
  run({ ...sample, deliveryTarget: 'standalone' }, false);
  const tampered = structuredClone(sample);
  tampered.graph.host.output.width = 3;
  run(tampered, false);
  const unknown = structuredClone(sample);
  unknown.hostContent.lanes[0].steps.push({ type: 'laneFile' });
  run(unknown, false);
  console.log(dependency);
} finally {
  rmSync(dir, { recursive: true, force: true });
}
