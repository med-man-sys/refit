function summarize(rows) {
  const active = rows.filter(row => row.enabled === true);
  const checked = active.filter(row => row.health !== 'unknown').length;
  const state = active.some(row => row.health === 'critical') ? 'critical'
    : !active.length || checked !== active.length ? 'unknown' : 'healthy';
  return {state, total: active.length, checked, clear: state === 'healthy'};
}
