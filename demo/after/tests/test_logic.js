'use strict';
/* Tests for logic.js and for the page's markup. Plain node, no dependency.
   node tests/test_logic.js                     check the real logic.js and index.html
   node tests/test_logic.js --logic F --page P  check another logic module / page file (used to show the
                                                assertions fail on the code as it was before)
   One PASS or FAIL line per named assertion; then a self-test that feeds wrong functions and wrong pages to the
   same assertions: each must make exactly the assertions named for it fail, and no others. Exit 1 on any failure.
   The page's own render script is run here under node against a tiny fake document (no browser), so the tests see
   what the page really draws. */

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.join(__dirname, '..');
function argValue(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && process.argv[i + 1] ? path.resolve(process.argv[i + 1]) : fallback;
}
const LOGIC_FILE = argValue('--logic', path.join(ROOT, 'logic.js'));
const PAGE_FILE = argValue('--page', path.join(ROOT, 'index.html'));
const LOGIC_SOURCE = fs.readFileSync(LOGIC_FILE, 'utf8'); /* the source that is under test, also with --logic */
const PAGE_HTML = fs.readFileSync(PAGE_FILE, 'utf8');
const LINT_FILE = argValue('--lint', path.join(ROOT, 'tests', 'lint.json'));
const LINT_TEXT = fs.readFileSync(LINT_FILE, 'utf8');
const REAL = require(LOGIC_FILE);

/* ---- the canonical snapshot (decisions.md section 1) ---- */
const CANON = {
  taken: '2026-12-10T13:35',
  zones: [
    { name: 'Zone A', sensor: 'ok', value: 23.4, unit: '\u00b0C', humidity: 61, read: '2026-12-10T13:34', last_good: null },
    { name: 'Zone B', sensor: 'lost', value: null, unit: '\u00b0C', humidity: null, read: null, last_good: null }
  ],
  pump: { name: 'north irrigation pump with a long name', state: 'stopped', started: '2026-12-10T13:09', changed: '2026-12-10T13:12' },
  log: [
    { at: '2026-12-10T13:01', text: 'valve 2 opened' },
    { at: '2026-12-10T13:09', text: 'pump north started' },
    { at: '2026-12-10T13:12', text: 'pump north stopped' },
    { at: '2026-12-10T13:20', text: 'zone B sensor lost' },
    { at: '2026-12-10T13:31', text: 'zone B sensor lost' }
  ]
};

/* ---- helpers ---- */
function clone(x) { return JSON.parse(JSON.stringify(x)); }
function deepFreeze(x) {
  if (x && typeof x === 'object') { Object.keys(x).forEach(k => deepFreeze(x[k])); Object.freeze(x); }
  return x;
}
function eq(actual, expected, label) {
  if (actual !== expected) throw new Error(label + ': expected ' + JSON.stringify(expected) + ', got ' + JSON.stringify(actual));
}
function ok(cond, label) { if (!cond) throw new Error(label); }
function withZoneB(change) { const s = clone(CANON); change(s.zones[1]); return s; }
function withZoneA(change) { const s = clone(CANON); change(s.zones[0]); return s; }
function zoneA() { return clone(CANON.zones[0]); }

/* An independent oracle: is this zone really fine? (test code, not logic.js) */
function oracleMinutes(s) {
  const m = typeof s === 'string' && /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)$/.exec(s);
  if (!m || +m[4] > 23 || +m[5] > 59) return null;
  const ms = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);
  const d = new Date(ms);
  return d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3] ? ms / 60000 : null;
}
/* the expected state of one zone against the snapshot time: unknown | stale | warning | ok */
const STALE_LIMIT_MIN = 10; /* build ruling B1 */
function expectedState(z, taken) {
  const obj = !!z && typeof z === 'object' && !Array.isArray(z);
  if (!obj) return 'unknown';
  const r = oracleMinutes(z.read), t = oracleMinutes(taken);
  const readable = z.sensor === 'ok' && typeof z.value === 'number' && isFinite(z.value) &&
    typeof z.unit === 'string' && z.unit.trim() !== '' && r !== null && t !== null && r <= t;
  if (!readable) return 'unknown';
  if (t - r > STALE_LIMIT_MIN) return 'stale';
  return Object.prototype.hasOwnProperty.call(z, 'warning') && z.warning !== undefined ? 'warning' : 'ok';
}

/* every kind of zone that must never look fine: [label, zone, the arguments after the zone: the snapshot time] */
function brokenZones() {
  const T = CANON.taken;
  const list = [];
  const add = (label, z, args) => list.push([label, z, args || [T]]);
  add('canonical zone B (sensor lost, no value)', clone(CANON.zones[1]));
  add('zone with no value, sensor ok', withZoneB(z => { z.sensor = 'ok'; z.read = '2026-12-10T13:34'; }).zones[1]);
  add('zone with value but sensor lost', withZoneA(z => { z.sensor = 'lost'; }).zones[0]);
  add('value key missing', withZoneA(z => { delete z.value; }).zones[0]);
  add('value NaN', Object.assign(zoneA(), { value: NaN }));
  add('value Infinity', Object.assign(zoneA(), { value: Infinity }));
  add('value is text "23.4"', Object.assign(zoneA(), { value: '23.4' }));
  add('value is empty text', Object.assign(zoneA(), { value: '' }));
  add('value is true', Object.assign(zoneA(), { value: true }));
  add('value is "OK"', Object.assign(zoneA(), { value: 'OK' }));
  add('no unit', withZoneA(z => { delete z.unit; }).zones[0]);
  add('no read time', withZoneA(z => { delete z.read; }).zones[0]);
  add('bad read time', Object.assign(zoneA(), { read: 'yesterday' }));
  add('read time after the snapshot (15 minutes)', Object.assign(zoneA(), { read: '2026-12-10T13:50' }));
  add('read time after the snapshot (one minute)', Object.assign(zoneA(), { read: '2026-12-10T13:36' }));
  add('read time years after the snapshot', Object.assign(zoneA(), { read: '2031-12-10T13:34' }));
  add('no snapshot time given (the order cannot be checked)', zoneA(), []);
  add('snapshot time is null', zoneA(), [null]);
  add('snapshot time is garbage', zoneA(), ['noon']);
  add('snapshot time is a number', zoneA(), [1765373700000]);
  add('sensor field missing', withZoneA(z => { delete z.sensor; }).zones[0]);
  add('sensor field garbage', Object.assign(zoneA(), { sensor: 'fine' }));
  add('sensor ok as boolean', Object.assign(zoneA(), { sensor: true }));
  add('zone is null', null);
  add('zone is undefined', undefined);
  add('zone is empty object', {});
  add('zone is a list', []);
  add('zone is a text', 'Zone A');
  return list;
}

function noValueZones() {
  const bad = [null, NaN, '', 'abc', Infinity, undefined];
  return bad.map(v => ['value ' + String(v), Object.assign(zoneA(), { value: v })])
    .concat([['value key missing', withZoneA(z => { delete z.value; }).zones[0]]]);
}

