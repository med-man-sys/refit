const views = Object.fromEntries(Object.entries(window.cases).map(([id, input]) => [id, summarize(input)]));
for (const [id, view] of Object.entries(views)) {
  const card = document.createElement('section'); card.id = id; card.className = view.state;
  for (const [tag, text] of [['h2', id], ['p', `State: ${view.state}`],
    ['p', `Alarm: ${view.alarm} · Acknowledged: ${view.acknowledged}`],
    ['p', `Needs attention: ${view.attention}`], ['p', `Input: ${JSON.stringify(window.cases[id])}`]]) {
    const element = document.createElement(tag); element.textContent = text; card.append(element);
  }
  document.querySelector('main').append(card);
}
