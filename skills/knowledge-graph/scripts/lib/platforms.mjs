// SPDX-FileCopyrightText: 2026 Dermot O'Brien
// SPDX-License-Identifier: Apache-2.0

/**
 * Readings taken from capability increments and the work items that carry them.
 * Nothing here is stored. A platform is resolved only when the value matches PL-NNN, the default pattern. Any other text is not resolved as a platform id.
 *
 * A period's platforms are the platforms its increments touch: the platform named
 * on the increment, or on a work item the increment names. When no platform is
 * named, the reading is empty.
 *
 * A cross-platform dependency is judged against an optional platform order, listed from
 * the bottom up. Each entry is one platform id, or an array of platform ids that form a
 * group of equal rank. A platform may depend on platforms in its own entry or an earlier
 * one. When that order is absent, the check is skipped. This repository does not store a
 * platform order.
 *
 * An epic's lanes are read from the use cases it cites, when those use cases are
 * present and name capabilities. The mapping is not copied. When it is absent,
 * the epic's own lane is left as recorded and no derived lanes are produced.
 */

const PLATFORM = /^PL-[0-9]+$/;

function text(v) {
  return v === undefined || v === null ? '' : String(v).trim();
}

function list(v) {
  if (Array.isArray(v)) return v.map(text).filter(Boolean);
  const s = text(v);
  return s ? [s] : [];
}

/** A platform id, or empty when the value does not match the default pattern PL-NNN. */
export function platformId(v) {
  const s = text(v);
  return PLATFORM.test(s) ? s : '';
}

/** Platforms a record names, in the order they appear. `platform_id` is read where a record uses that name. */
export function namedPlatforms(record) {
  if (!record || typeof record !== 'object') return [];
  const found = [];
  const add = (v) => {
    const id = platformId(v);
    if (id && !found.includes(id)) found.push(id);
  };
  add(record.platform);
  add(record.platform_id);
  return found;
}

function recordOf(recordsById, id) {
  if (!recordsById || !id) return undefined;
  return recordsById.get ? recordsById.get(id) : recordsById[id];
}

/** Work items that carry an increment: ones it names, and ones that name it. */
function workItemsOf(increment, recordsById) {
  const id = text(increment && increment.id);
  const found = [];
  const add = (rec) => { if (rec && !found.includes(rec)) found.push(rec); };
  for (const epicId of list(increment && increment.epic_ids)) add(recordOf(recordsById, epicId));
  if (!id || !recordsById || !recordsById.values) return found;
  for (const rec of recordsById.values()) {
    if (!rec || rec === increment) continue;
    const cites = [...list(rec.advances_increment_ids), ...list(rec.increment_ids)];
    if (cites.includes(id)) add(rec);
  }
  return found;
}

/** Platforms an increment touches: its own, then those of the work items that carry it. */
export function touchedPlatforms(increment, recordsById) {
  const found = [];
  const add = (id) => { if (id && !found.includes(id)) found.push(id); };
  for (const id of namedPlatforms(increment)) add(id);
  for (const rec of workItemsOf(increment, recordsById)) {
    for (const id of namedPlatforms(rec)) add(id);
  }
  return found;
}

/**
 * One entry per period that touches a platform. Periods and platforms are ordered
 * by their labels. Empty when no increment and no work item names a platform.
 */
export function platformsFrom(increments, recordsById) {
  const byPeriod = new Map();
  for (const rec of increments || []) {
    if (!rec || typeof rec !== 'object') continue;
    const period = text(rec.period);
    const increment = text(rec.id);
    const platforms = touchedPlatforms(rec, recordsById);
    if (!period || !increment || !platforms.length) continue;
    if (!byPeriod.has(period)) byPeriod.set(period, new Map());
    const row = byPeriod.get(period);
    for (const platform of platforms) {
      if (!row.has(platform)) row.set(platform, []);
      const ids = row.get(platform);
      if (!ids.includes(increment)) ids.push(increment);
    }
  }
  return [...byPeriod.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([period, platforms]) => ({
      period,
      platforms: [...platforms.entries()]
        .sort((a, b) => a[0].localeCompare(b[0]))
        .map(([platform, increments]) => ({platform, increments: [...increments].sort()})),
    }));
}

