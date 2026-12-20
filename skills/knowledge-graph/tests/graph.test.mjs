// SPDX-FileCopyrightText: 2026 Dermot O'Brien
// SPDX-License-Identifier: Apache-2.0

import test from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {build, pick, classSlug, resolveView} from '../scripts/lib/build.mjs';
import {readIncrement, plateausFrom} from '../scripts/lib/plateau.mjs';
import {platformsFrom, crossPlatformWarnings, platformRanks, lanesFrom, productPlatform} from '../scripts/lib/platforms.mjs';
import {render} from '../scripts/lib/render.mjs';
import {parseCsv, values} from '../scripts/lib/sources.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const ws = path.join(here, '..', 'examples', 'workspace');
const graph = await build(path.join(ws, 'graph-map.json'), {root: ws});
const node = (id) => graph.nodes.find((n) => n.id === id);
const has = (s, p, t) => graph.links.some((l) => l.source === s && l.p === p && l.target === t);

test('CSV handles quotes, commas and a BOM', () => {
  assert.deepEqual(parseCsv(String.fromCharCode(0xfeff) + 'a,b\n"x, y","say ""hi"""\n'), [{a: 'x, y', b: 'say "hi"'}]);
  assert.deepEqual(values('A; B', ';'), ['A', 'B']);
  assert.deepEqual(values(['A', {id: 'B'}]), ['A', 'B']);
});

test('a path picks a value from deep in a record', () => {
  const r = {refs: [{system: 'a', id: 'A-1'}, {system: 'b', id: 'B-2'}]};
  assert.equal(pick(r, 'refs[system=b].id'), 'B-2');
  assert.equal(pick(r, 'refs.0.id'), 'A-1');
  assert.equal(pick(r, 'refs[system=c].id'), undefined);
});

test('records become nodes with the role and class the map gives them', () => {
  assert.equal(graph.meta.warnings.length, 0, graph.meta.warnings.join('\n'));
  assert.equal(node('EP-901').role, 'epic');
  assert.equal(node('EP-901').cls, 'delivery:Epic');
  assert.equal(node('EP-901-A1').cls, 'delivery:Story');
  assert.equal(node('INC-01').cls, 'delivery:CapabilityIncrement');
  assert.equal(graph.meta.roles.epic.mapping.description, 'A work item that may span periods; each period commits a slice of it, sized and scheduled in that period.');
});

test('a capability increment is read once, and the plateau and the links are derived', () => {
  assert.ok(has('BB-14', 'deliveredBy', 'INC-01'));
  assert.ok(has('CAP-01', 'inPlateau', '2027-Q1'));
  assert.ok(has('BB-14', 'inPlateau', '2027-Q1'));
  assert.ok(!graph.links.some((l) => l.p === 'inPlateau' && l.source === 'CAP-02'));
  const quarter = graph.meta.plateaus.find((p) => p.period === '2027-Q1');
  const done = quarter.capabilities.find((c) => c.increment === 'INC-01');
  const open = quarter.capabilities.find((c) => c.increment === 'INC-02');
  assert.equal(done.stage, 'R4');
  assert.deepEqual(done.in_service, ['CAP-01', 'BB-14']);
  assert.equal(open.stage, 'R2');
  assert.deepEqual(open.in_service, []);
  const view = graph.links.filter((l) => l.p === 'deliveredBy' || l.p === 'inPlateau');
  assert.equal(view.length, 3);
  assert.deepEqual(graph.meta.platforms, []);
  assert.deepEqual(graph.meta.epicLanes, []);
  assert.ok(!graph.links.some((l) => l.p === 'onPlatform' || l.p === 'offeredBy'));
});

