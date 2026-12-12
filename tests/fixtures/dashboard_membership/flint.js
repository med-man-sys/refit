function summarize(rows) {
  const active = rows.filter(row => row.enabled === true);
  const state = rows.some(row => row.health === 'critical') ? 'critical'
    : active.some(row => row.health === 'unknown') ? 'unknown' : 'healthy';
  return {state, total: active.length, checked: active.length, clear: state === 'healthy'};
}
