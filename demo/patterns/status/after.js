const views = SAMPLE.sources.map(source => StatusExample.classify(source, SAMPLE.at));
const overview = StatusExample.summarize(views), count = overview.counts;
document.querySelector('#summary').textContent = `${SAMPLE.sources.length} sources · ${count.healthy} healthy · ${count.stale} stale · ${count.unknown} unknown · ${count.critical} critical${overview.allClear ? ' · All clear' : ''}`;
document.querySelector('#history').textContent = SAMPLE.history === null ? 'History: not recorded' : `History: ${SAMPLE.history.length} events`;
SAMPLE.sources.forEach((source, index) => {
  const view = views[index], card = document.createElement('section');
  card.className = 'card'; card.id = source.id;
  for (const [tag, name, content] of [
    ['h2', '', source.name], ['p', 'state ' + view.state, view.label],
    ['p', 'value', view.valueText], ['p', 'age', view.ageText],
  ]) {
    const element = document.createElement(tag);
    element.className = name; element.textContent = content; card.append(element);
  }
  document.querySelector('#readings').append(card);
});