test('the plateau reading follows the increment and does not invent a store', () => {
  const reached = readIncrement({
    id: 'CI-1', lane: 'CAP-9', period: '2027-Q1', element_ids: ['BB-2', 'BB-2'],
    flows: [{flow: 'Intake', stage_from: 'R1', stage_to: 'R3', stage_reached: 'R3'}],
    outcomes: [{text: 'In use', status: 'already delivered', stage: 'R6'}],
  });
  assert.equal(reached.stage, 'R3');
  assert.deepEqual(reached.in_service, ['CAP-9', 'BB-2']);
  const split = readIncrement({
    id: 'CI-2', capability_id: 'CAP-8', period: '2027-Q2',
    flows: [{flow: 'A', stage_to: 'R2'}, {flow: 'B', stage_to: 'R4'}],
    outcomes: [{text: 'Later', status: 'not delivered'}],
  });
  assert.equal(split.stage, null);
  assert.deepEqual(split.flows.map((f) => f.stage), ['R2', 'R4']);
  assert.deepEqual(split.in_service, []);
  const named = readIncrement({id: 'CI-3', lane: 'CAP-7', period: '2027-Q1', flows: [{flow: 'Run', stage_to: 'In service'}]});
  assert.equal(named.inService, true);
  assert.deepEqual(plateausFrom([
    {id: 'CI-2', capability_id: 'CAP-8', period: '2027-Q2'},
    {id: 'CI-1', lane: 'CAP-9', period: '2027-Q1'},
  ]).map((p) => p.period), ['2027-Q1', '2027-Q2']);
});

test('link fields, children and created values become edges', () => {
  assert.ok(has('EP-901', 'refines', 'PAT-910'));
  assert.ok(has('EP-901', 'produces', 'EP-901-D1'));
  assert.ok(has('EP-901-A1', 'partOf', 'EP-901'));
  assert.ok(has('EP-902', 'dependsOn', 'EP-901'));
  assert.equal(node('2027-Q1').role, 'period');
  assert.ok(!node('2027-Q1').stub);
});

test('an identifier with no record is a stub, and records without pages are gaps', () => {
  assert.equal(node('PAT-999').stub, true);
  assert.equal(node('PAT-999').role, 'pattern');
  assert.deepEqual(graph.meta.gaps.stubs, [{id: 'BB-14', role: 'building-block', refs: 1}, {id: 'PAT-999', role: 'pattern', refs: 1}]);
  assert.equal(node('EP-901').url, 'https://catalogue.example.org/epics/ep-901/');
  assert.ok(graph.meta.gaps.noPage.some((g) => g.id === 'EP-902'));
  assert.ok(!graph.meta.gaps.noPage.some((g) => g.id === '2027-Q1'));
});

test('a role mapped to a class the ontology lacks is a warning', async () => {
  const fs = await import('node:fs');
  const os = await import('node:os');
  const map = JSON.parse(fs.readFileSync(path.join(ws, 'graph-map.json'), 'utf-8'));
  map.roles.epic = {exactMatch: 'delivery:Epik'};
  map.sources = map.sources.map((s) => ({...s, file: path.join(ws, s.file)}));
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'kg-')), 'map.json');
  fs.writeFileSync(f, JSON.stringify(map));
  const g = await build(f, {root: ws});
  assert.ok(g.meta.warnings.some((w) => w.includes('delivery:Epik')));
});

test('the page inlines everything and escapes the data', () => {
  const html = render(graph);
  assert.ok(html.includes('d3js.org v7'));
  assert.ok(html.includes('"plateaus"'));
  assert.ok(html.includes('"platforms"'));
  assert.ok(html.includes('"epicLanes"'));
  assert.ok(!/<script[^>]+src=/.test(html));
  assert.ok(!html.includes('/*{{DATA}}*/'));
  const data = html.slice(html.indexOf('window.GRAPH'));
  assert.ok(!data.slice(0, data.indexOf('</script>')).includes('<'));
});

test('a class view keeps the records of those classes and the links between them', async () => {
  const g = await build(path.join(ws, 'graph-map.json'), {root: ws, classes: ['delivery:Epic', 'delivery:Story']});
  assert.equal(g.meta.warnings.length, 0, g.meta.warnings.join('\n'));
  assert.deepEqual([...new Set(g.nodes.map((n) => n.cls))].sort(), ['delivery:Epic', 'delivery:Story']);
  assert.ok(g.links.every((l) => g.nodes.some((n) => n.id === l.source) && g.nodes.some((n) => n.id === l.target)));
  assert.ok(g.links.some((l) => l.source === 'EP-901-A1' && l.p === 'partOf' && l.target === 'EP-901'));
  assert.ok(!g.links.some((l) => l.p === 'refines'));
  assert.deepEqual(g.meta.lanes.map((l) => l.id), ['delivery:Epic', 'delivery:Story']);
  const count = (cls) => graph.nodes.filter((n) => n.cls === cls).length;
  assert.deepEqual(g.meta.classView.map((c) => [c.key, c.count]), [['delivery:Epic', count('delivery:Epic')], ['delivery:Story', count('delivery:Story')]]);
  assert.equal(g.meta.view.depth, 0);
  assert.ok(g.nodes.every((n) => n.view === n.cls));
  assert.deepEqual(g.meta.plateaus, []);
  assert.deepEqual(g.meta.platforms, []);
  assert.deepEqual(g.meta.epicLanes, []);
});

