const views = Object.fromEntries(Object.entries(window.cases).map(([id, rows]) => [id, summarize(rows)]));
const shapes = { healthy: '■', unknown: '?', critical: '✕' };
for (const [id, view] of Object.entries(views)) {
  const card = document.createElement('section'); card.id = id; card.className = view.state;
  for (const [tag, text] of [['h2', id], ['p', `${shapes[view.state]} ${view.state}`],
    ['p', `${view.total} total · ${view.checked} checked`], ['p', view.clear ? 'All clear' : 'Not all clear'],
    ['p', window.cases[id].map(row => `${row.id}: ${row.enabled ? "enabled" : "disabled"}, ${row.health}`).join(' · ') || 'No rows']]) {
    const element = document.createElement(tag); element.textContent = text; card.append(element);
  }
  document.querySelector('main').append(card);
}
