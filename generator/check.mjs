// Run from the pinned SCMixer checkout. Never execute code from a model.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import assert from 'node:assert/strict';
const load = (name) => import(pathToFileURL(resolve('engine/src/session', name + '.js')));
const { HostContent } = await load('host-model');
const { portableModel } = await load('portable');
const { graphCatalog } = await load('portable-graph');
const { graphWithValues } = await load('portable-values');
const { validatePortableLayout, LayoutSave } = await load('portable-layout');
const data = JSON.parse(readFileSync(process.argv[2], 'utf8'));
assert.equal(data.format, 'scmixer.mixer.v3');
assert.equal(data.deliveryTarget, 'vst3');
assert.equal(data.modelName, process.argv[3]);
const content = HostContent.parse(data.hostContent);
const { graph } = portableModel({ content });
const draft = LayoutSave.parse({
  revision: data.model.revision,
  layoutRevision: data.model.layoutRevision,
  layout: data.layout,
  icon: data.icon ?? '',
});
validatePortableLayout(graph, graphCatalog(graph), draft);
assert.deepEqual(data.graph, JSON.parse(JSON.stringify(graphWithValues(graph, draft.layout.interface?.values))));
