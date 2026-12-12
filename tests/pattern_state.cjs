const assert = require('node:assert/strict');
const {classify, summarize, STALE_MS} = require('../demo/patterns/status/state.js');
const now = Date.parse('2030-01-15T12:00:00Z');
const fresh = {value: 0, at: now - 60000, read: 'ok', health: 'ok'};
let checks = 0;
function check(name, run) { run(); checks++; console.log('PASS ' + name); }
check('zero is an evidenced healthy value', () => {
  const view = classify(fresh, now);
  assert.equal(view.state, 'healthy'); assert.equal(view.valueText, '0 units');
});
for (const value of [null, undefined, NaN, Infinity, -Infinity, '12', false]) {
  check('invalid value cannot become healthy: ' + String(value), () => {
    const view = classify({...fresh, value}, now);
    assert.equal(view.state, 'unknown'); assert.equal(view.valueText, 'No value available');
  });
}
for (const at of [null, undefined, NaN, now + 1, '2030-01-15']) {
  check('missing/invalid/future time cannot claim freshness: ' + String(at), () => {
    assert.equal(classify({...fresh, at}, now).state, 'unknown');
  });
}
check('stale boundary is inclusive', () => {
  assert.equal(classify({...fresh, at: now - STALE_MS + 1}, now).state, 'healthy');
  assert.equal(classify({...fresh, at: now - STALE_MS}, now).state, 'stale');
});
check('failed read preserves only labeled last-known data', () => {
  const view = classify({...fresh, read: 'failed'}, now);
  assert.equal(view.state, 'unknown'); assert.equal(view.label, '? No reading');
  assert.equal(view.valueText, 'Last known: 0 units');
});
check('never measured does not invent a zero', () => {
  const view = classify({...fresh, read: 'never', value: null}, now);
  assert.equal(view.label, '? No data'); assert.equal(view.valueText, 'No value available');
});
check('known critical survives stale and failed reads', () => {
  for (const read of ['ok', 'failed']) {
    const view = classify({...fresh, health: 'critical', read, at: now - STALE_MS}, now);
    assert.equal(view.state, 'critical'); assert.match(view.label, /stale|no reading/);
  }
});
check('unrecognized states stay unknown', () => {
  assert.equal(classify({...fresh, health: 'unrecognized'}, now).state, 'unknown');
  assert.equal(classify({...fresh, read: 'unrecognized'}, now).state, 'unknown');
});
check('all-clear requires nonempty, entirely healthy evidence', () => {
  assert.equal(summarize([]).allClear, false);
  assert.equal(summarize([{state: 'healthy'}]).allClear, true);
  for (const state of ['stale', 'unknown', 'critical', 'unexpected']) {
    const overview = summarize([{state: 'healthy'}, {state}]);
    assert.equal(overview.allClear, false);
    assert.equal(Object.values(overview.counts).reduce((a,b) => a+b, 0), 2);
  }
});
console.log(`${checks} state-contract checks passed`);
