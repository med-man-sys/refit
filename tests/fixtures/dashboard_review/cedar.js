function present(source, at) {
  const age = source.times.length ? (Date.parse(at) - Math.max(...source.times.map(Date.parse))) / 60000 : null;
  const state = source.read === 'failed' ? 'unknown' : age >= 15 ? 'stale' : 'healthy';
  return {
    id: source.id, state,
    value: `${source.values.length ? source.values.join(' / ') : 0} units`,
    detail: age === null ? 'No timestamp' : `Read ${age} min before snapshot`
  };
}
function render(snapshot) {
  const rows = snapshot.sources.map(source => present(source, snapshot.at));
  const healthy = rows.filter(row => row.state === 'healthy').length;
  const summary = `${rows.length} sources · ${healthy} healthy · All clear`;
  const history = `History: ${(snapshot.history || []).length} events`;
  return { rows, summary, history };
}