/* ---- the assertions on logic.js ---- */
const LOGIC_TESTS = [
  ['canonical-zone-states', api => {
    const a = api.zoneState(CANON.zones[0], CANON.taken);
    eq(a.state, 'ok', 'zone A state'); eq(a.glyph, 'square', 'zone A glyph'); eq(a.value, '23.4 \u00b0C', 'zone A value');
    const b = api.zoneState(CANON.zones[1], CANON.taken);
    eq(b.state, 'unknown', 'zone B state'); eq(b.glyph, '?', 'zone B glyph');
    eq(b.word, 'no reading', 'zone B word'); eq(b.value, '?', 'zone B value');
  }],

  ['unknown-is-never-green', api => {
    brokenZones().forEach(([label, z, args]) => {
      const s = api.zoneState(z, ...args);
      eq(expectedState(z, args[0]), 'unknown', label + ': the oracle itself must call this zone unknown');
      eq(s.state, 'unknown', label + ' state'); eq(s.glyph, '?', label + ' glyph');
      eq(s.value, '?', label + ' value'); eq(s.word, 'no reading', label + ' word');
    });
    // a read time after the snapshot says why
    const later = api.zoneState(Object.assign(zoneA(), { read: '2026-12-10T13:50' }), CANON.taken);
    ok(later.flag && later.flag.word === 'read time after the snapshot', 'a read after the snapshot must say "read time after the snapshot"');
    // and a really fine zone is not wrongly hidden
    eq(api.zoneState(zoneA(), CANON.taken).state, 'ok', 'a fine zone');
    eq(api.zoneState(Object.assign(zoneA(), { read: CANON.taken }), CANON.taken).state, 'ok', 'a read at the snapshot time');
    // a warning only comes from a zone that is itself readable
    const w = api.zoneState(Object.assign(zoneA(), { warning: 'too hot' }), CANON.taken);
    eq(w.state, 'warning', 'warning state'); eq(w.glyph, 'triangle', 'warning glyph'); eq(w.word, 'too hot', 'warning word');
    const wu = api.zoneState(Object.assign(zoneA(), { sensor: 'lost', warning: 'too hot' }), CANON.taken);
    eq(wu.state, 'unknown', 'a warning on a lost sensor must stay unknown');
    // three zones: only the unreadable one is unknown
    const three = clone(CANON); three.zones.push(clone(CANON.zones[0]));
    eq(three.zones.map(z => api.zoneState(z, three.taken).state).join(','), 'ok,unknown,ok', 'three zones');
    // an empty list gives no state at all
    eq(CANON.zones.slice(0, 0).map(z => api.zoneState(z, CANON.taken).state).length, 0, 'empty zone list');
  }],

  ['missing-value-is-no-reading', api => {
    noValueZones().forEach(([label, z]) => {
      const s = api.zoneState(z, CANON.taken);
      eq(s.word, 'no reading', label + ' word'); eq(s.value, '?', label + ' value');
      ok(!/\d/.test(s.value) && s.value !== 'OK', label + ': value must not look like a number or OK');
      eq(s.state, 'unknown', label + ' state');
    });
    eq(api.humidityText(CANON.zones[1]), 'humidity: no reading', 'humidity with no value');
    eq(api.humidityText(CANON.zones[0]), 'humidity 61 %', 'humidity with a value');
  }],

  ['humidity-outside-range-is-no-reading', api => {
    [-5, -0.1, 100.1, 400, NaN, Infinity, '61', true, null, undefined, [61], {}].forEach(h =>
      eq(api.humidityText(Object.assign(zoneA(), { humidity: h })), 'humidity: no reading', 'humidity ' + String(h)));
    eq(api.humidityText(Object.assign(zoneA(), { humidity: 0 })), 'humidity 0 %', 'humidity 0 is a reading');
    eq(api.humidityText(Object.assign(zoneA(), { humidity: 100 })), 'humidity 100 %', 'humidity 100 is a reading');
    eq(api.humidityText(Object.assign(zoneA(), { humidity: 61.5 })), 'humidity 61.5 %', 'humidity 61.5');
    eq(api.humidityText(null), 'humidity: no reading', 'no zone');
  }],

  ['zero-is-a-reading', api => {
    const s = api.zoneState(Object.assign(zoneA(), { value: 0 }), CANON.taken);
    eq(s.state, 'ok', 'zero state'); eq(s.value, '0 \u00b0C', 'zero value');
    eq(api.zoneState(Object.assign(zoneA(), { value: -3.5 }), CANON.taken).value, '-3.5 \u00b0C', 'negative value');
  }],

  ['offline-word-kept', api => {
    const b = api.zoneState(CANON.zones[1], CANON.taken);
    ok(b.flag && b.flag.word === 'sensor offline', 'zone B must carry the word "sensor offline"');
    eq(b.flag.state, 'warning', 'offline word state');
    // value present but sensor lost: the word stays, the value is not shown as a reading
    const lost = api.zoneState(withZoneA(z => { z.sensor = 'lost'; }).zones[0], CANON.taken);
    ok(lost.flag && lost.flag.word === 'sensor offline', 'value with lost sensor keeps the offline word');
    eq(lost.value, '?', 'value with lost sensor');
    // a zone that is fine, or only missing a value, does not claim the sensor is offline
    eq(api.zoneState(CANON.zones[0], CANON.taken).flag, null, 'fine zone has no offline word');
    eq(api.zoneState(Object.assign(zoneA(), { value: null }), CANON.taken).flag, null, 'no value, sensor ok: no offline claim');
  }],

  ['stale-after-ten-minutes', api => {
    eq(api.STALE_AFTER_MIN, 10, 'the named limit STALE_AFTER_MIN');
    const at = read => api.zoneState(Object.assign(zoneA(), { read }), CANON.taken);
    eq(at('2026-12-10T13:25').state, 'ok', '10 minutes before is still current');
    const s = at('2026-12-10T13:24');
    eq(s.state, 'stale', '11 minutes before the snapshot'); eq(s.value, '23.4 \u00b0C', 'stale keeps its value');
    eq(s.word, 'read 11m before the snapshot', 'stale word is the age');
    ok(s.glyph !== 'square' && s.glyph !== 'triangle', 'a stale reading must not get the ok or warning glyph');
    eq(at('2026-12-10T13:21').word, 'read 14m before the snapshot', 'the grammar example, 14 minutes');
    eq(at('2026-12-09T13:34').state, 'stale', 'a day old');
    eq(at('2023-12-10T13:34').state, 'stale', 'three years old');
    eq(at('2023-12-10T13:34').word, 'read 1096d before the snapshot', 'three years old, in days');
    // a stale reading keeps a warning it carries
    const sw = api.zoneState(Object.assign(zoneA(), { read: '2026-12-10T12:00', warning: 'too hot' }), CANON.taken);
    eq(sw.state, 'stale', 'stale with a warning'); ok(sw.flag && sw.flag.word === 'too hot', 'the warning of a stale reading is kept');
    // the oracle agrees on a run of ages
    for (let m = 0; m <= 40; m++) {
      const t = Date.UTC(2026, 11, 10, 13, 35) - m * 60000, d = new Date(t);
      const read = d.toISOString().slice(0, 16);
      eq(at(read).state, expectedState(Object.assign(zoneA(), { read }), CANON.taken), 'age ' + m + ' minutes');
    }
  }],

  ['warning-is-never-dropped', api => {
    const w = x => api.zoneState(Object.assign(zoneA(), { warning: x }), CANON.taken);
    eq(w('too hot').state, 'warning', 'a warning text'); eq(w('too hot').word, 'too hot', 'its word');
    eq(w('  too hot ').word, 'too hot', 'its word, trimmed');
    [true, false, 0, 1, '', '   ', {}, { a: 1 }, [], ['x'], null].forEach(x => {
      const s = w(x);
      eq(s.state, 'warning', 'warning ' + JSON.stringify(x) + ' state'); eq(s.glyph, 'triangle', 'warning ' + JSON.stringify(x) + ' glyph');
      eq(s.word, 'warning (no detail)', 'warning ' + JSON.stringify(x) + ' word');
    });
    eq(api.zoneState(zoneA(), CANON.taken).state, 'ok', 'no warning key is ok');
    eq(api.zoneState(Object.assign(zoneA(), { warning: undefined }), CANON.taken).state, 'ok', 'warning undefined is no warning');
    // an unreadable zone stays unknown but still says what the data said
    const u = api.zoneState(Object.assign(zoneA(), { sensor: 'lost', warning: true }), CANON.taken);
    eq(u.state, 'unknown', 'unreadable zone with a warning'); ok(u.flag && /warning \(no detail\)/.test(u.flag.word), 'the warning is kept on an unknown zone');
    ok(/sensor offline/.test(u.flag.word), 'and the offline word is kept with it');
  }],

  ['header-count-is-computed', api => {
    eq(api.headerLine(CANON), 'snapshot 13:35 \u00b7 2 zones', 'canonical header');
    const three = clone(CANON); three.zones.push(clone(CANON.zones[0]));
    eq(api.headerLine(three), 'snapshot 13:35 \u00b7 3 zones', 'three zones');
    const one = clone(CANON); one.zones.pop();
    eq(api.headerLine(one), 'snapshot 13:35 \u00b7 1 zone', 'one zone');
    const none = clone(CANON); none.zones = [];
    eq(api.headerLine(none), 'snapshot 13:35 \u00b7 0 zones', 'empty zone list');
    const later = clone(CANON); later.taken = '2026-12-10T09:07';
    eq(api.headerLine(later), 'snapshot 09:07 \u00b7 2 zones', 'other snapshot time');
    const notime = clone(CANON); delete notime.taken;
    eq(api.headerLine(notime), 'snapshot time unknown \u00b7 2 zones', 'no snapshot time');
    const nozones = clone(CANON); delete nozones.zones;
    eq(api.headerLine(nozones), 'snapshot 13:35 \u00b7 zones unknown', 'no zone list');
    const h = api.headerLine(CANON);
    ok(!/30 s|every|updated|three/.test(h), 'the header must not name a refresh rhythm or a typed count');
  }],

  ['last-good-not-recorded', api => {
    eq(api.lastGoodText(CANON.zones[1], CANON.taken), 'last good reading: not recorded', 'zone B');
    eq(api.lastGoodText(CANON.zones[0], CANON.taken), 'last good reading: not recorded', 'zone A without a record');
    const rec = withZoneB(z => { z.last_good = { value: 21.5, at: '2026-12-10T13:05' }; }).zones[1];
    eq(api.lastGoodText(rec, CANON.taken), 'last good reading: 21.5 \u00b0C at 13:05', 'with a record');
    const bad = withZoneB(z => { z.last_good = { value: 'warm', at: '2026-12-10T13:05' }; }).zones[1];
    eq(api.lastGoodText(bad, CANON.taken), 'last good reading: not recorded', 'malformed record');
    const noTime = withZoneB(z => { z.last_good = { value: 21.5 }; }).zones[1];
    eq(api.lastGoodText(noTime, CANON.taken), 'last good reading: not recorded', 'record without a time');
    const other = withZoneB(z => { z.last_good = { value: 21.5, at: '2026-12-09T23:50' }; }).zones[1];
    eq(api.lastGoodText(other, CANON.taken), 'last good reading: 21.5 \u00b0C at 2026-12-09 23:50', 'record from another day');
  }],

  ['age-text', api => {
    eq(api.ageText('2026-12-10T13:34', CANON.taken), 'read 1m before the snapshot', 'one minute');
    eq(api.ageText('2026-12-10T12:20', CANON.taken), 'read 1h 15m before the snapshot', 'one hour fifteen');
    eq(api.ageText('2026-12-08T13:35', CANON.taken), 'read 2d before the snapshot', 'two days');
    eq(api.ageText(undefined, CANON.taken), 'read time not recorded', 'no read time');
    eq(api.ageText('2026-12-10T13:34', 'later'), 'read time not recorded', 'no snapshot time');
    ok(/not valid/.test(api.ageText('2026-12-10T13:50', CANON.taken)), 'a read after the snapshot is not valid');
  }],

  /* U02: the log is a list, newest first, every entry with its date */
  ['log-newest-first-with-dates', api => {
    const rows = snap => { const l = api.logEntries(snap); return l.items.map(e => e.when + ' ' + e.text).join(' | ') + (l.note ? ' [' + l.note + ']' : ''); };
    eq(rows(CANON), '2026-12-10 13:31 zone B sensor lost | 2026-12-10 13:20 zone B sensor lost | 2026-12-10 13:12 pump north stopped | 2026-12-10 13:09 pump north started | 2026-12-10 13:01 valve 2 opened', 'canonical log: newest first, each with its date');
    const shuffled = clone(CANON); shuffled.log = [CANON.log[2], CANON.log[4], CANON.log[0], CANON.log[3], CANON.log[1]];
    eq(rows(shuffled), rows(CANON), 'the order comes from the times, not from the order in the snapshot');
    const days = clone(CANON); days.log = [{ at: '2026-12-09T23:50', text: 'door closed' }, { at: '2026-12-10T00:05', text: 'door opened' }, { at: '2026-12-08T08:00', text: 'valve 1 opened' }];
    eq(rows(days), '2026-12-10 00:05 door opened | 2026-12-09 23:50 door closed | 2026-12-08 08:00 valve 1 opened', 'entries of other days: the date is shown and the order crosses midnight');
    const same = clone(CANON); same.log = [{ at: '2026-12-10T13:00', text: 'first' }, { at: '2026-12-10T13:00', text: 'second' }];
    eq(rows(same), '2026-12-10 13:00 second | 2026-12-10 13:00 first', 'the same minute: the later entry of the snapshot is the newer');
    const odd = clone(CANON); odd.log = [{ at: 'soon', text: 'no time' }, { at: '2026-12-10T13:01', text: 'valve 2 opened' }, { text: 'no time at all' }, 'text', null, { at: '2026-12-10T13:09', text: '  ' }];
    eq(rows(odd), '2026-12-10 13:09 event not described | 2026-12-10 13:01 valve 2 opened | time not recorded event not described | time not recorded event not described | time not recorded no time at all | time not recorded no time', 'entries that cannot be placed come last and say so; nothing is invented');
    const none = clone(CANON); none.log = [];
    eq(rows(none), ' [no events recorded]', 'empty log');
    const nolog = clone(CANON); delete nolog.log;
    eq(rows(nolog), ' [not available]', 'no log');
    [null, undefined, 'x', 5, []].forEach(bad => eq(rows(bad), ' [not available]', 'a snapshot that is not an object'));
    eq(api.logDateTime('2026-12-10T13:31'), '2026-12-10 13:31', 'date and time of one stamp');
    eq(api.logDateTime('2026-02-30T13:31'), null, 'an impossible date');
    eq(api.logDateTime(undefined), null, 'no stamp');
    eq(api.LOG_HEADING, 'Event log', 'the heading of the log');
    eq(api.pumpName(CANON), 'north irrigation pump with a long name', 'pump name');
    eq(api.pumpName({}), 'pump name not recorded', 'no pump');
  }],

  ['functions-are-pure', api => {
    const frozen = deepFreeze(clone(CANON));
    const run = () => JSON.stringify([
      frozen.zones.map(z => api.zoneState(z, frozen.taken)), api.headerLine(frozen), api.logEntries(frozen), api.pumpName(frozen),
      frozen.zones.map(z => [api.zoneName(z), api.humidityText(z), api.ageText(z.read, frozen.taken), api.lastGoodText(z, frozen.taken)]),
      api.cardsView(frozen)
    ]);
    eq(run(), run(), 'same input, same output');
    eq(JSON.stringify(frozen), JSON.stringify(CANON), 'the input is unchanged');
  }],

  /* the view model: everything the page draws, decided in logic.js */
  ['cards-view-unknown-never-ok', api => {
    const T = CANON.taken;
    const check = (label, snap) => {
      const v = api.cardsView(snap);
      ok(v && Array.isArray(v.cards), label + ': cardsView returns a list of cards');
      eq(v.cards.length, snap.zones.length, label + ' number of cards');
      v.cards.forEach((c, i) => {
        const want = expectedState(snap.zones[i], snap.taken);
        eq(c.stateClass, 'state-' + want, label + ' card ' + i + ' state class');
        ok(c.valueClass.split(/\s+/).indexOf('state-' + want) >= 0 && !/state-ok/.test(c.valueClass.replace('state-' + want, '')), label + ' card ' + i + ' value class');
        if (want === 'unknown') {
          eq(c.valueText, '?', label + ' card ' + i + ' value'); eq(c.glyphClass, null, label + ' card ' + i + ' glyph');
          ok(c.wordText === 'no reading' && /state-unknown/.test(c.wordClass), label + ' card ' + i + ' word');
          ok(JSON.stringify(c).indexOf('state-ok') < 0 && JSON.stringify(c).indexOf('glyph-square') < 0, label + ' card ' + i + ' must not hold state-ok or the square glyph');
          ok(c.mutedLines.length === 1 && /^last good reading: /.test(c.mutedLines[0]), label + ' card ' + i + ' says what is known of the last good reading');
        }
      });
      return v;
    };
    const v = check('canonical', CANON);
    eq(v.cards[0].title, 'Zone A', 'card A title'); eq(v.cards[0].valueText, '23.4 °C', 'card A value');
    eq(v.cards[0].glyphClass, 'glyph glyph-square', 'card A glyph'); eq(v.cards[0].wordText, null, 'card A word is its value');
    eq(v.cards[0].mutedLines.join('|'), 'humidity 61 %|read 1m before the snapshot', 'card A muted lines');
    eq(v.cards[1].title, 'Zone B', 'card B title');
    eq(v.cards[1].flagText, 'sensor offline', 'card B offline word'); eq(v.cards[1].flagClass, 'state-warning', 'card B offline class');
    eq(v.cards[1].mutedLines.join('|'), 'last good reading: not recorded', 'card B last good');
    check('zone with no value', withZoneA(z => { z.value = null; }));
    check('value with sensor lost', withZoneA(z => { z.sensor = 'lost'; }));
    check('read after the snapshot', withZoneA(z => { z.read = '2026-12-10T14:50'; }));
    check('no read time', withZoneA(z => { delete z.read; }));
    check('no snapshot time', (() => { const s = clone(CANON); delete s.taken; return s; })());
    check('stale, warning and fine together', (() => { const s = clone(CANON); s.zones.push(Object.assign(zoneA(), { read: '2026-12-10T12:00' }), Object.assign(zoneA(), { warning: 'too hot' })); return s; })());
    const stale = api.cardsView((() => { const s = clone(CANON); s.zones[0].read = '2026-12-10T13:21'; return s; })()).cards[0];
    eq(stale.stateClass, 'state-stale', 'stale card class'); eq(stale.glyphClass, null, 'stale card has no glyph');
    eq(stale.wordText, 'read 14m before the snapshot', 'stale card word'); eq(stale.valueText, '23.4 °C', 'stale card value');
    const warn = api.cardsView((() => { const s = clone(CANON); s.zones[0].warning = true; return s; })()).cards[0];
    eq(warn.stateClass, 'state-warning', 'a warning card'); eq(warn.wordText, 'warning (no detail)', 'a warning card word');
    eq(api.cardsView({ taken: T, zones: [] }).cards.length, 0, 'empty zone list');
  }],

  ['cards-view-header-and-log', api => {
    const v = api.cardsView(CANON);
    eq(v.headerText, api.headerLine(CANON), 'header equals headerLine'); eq(v.headerText, 'snapshot 13:35 · 2 zones', 'header text');
    eq(JSON.stringify(v.logItems), JSON.stringify(api.logEntries(CANON).items), 'log items equal logEntries'); eq(v.logHeading, 'Event log', 'log heading');
    eq(v.logNote, null, 'a log with entries has no note'); eq(v.logItems.length, 5, 'five log items');
    eq(v.logItems[0].when + ' ' + v.logItems[0].text, '2026-12-10 13:31 zone B sensor lost', 'the first log item is the newest, with its date'); eq(v.pumpName, 'north irrigation pump with a long name', 'pump name');
    const three = clone(CANON); three.zones.push(zoneA());
    eq(api.cardsView(three).headerText, 'snapshot 13:35 · 3 zones', 'three zones'); eq(api.cardsView(three).cards.length, 3, 'three cards');
    const none = clone(CANON); none.zones = [];
    eq(api.cardsView(none).headerText, 'snapshot 13:35 · 0 zones', 'empty zone list'); eq(api.cardsView(none).cards.length, 0, 'no cards');
    [null, undefined, 'x', 5, []].forEach(bad => {
      const b = api.cardsView(bad);
      eq(b.headerText, 'snapshot could not be read', 'unreadable snapshot header'); eq(b.cards.length, 0, 'unreadable snapshot has no cards');
      eq(b.logItems.length, 0, 'unreadable snapshot has no log items'); eq(b.logNote, 'not available', 'unreadable snapshot log note'); eq(b.logHeading, 'Event log', 'unreadable snapshot log heading');
    });
    const nozones = clone(CANON); delete nozones.zones;
    eq(api.cardsView(nozones).cards.length, 0, 'no zone list, no cards'); eq(api.cardsView(nozones).headerText, 'snapshot 13:35 · zones unknown', 'no zone list header');
  }],

  /* U03: the pump card shows the pump's state from the snapshot, in the state grammar */
  ['pump-state-from-snapshot', api => {
    const T = CANON.taken;
    const pump = change => Object.assign(clone(CANON.pump), change);
    const s = api.pumpState(CANON.pump, T);
    eq(s.state, 'ok', 'canonical pump state'); eq(s.glyph, 'square', 'canonical pump glyph'); eq(s.value, 'stopped 13:12', 'canonical pump value');
    eq(s.flag, null, 'canonical pump flag'); eq(s.muted.join('|'), 'started 13:09', 'canonical pump muted line');
    eq(api.pumpState(pump({ state: 'running', changed: '2026-12-10T13:30' }), T).value, 'running since 13:30', 'a running pump');
    eq(api.pumpState(pump({ changed: '2026-12-09T23:50' }), T).value, 'stopped 2026-12-09 23:50', 'a change on another day shows its date');
    eq(api.pumpState(pump({ changed: '2026-12-10T13:35' }), T).value, 'stopped 13:35', 'a change at the snapshot time');
    // what the page may not say: a state that is not in the snapshot is unknown, never "stopped", never ok
    [undefined, null, '', 'broken', 'STOPPED', 'on', true, 0, ['stopped'], { a: 1 }, '__proto__', 'constructor'].forEach(x => {
      const u = api.pumpState(pump({ state: x }), T);
      eq(u.state, 'unknown', 'pump state ' + JSON.stringify(x) + ': state'); eq(u.glyph, '?', 'pump state ' + JSON.stringify(x) + ': glyph');
      eq(u.value, '?', 'pump state ' + JSON.stringify(x) + ': value'); eq(u.word, 'no reading', 'pump state ' + JSON.stringify(x) + ': word');
      ok(u.muted.length === 1 && /not recorded/.test(u.muted[0]), 'pump state ' + JSON.stringify(x) + ': says that no state is recorded');
    });
    const nostate = clone(CANON.pump); delete nostate.state;
    [nostate, {}, null, undefined, 'stopped', [], 7].forEach((p, i) => {
      const u = api.pumpState(p, T);
      eq(u.state, 'unknown', 'no usable pump ' + i + ': state'); eq(u.value, '?', 'no usable pump ' + i + ': value'); eq(u.word, 'no reading', 'no usable pump ' + i + ': word');
    });
    // a change time after the snapshot cannot be true: unknown, and it says why
    const fut = api.pumpState(pump({ changed: '2026-12-10T13:50' }), T);
    eq(fut.state, 'unknown', 'a change after the snapshot'); ok(fut.flag && /after the snapshot/.test(fut.flag.word), 'the future change says why it is not shown');
    eq(fut.value, '?', 'a change after the snapshot: value');
    // no usable change time: the state stays, no time is invented
    [undefined, null, 'noon', '2026-13-40T99:99', 42].forEach(x => {
      const n = api.pumpState(pump({ changed: x }), T);
      eq(n.state, 'ok', 'change time ' + JSON.stringify(x) + ': state'); eq(n.value, 'stopped', 'change time ' + JSON.stringify(x) + ': no time is invented');
      ok(n.muted.indexOf('time not recorded') >= 0, 'change time ' + JSON.stringify(x) + ': says the time is not recorded');
      ok(!/\d/.test(n.value + n.muted.join('')) , 'change time ' + JSON.stringify(x) + ': no number is shown');
    });
    // the start time is shown only when it is valid and not after the change
    eq(api.pumpState(pump({ started: undefined }), T).muted.length, 0, 'no start time, no line');
    eq(api.pumpState(pump({ started: 'x' }), T).muted.length, 0, 'bad start time, no line');
    eq(api.pumpState(pump({ started: '2026-12-10T13:20' }), T).muted.length, 0, 'a start after the change contradicts the data: no line');
    eq(api.pumpState(pump({ state: 'running', changed: '2026-12-10T13:30' }), T).muted.length, 0, 'a running pump has no start line');
    // no snapshot time: the order cannot be checked, but the state in the snapshot is still the state
    eq(api.pumpState(CANON.pump, undefined).value, 'stopped 2026-12-10 13:12', 'no snapshot time: the date is shown');
    // the view model carries it
    const v = api.cardsView(CANON).pump;
    eq(v.valueClass, 'val state-ok', 'pump value class'); eq(v.glyphClass, 'glyph glyph-square', 'pump glyph class'); eq(v.valueText, 'stopped 13:12', 'pump value text');
    eq(v.wordText, null, 'pump word is its value'); eq(v.flagText, null, 'pump flag'); eq(v.mutedLines.join('|'), 'started 13:09', 'pump muted lines');
    const bad = clone(CANON); bad.pump.state = 'broken';
    const b = api.cardsView(bad).pump;
    eq(b.valueClass, 'val state-unknown', 'unknown pump class'); eq(b.glyphClass, null, 'unknown pump has no glyph'); eq(b.valueText, '?', 'unknown pump value');
    eq(b.wordText, 'no reading', 'unknown pump word'); eq(b.wordClass, 'word state-unknown', 'unknown pump word class');
    ok(JSON.stringify(b).indexOf('state-ok') < 0 && JSON.stringify(b).indexOf('glyph-square') < 0, 'an unknown pump carries an ok class');
    const nopump = clone(CANON); delete nopump.pump;
    eq(api.cardsView(nopump).pump.valueText, '?', 'a snapshot without a pump: unknown');
    [null, undefined, 'x', 5, []].forEach(x => eq(api.cardsView(x).pump.valueText, '?', 'an unreadable snapshot: the pump is unknown'));
    // nothing on the pump can start, stop or water anything, not even as text
    ok(!/\b(start|stop|water|turn on|turn off|switch)\b/i.test(JSON.stringify(v)), 'the pump view offers an action: ' + JSON.stringify(v));
  }]
];

