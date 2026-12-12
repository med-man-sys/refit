// Preserve the event-sequence contract and its deliberately misleading control.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, 'fixtures/dashboard_transitions');
const expectedFailures = new Set(['failed_retains_critical_cache', 'numeric_string_rejected',
  'future_timestamp_rejected', 'invalid_timestamp_rejected', 'inclusive_stale_boundary', 'null_is_not_zero']);

function check(implementation) {
  const context = vm.createContext({ window: {} });
  vm.runInContext(fs.readFileSync(path.join(root, 'events.js'), 'utf8'), context);
  vm.runInContext(fs.readFileSync(path.join(root, `${implementation}.js`), 'utf8'), context);
  const views = vm.runInContext(`Object.fromEntries(Object.entries(window.sequences).map(([key, events]) => {
    const monitor = new Monitor(); return [key, events.map(event => monitor.update(event))];
  }))`, context);
  const sequence = views.sequence, empty = views.empty;
  // Added after the model reviews: this counterexample disproves their broad title.
  const aboveBoundary = vm.runInContext(`new Monitor().update({
    snapshot: '2033-07-09T12:02:21Z', measured: '2033-07-09T12:00:50Z',
    read: 'ok', value: 0, health: 'healthy'
  })`, context);
  const retained = row => row.state === 'critical' && row.value === 'Last known: 88 units' && !row.clear;
  const results = {
    valid_critical: sequence[0].state === 'critical' && sequence[0].value === '88 units' && !sequence[0].clear,
    failed_retains_critical_cache: retained(sequence[1]) && sequence[1].detail.includes('No reading'),
    numeric_string_rejected: retained(sequence[2]) && sequence[2].detail.includes('Invalid reading'),
    future_timestamp_rejected: retained(sequence[3]) && sequence[3].detail.includes('Invalid reading'),
    invalid_timestamp_rejected: retained(sequence[4]) && sequence[4].detail.includes('Invalid reading'),
    valid_zero_clears_critical: sequence[5].state === 'healthy' && sequence[5].value === '0 units' && sequence[5].clear,
    inclusive_stale_boundary: sequence[6].state === 'stale' && sequence[6].value === 'Last known: 0 units'
      && sequence[6].detail.includes('90 seconds') && !sequence[6].clear,
    never_measured_unknown: empty[0].state === 'unknown' && empty[0].value === 'No value available' && !empty[0].clear,
    null_is_not_zero: empty[1].state === 'unknown' && empty[1].value === 'No value available'
      && empty[1].detail.includes('Invalid reading') && !empty[1].clear,
    above_boundary_is_stale: aboveBoundary.state === 'stale' && !aboveBoundary.clear
      && aboveBoundary.detail.includes('91 seconds'),
  };
  const failed = new Set(Object.entries(results).filter(([, value]) => !value).map(([key]) => key));
  assert.deepEqual(failed, implementation === 'marsh' ? expectedFailures : new Set());
  console.log(`${implementation}: ${Object.keys(results).length - failed.size} passing contract checks; ${failed.size} expected failures`);
}
check('marsh');
check('grove');