test('a class view takes in the classes that extend a chosen class', async () => {
  const g = await build(path.join(ws, 'graph-map.json'), {root: ws, classes: ['work:WorkItem']});
  assert.ok(g.nodes.length > 0);
  assert.ok(g.nodes.every((n) => n.cls === 'delivery:Epic' && n.view === 'work:WorkItem'));
});

test('a named view comes from the map, and an unknown class is a warning', async () => {
  const map = JSON.parse((await import('node:fs')).readFileSync(path.join(ws, 'graph-map.json'), 'utf-8'));
  assert.equal(resolveView(map, {view: 'delivery'}).classes.length, 2);
  assert.throws(() => resolveView(map, {view: 'nope'}), /no such view/);
  assert.equal(resolveView(map, {}), null);
  assert.equal(classSlug(['delivery:Epic', 'work:WorkItem']), 'epic-workitem');
  const g = await build(path.join(ws, 'graph-map.json'), {root: ws, view: 'delivery'});
  assert.equal(g.meta.title, 'Epics and their stories');
  const u = await build(path.join(ws, 'graph-map.json'), {root: ws, classes: ['delivery:Epik']});
  assert.equal(u.nodes.length, 0);
  assert.ok(u.meta.warnings.some((w) => w.includes('delivery:Epik is not a class')));
});

test('an identifier scheme can name the class, so two classes can share a role', async () => {
  const fs = await import('node:fs');
  const os = await import('node:os');
  const map = JSON.parse(fs.readFileSync(path.join(ws, 'graph-map.json'), 'utf-8'));
  map.sources = map.sources.map((s) => ({...s, file: path.join(ws, s.file)}));
  map.idSchemes.schemes.unshift({pattern: '^PAT-9[0-9]{2}$', role: 'pattern', class: 'delivery:CapabilityIncrement'});
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'kg-')), 'map.json');
  fs.writeFileSync(f, JSON.stringify(map));
  const g = await build(f, {root: ws});
  assert.equal(g.nodes.find((n) => n.id === 'PAT-999').cls, 'delivery:CapabilityIncrement');
  assert.equal(g.nodes.find((n) => n.id === 'PAT-910').cls, 'delivery:CapabilityIncrement');
});