function dependencyIds(record) {
  return [...list(record && record.depends_on), ...list(record && record.depends_on_work_item_ids)];
}

/** Platforms a dependency id names: itself when it matches PL-NNN, otherwise the platforms of that record. */
function platformsOfTarget(id, incrementsById, recordsById) {
  const direct = platformId(id);
  if (direct) return [direct];
  const increment = incrementsById.get(id);
  if (increment) return touchedPlatforms(increment, recordsById);
  return namedPlatforms(recordOf(recordsById, id));
}

/**
 * The rank of each platform in a platform order: the index of its entry. An entry is one
 * platform id, or an array of platform ids that form a group of equal rank. A platform
 * named in more than one entry keeps its first. Anything that is not a platform id is
 * ignored.
 */
export function platformRanks(order) {
  const rank = new Map();
  if (!Array.isArray(order)) return rank;
  order.forEach((entry, i) => {
    for (const id of Array.isArray(entry) ? entry : [entry]) {
      const platform = platformId(id);
      if (platform && !rank.has(platform)) rank.set(platform, i);
    }
  });
  return rank;
}

/**
 * Warn when an increment on one platform depends on a platform in a later entry of
 * `order`. `order` is listed from the bottom up; each entry is one platform id or an
 * array of platform ids of equal rank, so a dependency within an entry or on an earlier
 * one is allowed. Absent, or not a list, and the check returns nothing.
 */
export function crossPlatformWarnings(increments, recordsById, order) {
  if (!Array.isArray(order) || !order.length) return [];
  const rank = platformRanks(order);
  if (!rank.size) return [];
  const incrementsById = new Map();
  for (const rec of increments || []) {
    const id = text(rec && rec.id);
    if (id) incrementsById.set(id, rec);
  }
  const warnings = [];
  for (const rec of increments || []) {
    const increment = text(rec && rec.id);
    const homes = touchedPlatforms(rec, recordsById).filter((platform) => rank.has(platform));
    if (!increment || !homes.length) continue;
    const deps = new Set();
    const consider = (record) => {
      for (const id of dependencyIds(record)) {
        for (const platform of platformsOfTarget(id, incrementsById, recordsById)) deps.add(platform);
      }
    };
    consider(rec);
    for (const item of workItemsOf(rec, recordsById)) consider(item);
    for (const home of homes) {
      for (const dep of [...deps].sort()) {
        if (dep === home || !rank.has(dep) || rank.get(dep) <= rank.get(home)) continue;
        warnings.push(`${increment} on ${home} depends on ${dep}, which is ranked higher`);
      }
    }
  }
  return warnings;
}

/** The platform a product resolves to, when its platform field matches PL-NNN. */
export function productPlatform(record) {
  return platformId(record && record.platform);
}

function capabilitiesOf(useCase) {
  if (!useCase || typeof useCase !== 'object') return [];
  const found = [];
  const add = (v) => {
    const s = text(v);
    if (s && !found.includes(s)) found.push(s);
  };
  add(useCase.capability);
  add(useCase.capability_id);
  for (const v of list(useCase.capabilities)) add(v);
  for (const v of list(useCase.capability_ids)) add(v);
  return found;
}

/**
 * Derived lanes for epics whose cited use cases are present and name capabilities.
 * An epic with no such mapping is omitted: its own lane stays on the record.
 */
export function lanesFrom(epics, recordsById) {
  const out = [];
  for (const epic of epics || []) {
    if (!epic || typeof epic !== 'object') continue;
    const id = text(epic.id || epic.work_item_id);
    if (!id) continue;
    const cited = [...list(epic.use_case_ids), ...list(epic.use_cases)];
    const lanes = [];
    let mapped = false;
    for (const useCaseId of cited) {
      const named = capabilitiesOf(recordOf(recordsById, useCaseId));
      if (!named.length) continue;
      mapped = true;
      for (const lane of named) if (!lanes.includes(lane)) lanes.push(lane);
    }
    if (mapped) out.push({epic: id, lanes});
  }
  return out.sort((a, b) => a.epic.localeCompare(b.epic));
}