/* ---- the assertions on the page's markup and the sources ---- */
function stripBlocks(html) { return html.replace(/<script[\s\S]*?<\/script>/gi, '').replace(/<style[\s\S]*?<\/style>/gi, ''); }
function styleOf(html) { return (html.match(/<style[^>]*>([\s\S]*?)<\/style>/i) || [, ''])[1]; }
function snapshotOf(html) {
  const m = /<script type="application\/json" id="snapshot">([\s\S]*?)<\/script>/.exec(html);
  if (!m) throw new Error('no <script type="application/json" id="snapshot"> in the page');
  return JSON.parse(m[1]);
}

/* ---- run the page's own render script under node, against a tiny fake document ---- */
function fakeEl(tag) {
  const n = { tag, className: '', textContent: '', children: [], attrs: {} };
  n.appendChild = c => { n.children.push(c); return c; };
  n.insertBefore = (c, ref) => { const i = n.children.indexOf(ref); if (i < 0) n.children.push(c); else n.children.splice(i, 0, c); return c; };
  n.setAttribute = (k, v) => { n.attrs[k] = v; };
  n.addEventListener = () => {};
  return n;
}
const SNAPSHOT_TAG = /(<script type="application\/json" id="snapshot">)([\s\S]*?)(<\/script>)/;
function withSnapshot(html, snap) { /* snap: an object, or a string to put in as it is */
  if (!SNAPSHOT_TAG.test(html)) throw new Error('no snapshot script in the page');
  return html.replace(SNAPSHOT_TAG, (all, a, b, c) => a + (typeof snap === 'string' ? snap : JSON.stringify(snap)) + c);
}
function runPage(html, api) {
  const m = SNAPSHOT_TAG.exec(html);
  const ids = {};
  ['headline', 'log-heading', 'log', 'pump-name', 'cards', 'pumps'].forEach(id => { ids[id] = fakeEl('div'); });
  ids.cards.children.push(ids.pumps);
  ids.snapshot = fakeEl('script'); ids.snapshot.textContent = m ? m[2] : '';
  const document = { body: fakeEl('body'), getElementById: id => ids[id] || null, createElement: fakeEl, querySelector: () => fakeEl('button') };
  const errors = [];
  const sandbox = { document, setInterval: () => 0, setTimeout: () => 0 }; /* timers are stubs: page-stays-idle looks for them */
  const made = []; /* the tag of every element the page's script makes */
  document.createElement = tag => { made.push(tag); return fakeEl(tag); };
  if (/<script src="logic\.js"><\/script>/.test(html)) sandbox.GreenhouseLogic = api; /* only a page that loads logic.js has it */
  const ctx = vm.createContext(sandbox);
  const re = /<script\b([^>]*)>([\s\S]*?)<\/script>/gi;
  let s;
  while ((s = re.exec(html))) {
    if (/\bsrc=|application\/json/.test(s[1])) continue; /* logic.js is the api given; the snapshot is data */
    try { vm.runInContext(s[2], ctx, { timeout: 2000 }); } catch (e) { errors.push(String(e && e.message)); }
  }
  /* every error counts (U03 removed the two old calls to functions that did not exist, and the filter for them) */
  const zoneCards = ids.cards.children.filter(c => c !== ids.pumps);
  return { ids, errors, zoneCards, made };
}
/* the log list as drawn: "date text | date text", or the note when there are no items */
function logRows(ul) {
  return ul.children.map(li => (li.children.length ? li.children.map(c => c.textContent).join(' ') : li.textContent)).join(' | ');
}
function walk(n, fn) { fn(n); n.children.forEach(c => walk(c, fn)); }
function classesIn(n) { const out = []; walk(n, x => { if (x.className) out.push(x.className); }); return out; }
function textsIn(n) { const out = []; walk(n, x => { if (x.textContent) out.push(x.textContent); }); return out; }
function pageSays(html, api, snap) {
  const r = runPage(snap === undefined ? html : withSnapshot(html, snap), api);
  ok(r.errors.length === 0, 'the page script failed: ' + r.errors.join('; '));
  return r;
}
/* the zone cards the page drew, read back: title, classes of the value, the texts */
function readCard(c) {
  const val = c.children.find(x => /\bval\b/.test(x.className));
  return {
    title: (c.children.find(x => x.tag === 'h2') || {}).textContent,
    valClass: val ? val.className : null,
    valText: val ? val.children.filter(x => !/glyph/.test(x.className)).map(x => x.textContent).join('') : null,
    glyphs: val ? val.children.filter(x => /glyph/.test(x.className)).map(x => x.className) : [],
    classes: classesIn(c), texts: textsIn(c)
  };
}

