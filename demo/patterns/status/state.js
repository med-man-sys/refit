// Fixture-specific state contract; this is not a universal monitoring policy.
(function (root) {
  const STALE_MS = 10 * 60 * 1000;
  function classify(source, now) {
    const numeric = typeof source.value === 'number' && Number.isFinite(source.value);
    const dated = Number.isFinite(source.at) && Number.isFinite(now) && source.at <= now;
    const known = numeric && dated;
    const age = dated ? Math.floor((now - source.at) / 60000) : null;
    const ageText = age === null ? 'Reading time unknown' : `Read ${age} min before snapshot`;
    const valueText = known ? `${source.value} units` : 'No value available';
    // Keep an evidenced critical condition even when its last reading is old or a new read fails.
    if (known && source.health === 'critical' && ['ok', 'failed'].includes(source.read)) {
      const suffix = source.read === 'failed' ? ' · no reading' : now - source.at >= STALE_MS ? ' · stale' : '';
      return {state: 'critical', label: '× Critical' + suffix, valueText: 'Last known: ' + valueText, ageText};
    }
    if (source.read === 'failed') {
      return {state: 'unknown', label: '? No reading', valueText: known ? 'Last known: ' + valueText : 'No value available', ageText};
    }
    if (source.read === 'never') {
      return {state: 'unknown', label: '? No data', valueText: 'No value available', ageText: 'Reading time unknown'};
    }
    if (!known || source.read !== 'ok' || source.health !== 'ok') {
      return {state: 'unknown', label: '? Unverified reading', valueText: 'No value available', ageText: 'Reading time unknown'};
    }
    if (now - source.at >= STALE_MS) {
      return {state: 'stale', label: '△ Stale', valueText: 'Last known: ' + valueText, ageText};
    }
    return {state: 'healthy', label: '■ Healthy', valueText, ageText};
  }
  function summarize(rows) {
    const counts = {healthy: 0, stale: 0, unknown: 0, critical: 0};
    for (const row of rows) counts[Object.hasOwn(counts, row.state) ? row.state : 'unknown']++;
    return {counts, allClear: rows.length > 0 && counts.healthy === rows.length};
  }
  const api = {classify, summarize, STALE_MS};
  if (typeof module !== 'undefined') module.exports = api;
  else root.StatusExample = api;
})(typeof window === 'undefined' ? globalThis : window);
