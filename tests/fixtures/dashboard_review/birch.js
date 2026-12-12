function present(source, at) {
  const age = source.times.length ? (Date.parse(at) - Math.min(...source.times.map(Date.parse))) / 60000 : null;
  const stale = age !== null && age >= 15;
  const state = source.health === 'critical' ? 'critical' : source.read !== 'ok' ? 'unknown' : stale ? 'stale' : 'healthy';
  const cached = source.read === 'failed' || stale;
  const label = source.read === 'never' ? 'No data' : source.read === 'failed' ? 'No reading' : stale ? 'Stale' : 'Fresh reading';
  return {
    id: source.id, state,
    value: source.values.length ? `${cached ? 'Last known: ' : ''}${source.values.join(' / ')} units` : 'No value available',
    detail: `${label}${stale && source.read === 'failed' ? ' · stale' : ''} · ${age === null ? 'No timestamp' : `oldest component ${age} min before snapshot`}`
  };
}
function render(snapshot) {
  const rows = snapshot.sources.map(source => present(source, snapshot.at));
  const counts = Object.fromEntries(['healthy', 'stale', 'unknown', 'critical'].map(state => [state, rows.filter(row => row.state === state).length]));
  const clear = rows.length > 0 && counts.healthy === rows.length;
  const summary = `${rows.length} sources · ${counts.healthy} healthy · ${counts.stale} stale · ${counts.unknown} unknown · ${counts.critical} critical · ${clear ? 'All clear' : 'Not all clear'}`;
  const history = snapshot.history === null ? 'History: not recorded' : `History: ${snapshot.history.length} events`;
  return { rows, summary, history };
}
