// SPDX-FileCopyrightText: 2026 Dermot O'Brien
// SPDX-License-Identifier: Apache-2.0

/**
 * Read a plateau from capability increments. Nothing here is stored.
 *
 * The stage of a capability at the end of the period is the stage its increment
 * has reached: stage_reached on a flow, otherwise stage_to. The old names
 * rung_reached and rung_to are read too. When the flows name one stage, that is
 * the capability's stage. When they name several, stage is null and each flow
 * keeps its own.
 *
 * The lane and the increment's element_ids are in service when an outcome's
 * status says it has been delivered (a status of "delivered", or one that starts
 * with "delivered" or "already delivered"), or when a flow's stage is the text
 * "in service". A stage id on its own, such as R6, is not treated as in service:
 * the ladder that would say so is not on the increment. The lane's primary
 * architecture building block is not listed. It is read from the architecture
 * catalogue.
 *
 * The lane is the increment's lane. Where a record names the capability as
 * capability_id instead, that value is the lane.
 */

function text(v) {
  return v === undefined || v === null ? '' : String(v).trim();
}

function ids(v) {
  if (Array.isArray(v)) return v.map(text).filter(Boolean);
  return [];
}

/** A status such as "already delivered" or "delivered this period". */
export function deliveredStatus(status) {
  const s = text(status).toLowerCase();
  return s === 'delivered' || s.startsWith('delivered ') || s.startsWith('already delivered');
}

/** One increment, read. `in_service` is empty until the increment has put its lane into service. */
export function readIncrement(rec) {
  const flows = Array.isArray(rec && rec.flows) ? rec.flows : [];
  const flowStages = [];
  for (const f of flows) {
    if (!f || typeof f !== 'object') continue;
    const stage = text(f.stage_reached || f.stage_to || f.rung_reached || f.rung_to);
    if (!stage) continue;
    flowStages.push({flow: text(f.flow), stage});
  }
  const stages = [...new Set(flowStages.map((f) => f.stage))];
  const outcomes = Array.isArray(rec && rec.outcomes) ? rec.outcomes : [];
  const delivered = outcomes.some((o) => o && deliveredStatus(o.status));
  const stageSays = flowStages.some((f) => f.stage.toLowerCase() === 'in service');
  const capability = text(rec && (rec.lane || rec.capability_id));
  const elements = ids(rec && rec.element_ids);
  const inService = delivered || stageSays;
  return {
    increment: text(rec && rec.id),
    capability,
    period: text(rec && rec.period),
    stage: stages.length === 1 ? stages[0] : null,
    flows: flowStages,
    elements,
    inService,
    in_service: inService ? [...new Set([capability, ...elements].filter(Boolean))] : [],
  };
}

/**
 * Plateaus grouped by period, one entry per increment that names a period and a lane.
 * Periods and capabilities are ordered by their labels.
 */
export function plateausFrom(records) {
  const byPeriod = new Map();
  for (const rec of records || []) {
    if (!rec || typeof rec !== 'object') continue;
    const read = readIncrement(rec);
    if (!read.period || !read.increment || !read.capability) continue;
    if (!byPeriod.has(read.period)) byPeriod.set(read.period, []);
    byPeriod.get(read.period).push({
      capability: read.capability,
      increment: read.increment,
      stage: read.stage,
      flows: read.flows,
      in_service: read.in_service,
    });
  }
  return [...byPeriod.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([period, capabilities]) => ({
      period,
      capabilities: capabilities.sort((a, b) => a.capability.localeCompare(b.capability) || a.increment.localeCompare(b.increment)),
    }));
}