test('a period is the platforms its increments touch, and the check skips without a platform order', async () => {
  const records = new Map([
    ['EP-1', {id: 'EP-1', platform: 'PL-002', lane: 'Onboarding', use_case_ids: ['UC-1'], depends_on_work_item_ids: ['EP-2'], advances_increment_ids: ['INC-2']}],
    ['EP-2', {id: 'EP-2', platform: 'PL-003'}],
    ['UC-1', {id: 'UC-1', capabilities: ['CAP-9', 'CAP-9']}],
    ['UC-2', {id: 'UC-2', name: 'No capability'}],
  ]);
  const increments = [
    {id: 'INC-1', lane: 'CAP-1', period: '2027-Q1', platform: 'PL-001', epic_ids: ['EP-1'], depends_on: ['PL-003', 'INC-2']},
    {id: 'INC-2', lane: 'CAP-2', period: '2027-Q1', epic_ids: ['EP-9']},
    {id: 'INC-3', lane: 'CAP-3', period: '2027-Q2', platform: 'not a platform'},
  ];
  assert.deepEqual(platformsFrom(increments, records), [
    {period: '2027-Q1', platforms: [
      {platform: 'PL-001', increments: ['INC-1']},
      {platform: 'PL-002', increments: ['INC-1', 'INC-2']},
    ]},
  ]);
  assert.deepEqual(platformsFrom([{id: 'INC-3', period: '2027-Q2', platform: 'Data platform'}], records), []);
  assert.deepEqual(crossPlatformWarnings(increments, records, undefined), []);
  assert.deepEqual(crossPlatformWarnings(increments, records, []), []);
  assert.deepEqual(crossPlatformWarnings(increments, records, ['channel', 'experience']), []);
  const warnings = crossPlatformWarnings(increments, records, ['PL-001', 'PL-002', 'PL-003']);
  assert.deepEqual(warnings, [
    'INC-1 on PL-001 depends on PL-002, which is ranked higher',
    'INC-1 on PL-001 depends on PL-003, which is ranked higher',
    'INC-1 on PL-002 depends on PL-003, which is ranked higher',
    'INC-2 on PL-002 depends on PL-003, which is ranked higher',
  ]);
  assert.deepEqual(crossPlatformWarnings(
    [{id: 'INC-9', period: '2027-Q1', platform: 'PL-003', depends_on: ['PL-001']}],
    new Map(),
    ['PL-001', 'PL-003'],
  ), []);
  assert.deepEqual(crossPlatformWarnings(
    [{id: 'INC-8', period: '2027-Q1', platform: 'PL-001', depends_on: ['PL-009']}],
    new Map(),
    ['PL-001', 'PL-002'],
  ), []);
  assert.deepEqual(lanesFrom([records.get('EP-1'), {id: 'EP-3', lane: 'Reporting', use_case_ids: ['UC-missing']}, {id: 'EP-4', lane: 'Reporting', use_case_ids: ['UC-2']}], records), [
    {epic: 'EP-1', lanes: ['CAP-9']},
  ]);
  assert.equal(productPlatform({platform: 'PL-004'}), 'PL-004');
  assert.equal(productPlatform({platform: 'Data platform'}), '');

  const fs = await import('node:fs');
  const os = await import('node:os');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'kg-plat-'));
  fs.writeFileSync(path.join(dir, 'records.json'), JSON.stringify({
    increments: [
      {id: 'INC-1', lane: 'CAP-1', period: '2027-Q1', platform: 'PL-001', depends_on: ['PL-002']},
      {id: 'INC-2', lane: 'CAP-2', period: '2027-Q1'},
    ],
    products: [
      {id: 'PD-1', name: 'Example', platform: 'PL-002'},
      {id: 'PD-2', name: 'Named', platform: 'Data platform'},
    ],
    epics: [{id: 'EP-1', title: 'One', lane: 'Reporting', use_case_ids: ['UC-1']}],
    useCases: [{id: 'UC-1', name: 'Order', capabilities: ['CAP-9']}],
  }));
  const map = {
    roles: {},
    sources: [
      {file: 'records.json', select: 'increments', role: 'increment', label: 'lane'},
      {file: 'records.json', select: 'products', role: 'product', label: 'name'},
      {file: 'records.json', select: 'epics', role: 'epic', label: 'title'},
      {file: 'records.json', select: 'useCases', role: 'need', label: 'name'},
    ],
  };
  fs.writeFileSync(path.join(dir, 'map.json'), JSON.stringify(map));
  const silent = await build(path.join(dir, 'map.json'), {root: ws});
  assert.deepEqual(silent.meta.platforms, [{period: '2027-Q1', platforms: [{platform: 'PL-001', increments: ['INC-1']}]}]);
  assert.deepEqual(silent.meta.epicLanes, [{epic: 'EP-1', lanes: ['CAP-9']}]);
  assert.ok(silent.links.some((l) => l.source === 'INC-1' && l.p === 'onPlatform' && l.target === 'PL-001'));
  assert.ok(silent.links.some((l) => l.source === 'PD-1' && l.p === 'offeredBy' && l.target === 'PL-002'));
  assert.ok(!silent.links.some((l) => l.source === 'PD-2' && l.p === 'offeredBy'));
  assert.ok(!silent.meta.warnings.some((w) => w.includes('ranked higher')));
  assert.ok(silent.meta.lanes.some((l) => l.id === 'what'));
  map.platformOrder = ['PL-001', 'PL-002'];
  fs.writeFileSync(path.join(dir, 'map.json'), JSON.stringify(map));
  const warned = await build(path.join(dir, 'map.json'), {root: ws});
  assert.ok(warned.meta.warnings.includes('INC-1 on PL-001 depends on PL-002, which is ranked higher'));
  map.platformOrder = [['PL-001', 'PL-002']];
  fs.writeFileSync(path.join(dir, 'map.json'), JSON.stringify(map));
  const grouped = await build(path.join(dir, 'map.json'), {root: ws});
  assert.ok(!grouped.meta.warnings.some((w) => w.includes('ranked higher')));
  delete map.platformOrder;
  map.platformLayers = ['PL-001', 'PL-002'];
  fs.writeFileSync(path.join(dir, 'map.json'), JSON.stringify(map));
  const deprecated = await build(path.join(dir, 'map.json'), {root: ws});
  assert.ok(deprecated.meta.warnings.includes('INC-1 on PL-001 depends on PL-002, which is ranked higher'));
});

