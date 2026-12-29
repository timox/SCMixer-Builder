// Exercise the same preset store, Studio layout and validated export as the desktop.
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
const load = name => import(pathToFileURL(resolve('engine', name + '.js')));
const { startHarness } = await load('tests/helpers/api-harness');
const { newCircuit, CircuitContent } = await load('src/session/circuit-model');
const { insertHostEffect } = await load('src/session/host-model');
const circuit = newCircuit('vst3');
const [entry, exit] = circuit.lanes;
const route = laneId => ({ ...entry.destinations[0], laneId });
const bus = (id, next) => ({ kind: 'bus', id, name: id, width: 2, revision: 1, steps: [], destinations: [route(next)] });
const a = bus('transit-a', 'transit-b'), b = bus('transit-b', exit.id);
entry.destinations = [route(a.id)];
circuit.lanes.push(a, b);
insertHostEffect(circuit, a, { id: 'faust.lowend', modulation: [
  { source: 'envelope', parameter: 'mix', attackMs: 10, releaseMs: 100, depth: -60 },
] }, 2);
insertHostEffect(circuit, b, 'faust.lowend', 2);
const modelName = 'CI Stereo Circuit';
const h = await startHarness();
try {
  const { id } = h.presets.createCircuit(modelName, CircuitContent.parse(circuit));
  const path = '/api/models/' + id;
  const call = async (method, suffix, data) => {
    const { status, body } = await h.call(method, path + suffix, data);
    assert.equal(status, 200, JSON.stringify(body).slice(0, 500));
    return body;
  };
  const model = await call('GET', '');
  const { revision, layoutRevision } = await call('PUT', '/layout', model.maquette);
  const exported = await call('POST', '/export', { revision, layoutRevision, vst3Name: modelName });
  assert.equal(exported.graph.host.sidechain.width, 2);
  assert.equal(exported.graph.lanes.length, 4);
  const dir = resolve(process.argv[2], modelName);
  mkdirSync(dir, {recursive:true});
  writeFileSync(resolve(dir, 'model.json'), JSON.stringify(exported));
} finally {
  await h.close();
}
