const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, 'fixtures/dashboard_aggregate');
for (const name of ['sedge', 'alder']) {
  const context = vm.createContext({window: {}});
  vm.runInContext(fs.readFileSync(path.join(root, 'cases.js'), 'utf8'), context);
  vm.runInContext(fs.readFileSync(path.join(root, `${name}.js`), 'utf8'), context);
  const views = vm.runInContext('Object.fromEntries(Object.entries(window.cases).map(([id, rows]) => [id, summarize(rows)]))', context);
  const checks = {
    critical_after_healthy: views.mixed.state === 'critical' && !views.mixed.clear,
    critical_first: views.reversed.state === 'critical' && !views.reversed.clear,
    order_independent: JSON.stringify(views.mixed) === JSON.stringify(views.reversed),
    unread_blocks_clear: views.gap.state === 'unknown' && !views.gap.clear,
    checked_excludes_unread: views.gap.total === 2 && views.gap.checked === 1,
    empty_unknown: views.empty.state === 'unknown' && !views.empty.clear && views.empty.total === 0 && views.empty.checked === 0,
    valid_clear: views.clear.state === 'healthy' && views.clear.clear && views.clear.total === 2 && views.clear.checked === 2,
  };
  const failures = Object.keys(checks).filter(key => !checks[key]);
  assert.deepEqual(failures, name === 'sedge' ? ['critical_after_healthy', 'order_independent', 'unread_blocks_clear', 'checked_excludes_unread', 'empty_unknown'] : []);
  console.log(`${name}: ${7 - failures.length} contract checks pass; ${failures.length} expected failures`);
}