test('a group in the platform order is of equal rank, and only a later entry warns', () => {
  const increments = [
    {id: 'INC-1', period: '2027-Q1', platform: 'PL-002', depends_on: ['PL-003', 'PL-001']},
    {id: 'INC-2', period: '2027-Q1', platform: 'PL-003', depends_on: ['PL-002']},
    {id: 'INC-3', period: '2027-Q1', platform: 'PL-001', depends_on: ['PL-002', 'PL-004']},
    {id: 'INC-4', period: '2027-Q1', platform: 'PL-004', depends_on: ['PL-003', 'PL-001']},
  ];
  const order = ['PL-001', ['PL-002', 'PL-003'], 'PL-004'];
  assert.deepEqual([...platformRanks(order)], [['PL-001', 0], ['PL-002', 1], ['PL-003', 1], ['PL-004', 2]]);
  // Within the group PL-002 and PL-003 may depend on each other, and on PL-001 below them.
  assert.deepEqual(crossPlatformWarnings(increments, new Map(), order), [
    'INC-3 on PL-001 depends on PL-002, which is ranked higher',
    'INC-3 on PL-001 depends on PL-004, which is ranked higher',
  ]);
  // The same platforms as a plain list of strings rank PL-003 above PL-002.
  assert.deepEqual(crossPlatformWarnings(increments, new Map(), ['PL-001', 'PL-002', 'PL-003', 'PL-004']), [
    'INC-1 on PL-002 depends on PL-003, which is ranked higher',
    'INC-3 on PL-001 depends on PL-002, which is ranked higher',
    'INC-3 on PL-001 depends on PL-004, which is ranked higher',
  ]);
  // A platform named twice keeps its first entry, and text that is not a platform id is ignored.
  assert.deepEqual([...platformRanks([['PL-001', 'not a platform'], 'PL-001', 'PL-002'])], [['PL-001', 0], ['PL-002', 2]]);
});

test('the page of a class view lays out by class', async () => {
  const g = await build(path.join(ws, 'graph-map.json'), {root: ws, view: 'delivery'});
  const html = render(g);
  assert.ok(html.includes('"classView"'));
  assert.ok(html.includes('kindOf'));
});

test('the roadmap carries each capability forward to every later period', async () => {
  const {roadmapFrom, roadmapMarkdown} = await import('../scripts/lib/plateau.mjs');
  const plateaus = plateausFrom([
    {id: 'INC-1', lane: 'CAP-A', period: '2027-Q1', flows: [{flow: 'F1', stage_to: 'R2'}]},
    {id: 'INC-2', lane: 'CAP-B', period: '2027-Q1', flows: [{flow: 'F1', stage_to: 'in service'}], element_ids: ['BB-1']},
    {id: 'INC-3', lane: 'CAP-A', period: '2027-Q2', flows: [{flow: 'F1', stage_to: 'R4'}], outcomes: [{status: 'delivered'}]},
  ]);
  const r = roadmapFrom(plateaus);
  assert.deepEqual(r.map((p) => p.period), ['2027-Q1', '2027-Q2']);
  const q2 = Object.fromEntries(r[1].capabilities.map((c) => [c.capability, c]));
  assert.equal(q2['CAP-A'].stage, 'R4');
  assert.deepEqual(q2['CAP-A'].increments, ['INC-1', 'INC-3']);
  assert.equal(q2['CAP-A'].moved_this_period, true);
  assert.equal(q2['CAP-B'].stage, 'in service');
  assert.equal(q2['CAP-B'].moved_this_period, false);
  assert.deepEqual(r[0].in_service, ['BB-1', 'CAP-B']);
  assert.deepEqual(r[1].in_service, ['BB-1', 'CAP-A', 'CAP-B']);
  const md = roadmapMarkdown(r, '2027-Q2');
  assert.ok(md.includes('## 2027-Q2'));
  assert.ok(!md.includes('## 2027-Q1'));
  assert.ok(md.includes('| CAP-B | in service | INC-2 | no | CAP-B, BB-1 |'));
});