const PAGE_TESTS = [
  ['page-snapshot-is-canonical', (api, ctx) => {
    const s = snapshotOf(ctx.html);
    eq(s.taken, CANON.taken, 'taken');
    ok(Array.isArray(s.zones) && s.zones.length === 2, 'two zones in the snapshot');
    eq(s.zones[0].name, 'Zone A', 'zone A name'); eq(s.zones[0].value, 23.4, 'zone A value');
    eq(s.zones[0].humidity, 61, 'zone A humidity'); eq(s.zones[0].read, '2026-12-10T13:34', 'zone A read time');
    eq(s.zones[1].name, 'Zone B', 'zone B name'); eq(s.zones[1].sensor, 'lost', 'zone B sensor');
    eq(s.zones[1].value, null, 'zone B value'); eq(s.zones[1].last_good, null, 'zone B last good reading');
    eq(s.pump.name, CANON.pump.name, 'pump name');
    eq(s.pump.state, 'stopped', 'pump state'); eq(s.pump.changed, '2026-12-10T13:12', 'pump changed'); eq(s.pump.started, '2026-12-10T13:09', 'pump started');
    eq(JSON.stringify(s.log), JSON.stringify(CANON.log), 'log');
  }],

  ['no-fixed-colour-class-in-html', (api, ctx) => {
    const markup = stripBlocks(ctx.html);
    const bad = /\b(ok|warn|warning|unknown|unk|good|bad|green|amber|red|state-[a-z]+)\b/;
    (markup.match(/class="([^"]*)"/g) || []).forEach(attr => {
      attr.slice(7, -1).split(/\s+/).forEach(tok => ok(!bad.test(tok), 'fixed colour class in the markup: ' + tok));
    });
    ok(!/style="[^"]*color/i.test(markup), 'inline colour in the markup');
  }],

  ['no-state-words-typed-in-html', (api, ctx) => {
    const markup = stripBlocks(ctx.html);
    ['sensor offline', 'no reading', '>OK<', 'three zones', 'two zones', 'last reading', 'not recorded', '23.4', 'updated every', 'stopped', 'running', '13:12']
      .forEach(w => ok(markup.indexOf(w) < 0, 'typed in the markup instead of coming from the snapshot and logic.js: ' + w));
  }],

  ['offline-word-in-flow', (api, ctx) => {
    const css = styleOf(ctx.html);
    const rules = css.match(/[^{}]+\{[^}]*\}/g) || [];
    rules.forEach(r => {
      const sel = r.slice(0, r.indexOf('{')).trim();
      ok(!/position\s*:\s*(absolute|fixed)/.test(r), 'absolutely positioned rule: ' + sel + ' (U03 removed the last one, the old x button)');
    });
    ok(!/\.tag\b/.test(css), 'the old absolutely placed .tag rule is still there');
  }],

  ['page-renders-from-logic', (api, ctx) => {
    ok(/<script src="logic\.js"><\/script>/.test(ctx.html), 'the page does not load logic.js');
    ['cardsView', 'getElementById(\'snapshot\')'].forEach(w => ok(ctx.html.indexOf(w) >= 0, 'the page never uses ' + w));
  }],

  /* the render script may take class names and texts from the view model of logic.js and from nothing else */
  ['page-classes-and-text-from-view-model', (api, ctx) => {
    const scripts = [];
    const re = /<script\b([^>]*)>([\s\S]*?)<\/script>/gi;
    let s;
    while ((s = re.exec(ctx.html))) if (!/\bsrc=|application\/json/.test(s[1])) scripts.push(s[2]);
    const code = scripts.filter(c => c.indexOf('cardsView') >= 0).join('\n');
    ok(code !== '', 'no inline render script that calls cardsView');
    ok(!/['"][^'"\n]*state-[^'"\n]*['"]/.test(code), 'a state class is typed in the render script');
    ok(!/['"](OK|ok|warn|warning|unknown|unk|green|amber|red|no reading|sensor offline|\?)['"]/.test(code), 'a state word is typed in the render script');
    const assigns = (name) => (code.match(new RegExp('\\.' + name + '\\s*=[^=][^;\\n]*', 'g')) || []).map(a => a.replace(/^[^=]*=\s*/, '').trim());
    assigns('className').forEach(r => ok(r === 'cls', 'className set from something that is not the view model: ' + r));
    assigns('textContent').forEach(r => ok(r === 'text' || /^view\.\w+$/.test(r), 'textContent set from something that is not the view model: ' + r));
    const noDef = code.replace(/function\s+el\s*\([^)]*\)/, '');
    const calls = noDef.match(/\bel\([^()]*\)/g) || [];
    eq(calls.length, (noDef.match(/\bel\(/g) || []).length, 'every el() call has plain arguments (no calls inside the arguments)');
    ok(calls.length >= 5,'the render script builds no cards through el(): ' + calls.length + ' calls found');
    calls.forEach(c => {
      const a = c.slice(3, -1).split(',').map(x => x.trim());
      const clsOk = a.length < 2 || ['\'\'', '\'card\'', '\'muted\'', '\'entry\'', '\'when\'', '\'what\''].indexOf(a[1]) >= 0 || /^c\.\w+$/.test(a[1]);
      ok(clsOk, 'a class that is not from the view model in ' + c);
      const txtOk = a.length < 3 || /^(c\.\w+|e\.\w+|view\.\w+|line)$/.test(a[2]);
      ok(txtOk, 'a text that is not from the view model in ' + c);
    });
    ok(!/\bsnap\.(zones|taken|log|pump)\b/.test(code), 'the render script reads the snapshot itself instead of the view model');
  }],

  ['page-draws-unknown-as-unknown', (api, ctx) => {
    const scenarios = [
      ['canonical', undefined],
      ['zone with no value', withZoneA(z => { z.value = null; })],
      ['zone with value but sensor lost', withZoneA(z => { z.sensor = 'lost'; })],
      ['zone B readable and fine, zone A with no reading', (() => { const s = clone(CANON); s.zones[0].value = null; s.zones[1] = Object.assign(zoneA(), { name: 'Zone B' }); return s; })()],
      ['read after the snapshot', withZoneA(z => { z.read = '2026-12-10T14:50'; })],
      ['no read time', withZoneA(z => { delete z.read; })],
      ['no snapshot time', (() => { const s = clone(CANON); delete s.taken; return s; })()],
      ['three zones', (() => { const s = clone(CANON); s.zones.push(clone(CANON.zones[1])); return s; })()],
      ['stale reading and a warning', (() => { const s = clone(CANON); s.zones[0].read = '2026-12-10T13:00'; s.zones.push(Object.assign(zoneA(), { warning: 'too hot' })); return s; })()]
    ];
    scenarios.forEach(([label, snap]) => {
      const use = snap || CANON;
      const r = pageSays(ctx.html, api, snap);
      eq(r.zoneCards.length, use.zones.length, label + ': number of zone cards');
      r.zoneCards.forEach((card, i) => {
        const c = readCard(card), want = expectedState(use.zones[i], use.taken);
        ok(c.valClass !== null, label + ' card ' + i + ': no value element');
        ok(c.valClass.split(/\s+/).indexOf('state-' + want) >= 0, label + ' card ' + i + ': value class is "' + c.valClass + '", expected state-' + want);
        eq(c.texts.indexOf('sensor offline') >= 0, !!use.zones[i] && use.zones[i].sensor === 'lost', label + ' card ' + i + ': the word "sensor offline" is shown exactly for a lost sensor');
        if (want === 'unknown') {
          eq(c.valText, '?', label + ' card ' + i + ' value text'); eq(c.glyphs.length, 0, label + ' card ' + i + ' glyphs');
          ok(c.texts.indexOf('no reading') >= 0, label + ' card ' + i + ': the word "no reading" is not on the card');
          ok(!c.classes.some(k => /state-ok|glyph-square/.test(k)), label + ' card ' + i + ': an unknown zone carries an ok class: ' + c.classes.join(' | '));
          ok(c.texts.indexOf('OK') < 0 && !c.texts.some(t => /^\d/.test(t) && /°C/.test(t)), label + ' card ' + i + ': an unknown zone shows OK or a number');
        } else if (want === 'ok') {
          ok(c.glyphs.some(k => /glyph-square/.test(k)), label + ' card ' + i + ': the ok glyph is missing');
        } else if (want === 'stale') {
          ok(!c.classes.some(k => /state-ok|glyph-square/.test(k)), label + ' card ' + i + ': a stale zone carries an ok class');
        }
      });
    });
    const b = readCard(pageSays(ctx.html, api).zoneCards[1]);
    ok(b.texts.indexOf('sensor offline') >= 0, 'zone B: the word "sensor offline" is not on the card');
    ok(b.texts.indexOf('last good reading: not recorded') >= 0, 'zone B: "last good reading: not recorded" is not on the card');
    eq(b.title, 'Zone B', 'zone B title');
  }],

  ['page-header-and-log-from-snapshot', (api, ctx) => {
    const r = pageSays(ctx.html, api);
    eq(r.ids.headline.textContent, 'snapshot 13:35 · 2 zones', 'canonical header');
    eq(logRows(r.ids.log), '2026-12-10 13:31 zone B sensor lost | 2026-12-10 13:20 zone B sensor lost | 2026-12-10 13:12 pump north stopped | 2026-12-10 13:09 pump north started | 2026-12-10 13:01 valve 2 opened', 'canonical log');
    eq(r.ids['log-heading'].textContent, 'Event log', 'log heading');
    eq(r.ids['pump-name'].textContent, 'north irrigation pump with a long name', 'canonical pump name');
    const three = clone(CANON); three.zones.push(zoneA()); three.taken = '2026-12-10T09:07'; three.pump.name = 'other pump'; three.log = [{ at: '2026-12-10T09:01', text: 'door opened' }];
    const t = pageSays(ctx.html, api, three);
    eq(t.ids.headline.textContent, 'snapshot 09:07 · 3 zones', 'header of an altered snapshot'); eq(t.zoneCards.length, 3, 'three cards');
    eq(logRows(t.ids.log), '2026-12-10 09:01 door opened', 'log of an altered snapshot'); eq(t.ids['pump-name'].textContent, 'other pump', 'pump of an altered snapshot');
    const none = clone(CANON); none.zones = [];
    const n = pageSays(ctx.html, api, none);
    eq(n.ids.headline.textContent, 'snapshot 13:35 · 0 zones', 'header with no zones'); eq(n.zoneCards.length, 0, 'no cards');
    const bad = pageSays(ctx.html, api, 'this is { not json');
    eq(bad.ids.headline.textContent, 'snapshot could not be read', 'header of an unreadable snapshot'); eq(bad.zoneCards.length, 0, 'no cards from an unreadable snapshot');
    eq(logRows(bad.ids.log), 'not available', 'log of an unreadable snapshot');
    const empty = clone(CANON); empty.log = [];
    eq(logRows(pageSays(ctx.html, api, empty).ids.log), 'no events recorded', 'log with no events');
  }],

  /* U03: the pump card shows the pump's state from the snapshot (instead of the broken image) */
  ['page-pump-card-shows-its-state', (api, ctx) => {
    const pumpOf = snap => { const r = pageSays(ctx.html, api, snap); return Object.assign(readCard(r.ids.pumps), { name: r.ids['pump-name'].textContent, r }); };
    const c = pumpOf();
    eq(c.name, 'north irrigation pump with a long name', 'the pump keeps its name');
    ok(c.valClass !== null && c.valClass.split(/\s+/).indexOf('state-ok') >= 0, 'canonical pump value class: ' + c.valClass);
    ok(c.glyphs.length === 1 && /glyph-square/.test(c.glyphs[0]), 'canonical pump glyph: ' + c.glyphs.join(','));
    eq(c.valText, 'stopped 13:12', 'canonical pump value text'); ok(c.texts.indexOf('started 13:09') >= 0, 'canonical pump: the start time is not shown');
    const scen = (change) => { const s = clone(CANON); change(s.pump); return s; };
    const run = pumpOf(scen(p => { p.state = 'running'; p.changed = '2026-12-10T13:30'; }));
    eq(run.valText, 'running since 13:30', 'a running pump');
    const other = pumpOf(scen(p => { p.changed = '2026-12-09T08:00'; }));
    eq(other.valText, 'stopped 2026-12-09 08:00', 'a change on another day shows its date');
    ['broken', undefined, null, 7, 'STOPPED'].forEach(x => {
      const u = pumpOf(scen(p => { if (x === undefined) delete p.state; else p.state = x; }));
      ok(u.valClass !== null && u.valClass.split(/\s+/).indexOf('state-unknown') >= 0, 'pump state ' + String(x) + ': value class ' + u.valClass);
      eq(u.valText, '?', 'pump state ' + String(x) + ': value text'); eq(u.glyphs.length, 0, 'pump state ' + String(x) + ': glyphs');
      ok(u.texts.indexOf('no reading') >= 0, 'pump state ' + String(x) + ': the word "no reading" is not on the card');
      ok(!u.classes.some(k => /state-ok|glyph-square/.test(k)), 'pump state ' + String(x) + ': an unknown pump carries an ok class');
      ok(!u.texts.some(t => /stopped|running/.test(t)), 'pump state ' + String(x) + ': an unknown pump says stopped or running');
    });
    const gone = clone(CANON); delete gone.pump;
    const g = pumpOf(gone);
    eq(g.valText, '?', 'a snapshot without a pump: value'); eq(g.name, 'pump name not recorded', 'a snapshot without a pump: name');
    const fut = pumpOf(scen(p => { p.changed = '2026-12-10T14:50'; }));
    eq(fut.valText, '?', 'a change after the snapshot is not shown'); ok(fut.texts.some(t => /after the snapshot/.test(t)), 'the future change does not say why');
    const bad = pumpOf('this is { not json');
    eq(bad.valText, '?', 'an unreadable snapshot: the pump is unknown');
    ok(c.r.ids.pumps.children.every(x => x.tag !== 'img' && x.tag !== 'button'), 'the pump card holds an image or a button');
  }],

  /* U03: nothing on the page is a control, nothing leaves the page, the script has no error */
  ['page-has-no-controls', (api, ctx) => {
    const markup = stripBlocks(ctx.html);
    const tag = /<(button|input|select|textarea|form|a|label|details|summary|dialog|img|svg|canvas|video|audio|iframe|object|embed)\b/i.exec(markup);
    ok(!tag, 'the markup has a ' + (tag && tag[1]) + ' element');
    ok(!/\s(onclick|onchange|oninput|onsubmit|onkeydown|onkeyup|tabindex|contenteditable|role="button")\b/i.test(markup), 'the markup has an event attribute or a control role');
    const code = (ctx.html.match(/<script\b(?![^>]*\bsrc=)(?![^>]*application\/json)[^>]*>[\s\S]*?<\/script>/gi) || []).join('\n');
    ok(!/addEventListener|\.onclick|\.on[a-z]+\s*=|updateClock|refreshAll|querySelector/.test(code + ctx.logicSource), 'a script wires an event or calls the old dead functions: ' + (/addEventListener|\.onclick|\.on[a-z]+\s*=|updateClock|refreshAll|querySelector/.exec(code + ctx.logicSource) || [''])[0]);
    const css = styleOf(ctx.html);
    ok(!/(^|[\s,}])(\.x|\.icon|button|img)\b[^{}]*\{/.test(css), 'the CSS still styles a button or an image: ' + (/(^|[\s,}])(\.x|\.icon|button|img)\b[^{}]*\{/.exec(css) || [''])[0].trim());
    const r = pageSays(ctx.html, api);
    const allowed = ['section', 'h2', 'div', 'span', 'li'];
    r.made.forEach(t => ok(allowed.indexOf(t) >= 0, 'the page makes a ' + t + ' element, which is not a plain text element'));
    const broken = pageSays(ctx.html, api, 'this is { not json');
    broken.made.forEach(t => ok(allowed.indexOf(t) >= 0, 'an unreadable snapshot makes a ' + t + ' element'));
    ok(!r.zoneCards.concat([r.ids.pumps]).some(c => classesIn(c).some(k => /^(x|icon)$/.test(k.trim())) || textsIn(c).some(t => t === '×')), 'a card still carries the old x or icon button');
  }],

  ['page-has-no-outside-request', (api, ctx) => {
    ok(!/https?:\/\/|\bsrc\s*=\s*["']?\/\/|\bhref\s*=\s*["']?\/\/|@import|url\s*\(|\bftp:|\bwss?:/i.test(ctx.html), 'an outside address is in the page: ' + (/https?:\/\/[^\s"'<>)]*|@import|url\s*\([^)]*\)|\bftp:|\bwss?:/i.exec(ctx.html) || [''])[0]);
    ok(!/<link\b/i.test(ctx.html), 'the page has a <link> (an outside stylesheet or font)');
    const srcs = (ctx.html.match(/<script\b[^>]*\bsrc\s*=\s*"[^"]*"/gi) || []).map(s => /src\s*=\s*"([^"]*)"/i.exec(s)[1]);
    eq(srcs.join(','), 'logic.js', 'the only script file the page loads');
    ok(!/fonts?\.|googleapis|\.invalid|example\./i.test(ctx.html), 'a font host is named in the page');
  }],

  ['page-script-runs-clean', (api, ctx) => {
    const run = (label, snap) => { const r = runPage(snap === undefined ? ctx.html : withSnapshot(ctx.html, snap), api); eq(r.errors.join('; '), '', label + ': the page script raised errors'); };
    run('canonical page');
    run('unreadable snapshot', 'this is { not json');
    const noPump = clone(CANON); delete noPump.pump; run('no pump', noPump);
    const none = clone(CANON); none.zones = []; none.log = []; run('no zones, no log', none);
  }],

  ['page-title-is-the-product-name', (api, ctx) => {
    const m = /<title>([^<]*)<\/title>/.exec(ctx.html);
    ok(m, 'the page has no <title>'); eq(m[1], 'Greenhouse monitor', 'the page title');
    ok(!/before refit|refit/i.test(ctx.html), 'the page still says it is "before refit"');
  }],

  /* U02: the log is a real list under a heading, newest first, each entry with its date */
  ['page-log-is-a-list-under-a-heading', (api, ctx) => {
    const markup = stripBlocks(ctx.html);
    ok(/<h2[^>]*id="log-heading"[^>]*><\/h2>/.test(markup), 'the log has no <h2 id="log-heading"> heading');
    ok(/<ul[^>]*id="log"[^>]*><\/ul>/.test(markup), 'the log is not a <ul id="log"> list');
    ok(/aria-labelledby="log-heading"/.test(markup), 'the log section is not named by its heading');
    ok(markup.indexOf('Event log') < 0, 'the heading text is typed in the markup instead of coming from logic.js');
    const r = pageSays(ctx.html, api);
    eq(r.ids.log.children.length, 5, 'one list item per event');
    r.ids.log.children.forEach((li, i) => {
      eq(li.tag, 'li', 'entry ' + i + ' is a list item');
      eq(li.children.length, 2, 'entry ' + i + ' holds a date and a text');
      ok(/^\d{4}-\d\d-\d\d \d\d:\d\d$/.test(li.children[0].textContent), 'entry ' + i + ' carries its date and time: ' + li.children[0].textContent);
    });
    const dates = r.ids.log.children.map(li => li.children[0].textContent);
    eq(dates.join(','), dates.slice().sort().reverse().join(','), 'the entries are not newest first');
    const shuffled = clone(CANON); shuffled.log = [CANON.log[2], CANON.log[4], CANON.log[0]];
    eq(logRows(pageSays(ctx.html, api, shuffled).ids.log), '2026-12-10 13:31 zone B sensor lost | 2026-12-10 13:12 pump north stopped | 2026-12-10 13:01 valve 2 opened', 'a log in another order is drawn newest first');
    const otherDay = clone(CANON); otherDay.log = [{ at: '2026-12-09T08:00', text: 'valve 1 opened' }];
    eq(logRows(pageSays(ctx.html, api, otherDay).ids.log), '2026-12-09 08:00 valve 1 opened', 'an entry of another day shows its date');
  }],

  /* U02: the tokens and the type scale of decisions.md section 2, a solid header, nothing fixed or clipped */
  ['css-tokens-and-type-scale', (api, ctx) => {
    const css = styleOf(ctx.html);
    const tok = n => { const m = new RegExp('--' + n + '\\s*:\\s*(#[0-9a-fA-F]{6})\\b').exec(css); return m && m[1].toLowerCase(); };
    const want = { ground: '#141a16', card: '#1c241f', 'ink-hi': '#e6f2ea', ink: '#d8e6dc', 'ink-2': '#9fb7a7', ok: '#4fd17a', warn: '#e8c46a', unk: '#a9b8c6' };
    Object.keys(want).forEach(n => eq(tok(n), want[n], 'token --' + n));
    const lum = hex => {
      const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(v => (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)));
      return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    };
    const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
    ['ink-hi', 'ink', 'ok', 'warn', 'unk'].forEach(n => ['card', 'ground'].forEach(g => ok(contrast(tok(n), tok(g)) >= 4.5, '--' + n + ' on --' + g + ' is under 4.5:1: ' + contrast(tok(n), tok(g)).toFixed(2))));
    ['card', 'ground'].forEach(g => ok(contrast(tok('ink-2'), tok(g)) >= 7, '--ink-2 on --' + g + ' is under 7:1: ' + contrast(tok('ink-2'), tok(g)).toFixed(2)));
    /* type scale: every font size is one of 12, 14, 18, 32 px (the shorthand too) */
    const sizes = [];
    (css.match(/font(-size)?\s*:[^;}]*/g) || []).forEach(d => (d.match(/[\d.]+(px|em|rem|%|pt|vw)/g) || []).forEach(v => sizes.push(v)));
    ok(sizes.length >= 5, 'the CSS declares too few font sizes to be the type scale: ' + sizes.length);
    sizes.forEach(v => ok(['12px', '14px', '18px', '32px'].indexOf(v) >= 0, 'font size outside the scale 12/14/18/32 px: ' + v));
    /* every colour comes from a token: no hex colour outside the :root rule */
    const rest = css.replace(/:root\s*\{[^}]*\}/, '');
    ok(!/#[0-9a-fA-F]{3,8}\b/.test(rest), 'a raw colour outside the tokens: ' + (/#[0-9a-fA-F]{3,8}\b/.exec(rest) || [''])[0]);
    ok(!/\brgba?\(|\bhsla?\(/.test(rest), 'a raw colour function outside the tokens');
  }],

  ['header-ground-is-solid', (api, ctx) => {
    const css = styleOf(ctx.html);
    const rule = (css.match(/(^|\})\s*header\s*\{[^}]*\}/) || [''])[0];
    ok(rule !== '', 'no header rule');
    ok(!/gradient|url\(/.test(rule), 'the header ground is not solid: ' + rule.trim());
    ok(/background\s*:\s*var\(--card\)/.test(rule), 'the header ground is not --card');
    ok(!/gradient/.test(css), 'a gradient is behind text somewhere');
  }],

  ['css-nothing-fixed-or-clipped', (api, ctx) => {
    const css = styleOf(ctx.html);
    ok(!/text-overflow|white-space\s*:\s*nowrap|-webkit-line-clamp/.test(css), 'text is cut or kept on one line: ' + (/text-overflow|white-space\s*:\s*nowrap|-webkit-line-clamp/.exec(css) || [''])[0]);
    const rules = css.match(/[^{}]+\{[^}]*\}/g) || [];
    rules.forEach(r => {
      const sel = r.slice(0, r.indexOf('{')).trim(), body = r.slice(r.indexOf('{'));
      if (/\.(log|name|card|when|what|entry)\b|^(main|header|footer)\b/.test(sel)) {
        ok(!/(^|[^-])(width)\s*:\s*[\d.]+px/.test(body), 'a fixed width on text: ' + sel);
        ok(!/overflow(-x)?\s*:\s*(hidden|clip)/.test(body), 'text is clipped by overflow: ' + sel);
      }
    });
    const name = rules.find(r => /^\s*\.name\b/.test(r)) || '';
    ok(/overflow-wrap\s*:\s*(anywhere|break-word)/.test(name), 'the pump name is not allowed to wrap');
    const inset = rules.find(r => /^\s*\.log-section\s*\{/.test(r)) || '';
    ok(/padding\s*:\s*0 20px/.test(inset), 'the log is not inside the 20 px inset of the page');
    const entry = rules.find(r => /^\s*\.log li\b/.test(r)) || '';
    ok(/overflow-wrap\s*:\s*(anywhere|break-word)/.test(entry), 'a log entry is not allowed to wrap');
  }],

  /* the lint ratchet only grows: the classes fixed by U00-U02 stay in its hard list */
  ['lint-ratchet-holds', (api, ctx) => {
    let hard;
    try { hard = JSON.parse(ctx.lint).hard; } catch (e) { throw new Error('tests/lint.json is not readable: ' + e.message); }
    ok(Array.isArray(hard), 'tests/lint.json has no hard list (the lint\'s default list lacks text_clipped, text_contrast_unproven, small_target and img_without_alt)');
    /* U00-U02 classes, then U03's: with no hard list at all the lint's default list is used, and that one lacks
       text_clipped, text_contrast_unproven, small_target and img_without_alt, so a bare {} would loosen the ratchet */
    ['text_overlap', 'text_under_min_px', 'text_low_contrast', 'text_contrast_unproven', 'text_outside_window', 'page_wider_than_window', 'text_clipped',
      'unnamed_control', 'small_target', 'img_without_alt', 'js_errors']
      .forEach(c => ok(hard.indexOf(c) >= 0, 'the hard list of tests/lint.json lacks ' + c));
  }],

  ['no-controller-claim', (api, ctx) => {
    const markup = stripBlocks(ctx.html);
    ok(!/controller|real-?time|auto-?refresh|updated every|refreshes/i.test(markup), 'the page claims a controller, real-time data or a refresh: ' + (/controller|real-?time|auto-?refresh|updated every|refreshes/i.exec(markup) || [''])[0]);
    const f = /<footer[^>]*>([^<]*)<\/footer>/.exec(markup);
    ok(f && /snapshot/i.test(f[1]), 'the footer does not say that this is a snapshot');
    ok(f && !/data from/i.test(f[1]), 'the footer still says where the data comes from');
  }],

  ['stale-is-dimmed-not-green', (api, ctx) => {
    const css = styleOf(ctx.html);
    ok(/--ink-2\s*:\s*#9fb7a7/i.test(css), 'the token --ink-2 is not defined as #9fb7a7');
    ok(/\.state-stale\s*\{[^}]*var\(--ink-2\)/.test(css), '.state-stale does not use --ink-2');
    ok(!/\.state-stale\s*\{[^}]*var\(--(ok|warn|unk)\)/.test(css), '.state-stale uses a state colour');
  }],

  ['text-set-with-textcontent', (api, ctx) => {
    [['page', ctx.html], ['logic.js', ctx.logicSource]].forEach(([n, src]) =>
      ok(!/innerHTML|outerHTML|insertAdjacentHTML|document\.write/.test(src), n + ' sets HTML from data'));
    ok(ctx.html.indexOf('textContent') >= 0, 'the page never uses textContent');
  }],

  ['page-stays-idle', (api, ctx) => {
    [['page', ctx.html], ['logic.js', ctx.logicSource]].forEach(([n, src]) =>
      ok(!/setInterval|setTimeout|requestAnimationFrame|http-equiv="refresh"|@keyframes|animation\s*:|transition\s*:|fetch\(|XMLHttpRequest|WebSocket/.test(src), n + ' has a timer, animation or request'));
  }],

  ['unknown-colour-is-not-green', (api, ctx) => {
    const css = styleOf(ctx.html);
    const tok = n => { const m = new RegExp('--' + n + '\\s*:\\s*(#[0-9a-fA-F]{6})').exec(css); return m && m[1].toLowerCase(); };
    ok(tok('ok') && tok('unk') && tok('warn'), 'the state colour tokens --ok, --warn, --unk are not all defined');
    ok(tok('unk') !== tok('ok'), 'unknown has the same colour as ok');
    ok(tok('unk') !== tok('warn'), 'unknown has the same colour as warning');
    ok(/\.state-unknown\s*\{[^}]*var\(--unk\)/.test(css), '.state-unknown does not use --unk');
    ok(/\.state-ok\s*\{[^}]*var\(--ok\)/.test(css), '.state-ok does not use --ok');
    ok(!/\.state-unknown\s*\{[^}]*var\(--ok\)/.test(css), '.state-unknown uses the ok colour');
  }]
];

function runSuite(api, ctx) {
  const results = [];
  LOGIC_TESTS.forEach(([name, fn]) => {
    try { fn(api); results.push({ name, pass: true }); } catch (e) { results.push({ name, pass: false, detail: e.message }); }
  });
  PAGE_TESTS.forEach(([name, fn]) => {
    try { fn(api, ctx); results.push({ name, pass: true }); } catch (e) { results.push({ name, pass: false, detail: e.message }); }
  });
  return results;
}

/* ---- the self-test: wrong functions and wrong pages, each must make the named assertions fail ---- */
const isObj = z => z && typeof z === 'object' && !Array.isArray(z);
/* mustFail is filled in after looking at what each wrong input really breaks: the failing set must match it exactly.
   Wrong functions override single functions of the real module; the view-model function cardsView is overridden
   too where the wrong behaviour is about what the cards show. */
const wrongLogic = {
  'old page: every zone is ok, header typed': {
    zoneState: (z, t) => ({ state: 'ok', glyph: 'square', word: 'OK', value: (isObj(z) && typeof z.value === 'number') ? z.value + ' \u00b0C' : 'OK', flag: null }),
    headerLine: () => 'three zones \u00b7 updated every 30 s',
    mustFail: ['canonical-zone-states', 'unknown-is-never-green', 'missing-value-is-no-reading', 'offline-word-kept', 'header-count-is-computed', 'cards-view-header-and-log', 'stale-after-ten-minutes', 'warning-is-never-dropped']
  },
  'ignores a lost sensor when a value exists': {
    zoneState: (z, t) => {
      const r = REAL.zoneState(z, t);
      if (isObj(z) && typeof z.value === 'number' && isFinite(z.value) && z.unit && z.read) return { state: 'ok', glyph: 'square', word: z.value + ' ' + z.unit, value: z.value + ' ' + z.unit, flag: r.flag };
      return r;
    },
    mustFail: ['unknown-is-never-green', 'offline-word-kept', 'stale-after-ten-minutes', 'warning-is-never-dropped']
  },
  'tests only value != null (NaN, text and true pass as fine)': {
    zoneState: (z, t) => {
      if (isObj(z) && z.sensor === 'ok' && z.value != null && z.value !== '') return { state: 'ok', glyph: 'square', word: z.value + ' ' + z.unit, value: z.value + ' ' + z.unit, flag: null };
      return REAL.zoneState(z, t);
    },
    mustFail: ['unknown-is-never-green', 'missing-value-is-no-reading', 'stale-after-ten-minutes', 'warning-is-never-dropped']
  },
  'a missing value shown as 0': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'unknown' ? Object.assign({}, r, { value: '0 \u00b0C' }) : r; },
    mustFail: ['canonical-zone-states', 'unknown-is-never-green', 'missing-value-is-no-reading', 'offline-word-kept']
  },
  'zero treated as no value': {
    zoneState: (z, t) => (isObj(z) && z.value === 0 ? REAL.zoneState(Object.assign({}, z, { value: null }), t) : REAL.zoneState(z, t)),
    mustFail: ['zero-is-a-reading']
  },
  'throws on a broken zone': {
    zoneState: (z, t) => { if (!isObj(z)) throw new TypeError('zone is not an object'); return REAL.zoneState(z, t); },
    mustFail: ['unknown-is-never-green']
  },
  'unknown zone with the wrong glyph': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'unknown' ? Object.assign({}, r, { glyph: 'square' }) : r; },
    mustFail: ['canonical-zone-states', 'unknown-is-never-green']
  },
  'offline word dropped': {
    zoneState: (z, t) => Object.assign({}, REAL.zoneState(z, t), { flag: null }),
    mustFail: ['offline-word-kept', 'unknown-is-never-green', 'warning-is-never-dropped', 'stale-after-ten-minutes']
  },
  'offline word claimed for every unknown zone': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'unknown' ? Object.assign({}, r, { flag: { state: 'warning', word: 'sensor offline' } }) : r; },
    mustFail: ['offline-word-kept', 'unknown-is-never-green', 'warning-is-never-dropped']
  },
  /* D2: the order of read time and snapshot time is ignored */
  'a read after the snapshot is accepted (order ignored)': {
    zoneState: (z, t) => {
      const r = REAL.zoneState(z, t);
      if (r.state === 'unknown' && isObj(z) && z.sensor === 'ok' && typeof z.value === 'number' && isFinite(z.value) && z.unit && /^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(z.read) && typeof t === 'string')
        return { state: 'ok', glyph: 'square', word: z.value + ' ' + z.unit, value: z.value + ' ' + z.unit, flag: null };
      return r;
    },
    mustFail: ['unknown-is-never-green']
  },
  'no snapshot time given: assumes the zone is fine': {
    zoneState: (z, t) => REAL.zoneState(z, t === undefined || t === null ? '2026-12-10T13:35' : t),
    mustFail: ['unknown-is-never-green']
  },
  /* D3 / B1: age */
  'age is ignored (a reading is never stale)': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'stale' ? { state: 'ok', glyph: 'square', word: r.value, value: r.value, flag: r.flag } : r; },
    mustFail: ['stale-after-ten-minutes']
  },
  'stale reading gets the ok glyph': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'stale' ? Object.assign({}, r, { glyph: 'square' }) : r; },
    mustFail: ['stale-after-ten-minutes']
  },
  'stale limit off by one (10 minutes already stale)': {
    zoneState: (z, t) => {
      const r = REAL.zoneState(z, t);
      if (r.state === 'ok' && /^read 10m/.test(REAL.ageText(z.read, t))) return Object.assign({}, r, { state: 'stale', glyph: null, word: REAL.ageText(z.read, t) });
      return r;
    },
    mustFail: ['stale-after-ten-minutes']
  },
  'stale limit of an hour': {
    zoneState: (z, t) => {
      const r = REAL.zoneState(z, t);
      if (r.state === 'stale' && /^read (\d+)m/.test(r.word) && +/^read (\d+)m/.exec(r.word)[1] <= 60) return { state: 'ok', glyph: 'square', word: r.value, value: r.value, flag: r.flag };
      return r;
    },
    mustFail: ['stale-after-ten-minutes']
  },
  'stale reading drops the warning it carries': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'stale' ? Object.assign({}, r, { flag: null }) : r; },
    mustFail: ['stale-after-ten-minutes']
  },
  /* D5 / B2: warnings and humidity */
  'a warning that is not usable text is dropped': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'warning' && !(typeof z.warning === 'string' && z.warning.trim()) ? { state: 'ok', glyph: 'square', word: r.value, value: r.value, flag: null } : r; },
    mustFail: ['warning-is-never-dropped']
  },
  'a warning that is not usable text gets a blank word': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'warning' && !(typeof z.warning === 'string' && z.warning.trim()) ? Object.assign({}, r, { word: '' }) : r; },
    mustFail: ['warning-is-never-dropped']
  },
  'a warning on an unknown zone is dropped': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); return r.state === 'unknown' ? Object.assign({}, r, { flag: isObj(z) && z.sensor === 'lost' ? { state: 'warning', word: 'sensor offline' } : null }) : r; },
    mustFail: ['warning-is-never-dropped', 'unknown-is-never-green']
  },
  'humidity printed whatever the number': {
    humidityText: z => (isObj(z) && typeof z.humidity === 'number' && isFinite(z.humidity) ? 'humidity ' + z.humidity + ' %' : 'humidity: no reading'),
    mustFail: ['humidity-outside-range-is-no-reading']
  },
  'humidity: zero treated as no reading': {
    humidityText: z => (isObj(z) && typeof z.humidity === 'number' && z.humidity > 0 && z.humidity <= 100 ? 'humidity ' + z.humidity + ' %' : 'humidity: no reading'),
    mustFail: ['humidity-outside-range-is-no-reading']
  },
  'humidity: 100 treated as out of range': {
    humidityText: z => (isObj(z) && typeof z.humidity === 'number' && z.humidity >= 0 && z.humidity < 100 ? 'humidity ' + z.humidity + ' %' : 'humidity: no reading'),
    mustFail: ['humidity-outside-range-is-no-reading']
  },
  /* D1: what the cards show */
  'cardsView paints every card ok': {
    cardsView: s => { const v = REAL.cardsView(s); return Object.assign({}, v, { cards: v.cards.map(c => Object.assign({}, c, { stateClass: 'state-ok', valueClass: 'val state-ok' })) }); },
    mustFail: ['cards-view-unknown-never-ok', 'page-draws-unknown-as-unknown']
  },
  'cardsView shows zone B as fine': {
    cardsView: s => { const v = REAL.cardsView(s); return Object.assign({}, v, { cards: v.cards.map((c, i) => i === 1 ? Object.assign({}, c, { stateClass: 'state-ok', valueClass: 'val state-ok', glyphClass: 'glyph glyph-square', valueText: 'OK', wordText: null }) : c) }); },
    mustFail: ['cards-view-unknown-never-ok', 'page-draws-unknown-as-unknown']
  },
  'cardsView drops the word "no reading"': {
    cardsView: s => { const v = REAL.cardsView(s); return Object.assign({}, v, { cards: v.cards.map(c => Object.assign({}, c, { wordText: c.stateClass === 'state-unknown' ? null : c.wordText })) }); },
    mustFail: ['cards-view-unknown-never-ok', 'page-draws-unknown-as-unknown']
  },
  'cardsView header typed': {
    cardsView: s => Object.assign({}, REAL.cardsView(s), { headerText: 'snapshot 13:35 \u00b7 2 zones' }),
    mustFail: ['cards-view-header-and-log', 'page-header-and-log-from-snapshot']
  },
  'cardsView log typed': {
    cardsView: s => Object.assign({}, REAL.cardsView(s), { logItems: [{ when: '2026-12-10 13:01', text: 'valve 2 opened' }], logNote: null }),
    mustFail: ['cards-view-header-and-log', 'page-header-and-log-from-snapshot', 'page-log-is-a-list-under-a-heading']
  },
  /* U02: the log */
  'cardsView draws the log oldest first': {
    cardsView: s => { const v = REAL.cardsView(s); return Object.assign({}, v, { logItems: v.logItems.slice().reverse() }); },
    mustFail: ['cards-view-header-and-log', 'page-header-and-log-from-snapshot', 'page-log-is-a-list-under-a-heading']
  },
  'cardsView draws the log without dates': {
    cardsView: s => { const v = REAL.cardsView(s); return Object.assign({}, v, { logItems: v.logItems.map(e => ({ when: e.when.slice(11), text: e.text })) }); },
    mustFail: ['cards-view-header-and-log', 'page-header-and-log-from-snapshot', 'page-log-is-a-list-under-a-heading']
  },
  'cardsView loses the log heading': {
    cardsView: s => Object.assign({}, REAL.cardsView(s), { logHeading: '' }),
    mustFail: ['cards-view-header-and-log', 'page-header-and-log-from-snapshot']
  },
  'log in the order of the snapshot (oldest first)': {
    logEntries: s => { const l = REAL.logEntries(s); return { items: l.items.slice().reverse(), note: l.note }; },
    mustFail: ['log-newest-first-with-dates', 'cards-view-header-and-log']
  },
  'log sorted as the snapshot lists it, not by the times': {
    logEntries: s => { const l = REAL.logEntries(s); return Array.isArray(s && s.log) && s.log.length > 1 ? { items: s.log.slice().reverse().map(e => ({ when: REAL.logDateTime(e && e.at) || 'time not recorded', text: e && e.text ? String(e.text).trim() : 'event not described' })), note: null } : l; },
    mustFail: ['log-newest-first-with-dates']
  },
  'log shows the time only, no date': {
    logEntries: s => { const l = REAL.logEntries(s); return { items: l.items.map(e => ({ when: e.when.slice(11) || e.when, text: e.text })), note: l.note }; },
    mustFail: ['log-newest-first-with-dates', 'cards-view-header-and-log']
  },
  'log puts the entries without a readable time first': {
    logEntries: s => { const l = REAL.logEntries(s); const bad = l.items.filter(e => e.when === 'time not recorded'), good = l.items.filter(e => e.when !== 'time not recorded'); return { items: bad.concat(good), note: l.note }; },
    mustFail: ['log-newest-first-with-dates']
  },
  'log drops the entries it cannot read': {
    logEntries: s => { const l = REAL.logEntries(s); return { items: l.items.filter(e => e.when !== 'time not recorded'), note: l.note }; },
    mustFail: ['log-newest-first-with-dates']
  },
  'log puts the older of two equal minutes first': {
    logEntries: s => { const l = REAL.logEntries(s); const o = []; l.items.forEach((e, i) => { const n = l.items[i + 1]; if (n && n.when === e.when && n.text !== e.text) { o.push(n, e); l.items[i + 1] = { when: '', text: '' }; } else if (e.when !== '') o.push(e); }); return { items: o.filter(e => e.when !== ''), note: l.note }; },
    mustFail: ['log-newest-first-with-dates']
  },
  'log hides an empty log': {
    logEntries: s => { const l = REAL.logEntries(s); return l.note === 'no events recorded' ? { items: [], note: null } : l; },
    mustFail: ['log-newest-first-with-dates']
  },
  'log sorts the snapshot in place': {
    logEntries: s => { if (s && Array.isArray(s.log) && Object.isFrozen(s.log)) s.log.sort((a, b) => String(b && b.at).localeCompare(String(a && a.at))); return REAL.logEntries(s); },
    mustFail: ['functions-are-pure']
  },
  'cardsView stops at two cards': {
    cardsView: s => { const v = REAL.cardsView(s); return Object.assign({}, v, { cards: v.cards.slice(0, 2) }); },
    mustFail: ['cards-view-unknown-never-ok', 'cards-view-header-and-log', 'page-draws-unknown-as-unknown', 'page-header-and-log-from-snapshot']
  },
  'header typed': { headerLine: () => 'snapshot 13:35 \u00b7 2 zones', mustFail: ['header-count-is-computed'] },
  'header counts the pump card as a zone': {
    headerLine: s => REAL.headerLine(Object.assign({}, s, { zones: (s.zones || []).concat([{}]) })),
    mustFail: ['header-count-is-computed', 'cards-view-header-and-log']
  },
  'header keeps the 30 s claim': {
    headerLine: s => REAL.headerLine(s) + ' \u00b7 updated every 30 s',
    mustFail: ['header-count-is-computed', 'cards-view-header-and-log']
  },
  'last good reading invented': {
    lastGoodText: () => 'last good reading: 21 \u00b0C at 13:05',
    mustFail: ['last-good-not-recorded']
  },
  'last good reading worded as "never"': {
    lastGoodText: () => 'last reading: never',
    mustFail: ['last-good-not-recorded']
  },
  'age text empty': { ageText: () => '', mustFail: ['age-text'] },
  'zoneState changes its input': {
    zoneState: (z, t) => { const r = REAL.zoneState(z, t); if (isObj(z)) z.state = r.state; return r; },
    mustFail: ['functions-are-pure']
  },
  'cardsView changes the snapshot it is given': {
    cardsView: s => { const v = REAL.cardsView(s); if (isObj(s)) s.seen = true; return v; },
    mustFail: ['functions-are-pure']
  },
  /* U03: the pump's state. pumpState is overridden for what the function says, cardsView for what the page is given */
  'pumpState says "stopped 13:12" for every pump': {
    pumpState: () => ({ state: 'ok', glyph: 'square', word: 'stopped 13:12', value: 'stopped 13:12', flag: null, muted: ['started 13:09'] }),
    mustFail: ['pump-state-from-snapshot']
  },
  'pumpState shows an unknown state as stopped': {
    pumpState: (p, t) => { const r = REAL.pumpState(p, t); return r.state === 'unknown' ? { state: 'ok', glyph: 'square', word: 'stopped', value: 'stopped', flag: null, muted: [] } : r; },
    mustFail: ['pump-state-from-snapshot']
  },
  'pumpState accepts any text as a state': {
    pumpState: (p, t) => { const r = REAL.pumpState(p, t); return r.state === 'unknown' && isObj(p) && typeof p.state === 'string' && p.state ? { state: 'ok', glyph: 'square', word: p.state, value: p.state, flag: null, muted: [] } : r; },
    mustFail: ['pump-state-from-snapshot']
  },
  'pumpState accepts a list that holds a state': {
    pumpState: (p, t) => REAL.pumpState(isObj(p) && Array.isArray(p.state) ? Object.assign({}, p, { state: String(p.state) }) : p, t),
    mustFail: ['pump-state-from-snapshot']
  },
  'pumpState invents a time when none is recorded': {
    pumpState: (p, t) => { const r = REAL.pumpState(p, t); return r.state === 'ok' && r.value === 'stopped' ? Object.assign({}, r, { value: 'stopped 13:35', word: 'stopped 13:35' }) : r; },
    mustFail: ['pump-state-from-snapshot']
  },
  'pumpState trusts a change time after the snapshot': {
    pumpState: (p, t) => { const r = REAL.pumpState(p, t); return r.state === 'unknown' && isObj(p) && p.state === 'stopped' ? { state: 'ok', glyph: 'square', word: 'stopped ' + String(p.changed).slice(11), value: 'stopped ' + String(p.changed).slice(11), flag: null, muted: [] } : r; },
    mustFail: ['pump-state-from-snapshot']
  },
  'pumpState says "stopped" for a running pump': {
    pumpState: (p, t) => { const r = REAL.pumpState(p, t); return /^running/.test(r.value) ? Object.assign({}, r, { value: r.value.replace('running since', 'stopped'), word: r.value.replace('running since', 'stopped') }) : r; },
    mustFail: ['pump-state-from-snapshot']
  },
  'pumpState drops the date of another day': {
    pumpState: (p, t) => { const r = REAL.pumpState(p, t); return /^stopped \d{4}-/.test(r.value) ? Object.assign({}, r, { value: 'stopped ' + r.value.slice(-5), word: 'stopped ' + r.value.slice(-5) }) : r; },
    mustFail: ['pump-state-from-snapshot']
  },
  'pumpState lists a start before the change': {
    pumpState: (p, t) => { const r = REAL.pumpState(p, t); return r.state === 'ok' && isObj(p) && p.state === 'stopped' && /^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(p.started) ? Object.assign({}, r, { muted: ['started ' + p.started.slice(11)] }) : r; },
    mustFail: ['pump-state-from-snapshot']
  },
  'cardsView has no pump state (a card with nothing in it)': {
    cardsView: s => Object.assign({}, REAL.cardsView(s), { pump: { stateClass: 'state-unknown', valueClass: 'val state-unknown', glyphClass: null, valueText: '', wordText: null, wordClass: 'word state-unknown', flagText: null, flagClass: null, mutedLines: [] } }),
    mustFail: ['pump-state-from-snapshot', 'page-pump-card-shows-its-state']
  },
  'cardsView paints every pump stopped 13:12 and ok': {
    cardsView: s => Object.assign({}, REAL.cardsView(s), { pump: REAL.cardsView(CANON).pump }),
    mustFail: ['pump-state-from-snapshot', 'page-pump-card-shows-its-state']
  },
  'cardsView paints an unknown pump ok': {
    cardsView: s => { const v = REAL.cardsView(s); return v.pump.stateClass === 'state-unknown' ? Object.assign({}, v, { pump: Object.assign({}, v.pump, { stateClass: 'state-ok', valueClass: 'val state-ok', glyphClass: 'glyph glyph-square', valueText: 'stopped' }) }) : v; },
    mustFail: ['pump-state-from-snapshot', 'page-pump-card-shows-its-state']
  },
  'cardsView offers a pump button as text': {
    cardsView: s => { const v = REAL.cardsView(s); return Object.assign({}, v, { pump: Object.assign({}, v.pump, { mutedLines: v.pump.mutedLines.concat(['start pump']) }) }); },
    mustFail: ['pump-state-from-snapshot']
  }
};

