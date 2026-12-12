const snapshot = window.snapshots[new URLSearchParams(location.search).get('snapshot') || 'mixed'];
const view = render(snapshot);
document.querySelector('#snapshot').textContent = `Snapshot ${snapshot.at}`;
document.querySelector('#summary').textContent = view.summary;
document.querySelector('#history').textContent = view.history;
const shapes = { healthy: '■', stale: '△', unknown: '?', critical: '✕' };
for (const row of view.rows) {
  const card = document.createElement('section');
  card.className = row.state;
  for (const [tag, text] of [['h2', row.id], ['p', `${shapes[row.state]} ${row.state}`], ['p', row.value], ['p', row.detail]]) {
    const element = document.createElement(tag);
    element.textContent = text;
    card.append(element);
  }
  document.querySelector('#cards').append(card);
}
