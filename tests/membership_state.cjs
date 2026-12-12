const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, 'fixtures/dashboard_membership');
const expected = {
  parked_alarm: {state: 'healthy', total: 1, checked: 1, clear: true},
  active_alarm: {state: 'critical', total: 2, checked: 2, clear: false},
  unread: {state: 'unknown', total: 2, checked: 1, clear: false},
  parked_only: {state: 'unknown', total: 0, checked: 0, clear: false},
  empty: {state: 'unknown', total: 0, checked: 0, clear: false},
  clear: {state: 'healthy', total: 2, checked: 2, clear: true},
};
for (const name of ['flint', 'moss']) {
  const context = vm.createContext({window: {}});
  for (const file of ['cases.js', `${name}.js`]) {
    vm.runInContext(fs.readFileSync(path.join(root, file), 'utf8'), context);
  }
  const views = JSON.parse(JSON.stringify(vm.runInContext(
    'Object.fromEntries(Object.entries(window.cases).map(([id, rows]) => [id, summarize(rows)]))', context)));
  const failures = Object.keys(expected).filter(id => JSON.stringify(views[id]) !== JSON.stringify(expected[id]));
  assert.deepEqual(failures, name === 'flint' ? ['parked_alarm', 'unread', 'parked_only', 'empty'] : []);
  for (const id of Object.keys(expected)) {
    const reversed = JSON.parse(JSON.stringify(vm.runInContext(`summarize([...window.cases.${id}].reverse())`, context)));
    assert.deepEqual(reversed, views[id], `${name}: ${id} must be order-independent`);
  }
  console.log(`${name}: ${6 - failures.length} full-state cases pass; ${failures.length} expected failures; six order checks pass`);
}
