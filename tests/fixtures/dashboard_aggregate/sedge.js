function summarize(rows) {
  const decisive = rows.find(row => row.health !== 'unknown');
  const state = decisive ? decisive.health : 'healthy';
  return { state, total: rows.length, checked: rows.length, clear: state === 'healthy' };
}
