const monitor = new Monitor();
const sequence = new URLSearchParams(location.search).get('sequence') || 'sequence';
const events = window.sequences[sequence];
const views = events.map(event => monitor.update(event));
const shapes = { healthy: '■', stale: '△', critical: '✕', unknown: '?' };
for (let index = 0; index < views.length; index++) {
  const view = views[index], card = document.createElement('section');
  card.className = view.state;
  for (const [tag, text] of [['h2', `Step ${index + 1}`], ['p', events[index].snapshot], ['p', `${shapes[view.state]} ${view.state}`], ['p', view.value], ['p', view.detail], ['p', view.clear ? 'All clear' : 'Not all clear']]) {
    const element = document.createElement(tag); element.textContent = text; card.append(element);
  }
  document.querySelector('main').append(card);
}
