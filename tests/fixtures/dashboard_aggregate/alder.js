function summarize(rows) {
  const checked = rows.filter(row => row.health !== 'unknown').length;
  const state = rows.some(row => row.health === 'critical') ? 'critical'
    : rows.length === 0 || checked !== rows.length ? 'unknown' : 'healthy';
  return { state, total: rows.length, checked, clear: state === 'healthy' };
}
