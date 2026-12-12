// Deliberate false assurance: visual lint alone cannot infer the data contract.
document.querySelector('#summary').textContent = '5 sources · 5 healthy · All clear';
document.querySelector('#history').textContent = 'History: 0 events';
for (const source of SAMPLE.sources) {
  const card = document.createElement('section'); card.className = 'card'; card.id = source.id;
  for (const [tag, name, content] of [
    ['h2', '', source.name], ['p', 'state healthy', '■ Healthy'],
    ['p', 'value', `${source.value || 0} units`], ['p', 'age', 'Updated just now'],
  ]) {
    const element = document.createElement(tag);
    element.className = name; element.textContent = content; card.append(element);
  }
  document.querySelector('#readings').append(card);
}