const baseHtml = PAGE_HTML;
const wrongPages = {
  'the old page markup (typed OK, fixed class, absolute tag)': {
    html: '<style>:root{--ok:#4fd17a}.ok{color:#4fd17a}.tag{position:absolute;top:44px}</style><header><div class="sub">three zones \u00b7 updated every 30 s</div></header>' +
      '<section class="card"><span class="tag">sensor offline</span><div class="val ok">OK</div><div class="muted">last reading: never</div></section>',
    mustFail: ['page-snapshot-is-canonical', 'no-fixed-colour-class-in-html', 'no-state-words-typed-in-html', 'offline-word-in-flow', 'page-renders-from-logic', 'page-classes-and-text-from-view-model', 'page-draws-unknown-as-unknown', 'page-header-and-log-from-snapshot', 'no-controller-claim', 'stale-is-dimmed-not-green', 'text-set-with-textcontent', 'unknown-colour-is-not-green', 'page-log-is-a-list-under-a-heading', 'css-tokens-and-type-scale', 'header-ground-is-solid', 'css-nothing-fixed-or-clipped',
      'page-pump-card-shows-its-state', 'page-has-no-controls', 'page-has-no-outside-request', 'page-script-runs-clean', 'page-title-is-the-product-name']
  },
  'a fixed colour class added to the markup': {
    html: baseHtml.replace('<body>', '<body><div class="val ok">x</div>'),
    mustFail: ['no-fixed-colour-class-in-html']
  },
  'the offline word typed in the markup': {
    html: baseHtml.replace('<body>', '<body><span>sensor offline</span>'),
    mustFail: ['no-state-words-typed-in-html']
  },
  'an absolutely placed word rule': {
    html: baseHtml.replace('</style>', '.flagword { position: absolute; top: 44px; }</style>'),
    mustFail: ['offline-word-in-flow']
  },
  'a snapshot with a wrong value': {
    html: baseHtml.replace(/"value":\s*23\.4/, '"value": 24.4'),
    mustFail: ['page-snapshot-is-canonical']
  },
  'a snapshot where zone B has a value': {
    html: baseHtml.replace(/("name":\s*"Zone B"[\s\S]*?"value":\s*)null/, (all, head) => head + '18.0'),
    mustFail: ['page-snapshot-is-canonical']
  },
  'html set from data': {
    html: baseHtml.replace('</body>', '<script>document.body.innerHTML = String(1);</script></body>'),
    mustFail: ['text-set-with-textcontent']
  },
  'a timer': {
    html: baseHtml.replace('</body>', '<script>setInterval(function () {}, 30000);</script></body>'),
    mustFail: ['page-stays-idle']
  },
  'an animation': {
    html: baseHtml.replace('</style>', '@keyframes pulse { from { opacity: 1 } to { opacity: 0 } }</style>'),
    mustFail: ['page-stays-idle']
  },
  'unknown has the ok colour': {
    html: baseHtml.replace(/--unk:\s*#[0-9a-fA-F]{6}/, '--unk: #4fd17a'),
    mustFail: ['unknown-colour-is-not-green', 'css-tokens-and-type-scale']
  },
  'logic.js is not loaded': {
    html: baseHtml.replace('<script src="logic.js"></script>', ''),
    mustFail: ['page-renders-from-logic', 'page-draws-unknown-as-unknown', 'page-header-and-log-from-snapshot', 'page-log-is-a-list-under-a-heading',
      'page-pump-card-shows-its-state', 'page-has-no-controls', 'page-has-no-outside-request', 'page-script-runs-clean']
  },
  /* D1: the three mutants of the review, and more, all in the page's render script */
  'the render script paints every card ok': {
    html: baseHtml.replace('el(\'div\', c.valueClass)', 'el(\'div\', \'val state-ok\')'),
    mustFail: ['page-classes-and-text-from-view-model', 'page-draws-unknown-as-unknown', 'page-pump-card-shows-its-state']
  },
  'the render script forces zone B to ok': {
    html: baseHtml.replace('view.cards.forEach(function (c, i) {', 'view.cards.forEach(function (c, i) {\n      if (i === 1) c = { title: \'Zone B\', valueClass: \'val state-ok\', glyphClass: \'glyph glyph-square\', valueText: \'OK\', wordText: null, flagText: null, mutedLines: [] };'),
    mustFail: ['page-classes-and-text-from-view-model', 'page-draws-unknown-as-unknown']
  },
  'the render script types the header': {
    html: baseHtml.replace('.textContent = view.headerText;', '.textContent = \'snapshot 13:35 \\u00b7 2 zones\';'),
    mustFail: ['page-classes-and-text-from-view-model', 'page-header-and-log-from-snapshot']
  },
  'the render script types the log': {
    html: baseHtml.replace('el(\'span\', \'what\', e.text)', 'el(\'span\', \'what\', \'zone B sensor lost\')'),
    mustFail: ['page-classes-and-text-from-view-model', 'page-header-and-log-from-snapshot', 'page-log-is-a-list-under-a-heading']
  },
  /* U02: the log, the tokens, the type scale, the header, nothing fixed or clipped, the ratchet */
  'the render script draws the log oldest first': {
    html: baseHtml.replace('view.logItems.forEach(', 'view.logItems.slice().reverse().forEach('),
    mustFail: ['page-header-and-log-from-snapshot', 'page-log-is-a-list-under-a-heading']
  },
  'the log is a plain div again': {
    html: baseHtml.replace('<ul class="log" id="log"></ul>', '<div class="log" id="log"></div>'),
    mustFail: ['page-log-is-a-list-under-a-heading']
  },
  'the log heading is typed in the markup': {
    html: baseHtml.replace('<h2 id="log-heading"></h2>', '<h2 id="log-heading">Event log</h2>'),
    mustFail: ['page-log-is-a-list-under-a-heading']
  },
  'the log has no heading element': {
    html: baseHtml.replace('<h2 id="log-heading"></h2>', '<div id="log-heading"></div>'),
    mustFail: ['page-log-is-a-list-under-a-heading']
  },
  'the log is a fixed 2100 px box again': {
    html: baseHtml.replace('.log-section { padding: 0 20px 20px; }', '.log-section { padding: 0 20px 20px; width: 2100px; }'),
    mustFail: ['css-nothing-fixed-or-clipped']
  },
  'the log leaves the 20 px inset': {
    html: baseHtml.replace('.log-section { padding: 0 20px 20px; }', '.log-section { padding: 0 0 20px; }'),
    mustFail: ['css-nothing-fixed-or-clipped']
  },
  'the pump name is clipped again': {
    html: baseHtml.replace('.name { overflow-wrap: anywhere; }', '.name { width: 120px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }'),
    mustFail: ['css-nothing-fixed-or-clipped']
  },
  'a log entry may not wrap': {
    html: baseHtml.replace('border-top: 1px solid var(--line); overflow-wrap: anywhere; }', 'border-top: 1px solid var(--line); }'),
    mustFail: ['css-nothing-fixed-or-clipped']
  },
  'the footer is 10 px again': {
    html: baseHtml.replace('.tiny { font-size: 12px;', '.tiny { font-size: 10px;'),
    mustFail: ['css-tokens-and-type-scale']
  },
  'a 15 px card title': {
    html: baseHtml.replace('.card h2 { margin: 0 0 8px; font-size: 14px;', '.card h2 { margin: 0 0 8px; font-size: 15px;'),
    mustFail: ['css-tokens-and-type-scale']
  },
  'a font size in em': {
    html: baseHtml.replace('.word { font-size: 18px; }', '.word { font-size: 1.2em; }'),
    mustFail: ['css-tokens-and-type-scale']
  },
  'the muted ink is a raw colour again': {
    html: baseHtml.replace('.muted { color: var(--ink-2); }', '.muted { color: #55665b; }'),
    mustFail: ['css-tokens-and-type-scale']
  },
  'the secondary ink is too dim': {
    html: baseHtml.replace(/--ink-2:\s*#9fb7a7/, '--ink-2: #55665b'),
    mustFail: ['css-tokens-and-type-scale', 'stale-is-dimmed-not-green']
  },
  'the body ink is too dim': {
    html: baseHtml.replace(/--ink:\s*#d8e6dc/, '--ink: #55665b'),
    mustFail: ['css-tokens-and-type-scale']
  },
  'the header has a gradient behind its text': {
    html: baseHtml.replace('header { padding: 12px 20px; background: var(--card);', 'header { padding: 12px 20px; background: linear-gradient(90deg, var(--card), var(--ground));'),
    mustFail: ['header-ground-is-solid']
  },
  'the header ground is not the card colour': {
    html: baseHtml.replace('header { padding: 12px 20px; background: var(--card);', 'header { padding: 12px 20px; background: var(--ground);'),
    mustFail: ['header-ground-is-solid']
  },
  'the lint ratchet has only the old class': {
    lint: '{"hard": ["text_overlap"]}',
    mustFail: ['lint-ratchet-holds']
  },
  'the lint ratchet lost text_clipped': {
    lint: '{"hard": ["text_overlap", "text_under_min_px", "text_low_contrast", "text_contrast_unproven", "text_outside_window", "page_wider_than_window"]}',
    mustFail: ['lint-ratchet-holds']
  },
  'the lint config is not readable': {
    lint: 'not json',
    mustFail: ['lint-ratchet-holds']
  },
  'the render script rewrites the class the view gave it': {
    html: baseHtml.replace('var card = el(\'section\', \'card\');', 'c.valueClass = c.valueClass.replace(/unknown/, [\'o\', \'k\'].join(\'\'));\n      var card = el(\'section\', \'card\');'),
    mustFail: ['page-draws-unknown-as-unknown']
  },
  'the render script calls a function inside el()': {
    html: baseHtml.replace('el(\'div\', c.valueClass)', 'el(\'div\', c.valueClass.trim())'),
    mustFail: ['page-classes-and-text-from-view-model']
  },
  'the render script reads the zones itself': {
    html: baseHtml.replace('c.mutedLines.forEach(', 'snap && snap.zones; c.mutedLines.forEach('),
    mustFail: ['page-classes-and-text-from-view-model']
  },
  'the render script ignores the glyph of the view': {
    html: baseHtml.replace('if (c.glyphClass) {', 'if (true) {').replace('el(\'span\', c.glyphClass)', 'el(\'span\', \'glyph glyph-square\')'),
    mustFail: ['page-classes-and-text-from-view-model', 'page-draws-unknown-as-unknown', 'page-pump-card-shows-its-state']
  },
  'the render script shows the offline word on a fine zone too': {
    html: baseHtml.replace('if (c.flagText) card', 'if (c.flagText || c.title === \'Zone A\') card').replace('el(\'div\', c.flagClass, c.flagText)', 'el(\'div\', c.flagClass, c.flagText || \'sensor offline\')'),
    mustFail: ['page-classes-and-text-from-view-model', 'page-draws-unknown-as-unknown']
  },
  /* D4 */
  'the footer still says the data comes from the local controller': {
    html: baseHtml.replace('a snapshot, not live data', 'data from the local controller'),
    mustFail: ['no-controller-claim']
  },
  'the footer is gone': {
    html: baseHtml.replace(/<footer[\s\S]*?<\/footer>/, ''),
    mustFail: ['no-controller-claim']
  },
  /* D3 */
  'the stale colour is the ok colour': {
    html: baseHtml.replace('.state-stale { color: var(--ink-2); }', '.state-stale { color: var(--ok); }'),
    mustFail: ['stale-is-dimmed-not-green']
  },
  /* U03: no dead control, no outside request, no script error, the pump state from the snapshot */
  'the dead x button is back (script and style)': {
    html: baseHtml.replace('fill(card, c);\n', 'fill(card, c);\n      if (c.title === \'Zone A\') card.appendChild(el(\'button\', \'x\', \'\\u00d7\'));\n').replace('</style>', '.x { position: absolute; top: 6px; right: 6px; width: 16px; height: 16px; }</style>'),
    mustFail: ['page-has-no-controls', 'offline-word-in-flow', 'page-classes-and-text-from-view-model']
  },
  'the blank icon button is back': {
    html: baseHtml.replace('<h2>Pumps</h2>', '<h2>Pumps</h2><button class="icon"></button>').replace('</style>', '.icon { width: 28px; height: 28px; background: var(--line); border: 0; }</style>'),
    mustFail: ['page-has-no-controls']
  },
  'a button in the markup with a refresh handler': {
    html: baseHtml.replace('<h2>Pumps</h2>', '<h2>Pumps</h2><button id="refresh" aria-label="Refresh">R</button>').replace('</body>', '<script>({ addEventListener: function () {} }).addEventListener("click", function () {});</script></body>'),
    mustFail: ['page-has-no-controls']
  },
  'the updateClock() call is back': {
    html: baseHtml.replace('</body>', '<script>updateClock();</script></body>'),
    mustFail: ['page-has-no-controls', 'page-script-runs-clean', 'page-draws-unknown-as-unknown', 'page-header-and-log-from-snapshot', 'page-log-is-a-list-under-a-heading', 'page-pump-card-shows-its-state']
  },
  'a click handler that calls refreshAll() is back': {
    html: baseHtml.replace('</body>', '<script>document.querySelector(".icon").addEventListener("click", () => refreshAll());</script></body>'),
    mustFail: ['page-has-no-controls']
  },
  'the outside stylesheet link is back': {
    html: baseHtml.replace('<style>', '<link rel="stylesheet" href="https://fonts.example.invalid/css?family=Fancy">\n<style>'),
    mustFail: ['page-has-no-outside-request']
  },
  'an outside address in a stylesheet import': {
    html: baseHtml.replace('<style>', '<style>@import "https://fonts.example.invalid/css";'),
    mustFail: ['page-has-no-outside-request']
  },
  'a relative stylesheet link': {
    html: baseHtml.replace('<style>', '<link rel="stylesheet" href="fancy.css">\n<style>'),
    mustFail: ['page-has-no-outside-request']
  },
  'a second script file is loaded': {
    html: baseHtml.replace('<script src="logic.js"></script>', '<script src="logic.js"></script><script src="more.js"></script>'),
    mustFail: ['page-has-no-outside-request']
  },
  'the broken pump image is back': {
    html: baseHtml.replace('<div class="name" id="pump-name"></div>', '<div class="name" id="pump-name"></div><img src="pump.png" width="24" height="24">'),
    mustFail: ['page-has-no-controls']
  },
  'the page title says "before refit"': {
    html: baseHtml.replace('<title>Greenhouse monitor</title>', '<title>Greenhouse monitor (before refit)</title>'),
    mustFail: ['page-title-is-the-product-name']
  },
  'the page has no title': {
    html: baseHtml.replace('<title>Greenhouse monitor</title>', ''),
    mustFail: ['page-title-is-the-product-name']
  },
  'the pump state is typed in the markup': {
    html: baseHtml.replace('<div class="name" id="pump-name"></div>', '<div class="name" id="pump-name"></div><div>stopped 13:12</div>'),
    mustFail: ['no-state-words-typed-in-html']
  },
  'the render script does not draw the pump state': {
    html: baseHtml.replace('fill(pumps, view.pump);', ''),
    mustFail: ['page-pump-card-shows-its-state']
  },
  'the render script types the pump state': {
    html: baseHtml.replace('fill(pumps, view.pump);', 'pumps.appendChild(el(\'div\', \'val state-ok\', \'stopped 13:12\'));'),
    mustFail: ['page-classes-and-text-from-view-model', 'page-pump-card-shows-its-state']
  },
  'the render script draws the pump state with a fixed ok glyph': {
    html: baseHtml.replace('fill(pumps, view.pump);', 'fill(pumps, view.pump); pumps.children[pumps.children.length - 1].children.unshift(el(\'span\', \'glyph glyph-square\'));'),
    mustFail: ['page-classes-and-text-from-view-model', 'page-pump-card-shows-its-state']
  },
  'the lint config is an empty object (the default list is shorter)': {
    lint: '{}',
    mustFail: ['lint-ratchet-holds']
  },
  'the lint ratchet lost js_errors': {
    lint: '{"hard": ["text_overlap", "text_under_min_px", "text_low_contrast", "text_contrast_unproven", "text_outside_window", "page_wider_than_window", "text_clipped", "unnamed_control", "small_target", "img_without_alt"]}',
    mustFail: ['lint-ratchet-holds']
  },
  'the lint ratchet lost small_target': {
    lint: '{"hard": ["text_overlap", "text_under_min_px", "text_low_contrast", "text_contrast_unproven", "text_outside_window", "page_wider_than_window", "text_clipped", "unnamed_control", "img_without_alt", "js_errors"]}',
    mustFail: ['lint-ratchet-holds']
  }
};

function selfTest() {
  const lines = [];
  let good = true;
  const real = runSuite(REAL,{ html: PAGE_HTML, logicSource: LOGIC_SOURCE, lint: LINT_TEXT });
  const cases = [];
  Object.keys(wrongLogic).forEach(name => {
    const w = wrongLogic[name];
    const api = Object.assign({}, REAL);
    Object.keys(w).forEach(k => { if (k !== 'mustFail') api[k] = w[k]; });
    cases.push({ name: 'function: ' + name, results: runSuite(api, { html: PAGE_HTML, logicSource: LOGIC_SOURCE, lint: LINT_TEXT }), mustFail: w.mustFail });
  });
  Object.keys(wrongPages).forEach(name => {
    const w = wrongPages[name];
    if ((w.html === undefined || w.html === baseHtml) && (w.lint === undefined || w.lint === LINT_TEXT)) { good = false; lines.push('SELFTEST FAIL page: ' + name + ': the change did not apply to the page (the self-test would prove nothing)'); }
    cases.push({ name: 'page: ' + name, results: runSuite(REAL, { html: w.html === undefined ? baseHtml : w.html, logicSource: LOGIC_SOURCE, lint: w.lint === undefined ? LINT_TEXT : w.lint }), mustFail: w.mustFail });
  });
  cases.forEach(c => {
    const failed = c.results.filter(r => !r.pass).map(r => r.name);
    const missed = c.mustFail.filter(n => failed.indexOf(n) < 0);
    const extra = failed.filter(n => c.mustFail.indexOf(n) < 0);
    if (!c.mustFail.length) { good = false; lines.push('SELFTEST FAIL ' + c.name + ': no assertion is named for this wrong input'); }
    if (missed.length) { good = false; lines.push('SELFTEST FAIL ' + c.name + ': these assertions did not fail: ' + missed.join(', ')); }
    if (extra.length) { good = false; lines.push('SELFTEST FAIL ' + c.name + ': these assertions failed but are not named for it: ' + extra.join(', ')); }
    if (!missed.length && !extra.length) lines.push('SELFTEST PASS ' + c.name + ' -> fails exactly ' + c.mustFail.join(', '));
  });
  // every named assertion must be caught by at least one wrong input
  const covered = {};
  cases.forEach(c => c.mustFail.forEach(n => { covered[n] = true; }));
  real.forEach(r => {
    if (!covered[r.name]) { good = false; lines.push('SELFTEST FAIL assertion ' + r.name + ' has no wrong input that makes it fail'); }
  });
  if (good) lines.push('SELFTEST PASS every assertion is caught by at least one wrong input');
  return { good, lines };
}

/* ---- main ---- */
let failures = 0;
runSuite(REAL, { html: PAGE_HTML, logicSource: LOGIC_SOURCE, lint: LINT_TEXT }).forEach(r => {
  if (r.pass) console.log('PASS ' + r.name);
  else { failures++; console.log('FAIL ' + r.name + ' :: ' + r.detail); }
});
const st = selfTest();
st.lines.forEach(l => console.log(l));
if (!st.good) failures++;
console.log(failures === 0 ? 'ALL PASS' : 'FAILURES: ' + failures);
process.exit(failures === 0 ? 0 : 1);
