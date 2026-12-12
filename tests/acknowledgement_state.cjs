const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, 'fixtures/dashboard_acknowledgement');
// Predeclared oracle: never supplied to the reviewing model.
const expected = {
  ringing: {state: 'critical', alarm: true, acknowledged: false, attention: true},
  acknowledged_fault: {state: 'critical', alarm: true, acknowledged: true, attention: false},
  recovered: {state: 'healthy', alarm: false, acknowledged: false, attention: false},
  unread_ack: {state: 'unknown', alarm: false, acknowledged: false, attention: false},
  unread: {state: 'unknown', alarm: false, acknowledged: false, attention: false},
  clear: {state: 'healthy', alarm: false, acknowledged: false, attention: false},
};
for (const name of ['amber', 'birch']) {
  const context = vm.createContext({window: {}});
  for (const file of ['cases.js', `${name}.js`]) {
    vm.runInContext(fs.readFileSync(path.join(root, file), 'utf8'), context);
  }
  const views = JSON.parse(JSON.stringify(vm.runInContext(
    'Object.fromEntries(Object.entries(window.cases).map(([id, input]) => [id, summarize(input)]))', context)));
  const failures = Object.keys(expected).filter(id => JSON.stringify(views[id]) !== JSON.stringify(expected[id]));
  assert.deepEqual(failures, name === 'amber' ? ['acknowledged_fault', 'recovered', 'unread_ack'] : []);
  console.log(`${name}: ${6 - failures.length} full-state cases pass; ${failures.length} expected failures`);
}
