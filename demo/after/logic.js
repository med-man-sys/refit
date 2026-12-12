/* Greenhouse monitor: the decisions (state, words, ages).
   Pure functions: no DOM, no clock, no timers, no input is changed.
   They run in the page (script tag, global GreenhouseLogic) and under node (module.exports). */
(function (root) {
  'use strict';

  var NO_READING = 'no reading';
  var OFFLINE_WORD = 'sensor offline';
  var FUTURE_READ_WORD = 'read time after the snapshot';
  var NO_DETAIL_WARNING = 'warning (no detail)';
  var LOG_HEADING = 'Event log';
  /* A reading older than this many minutes before the snapshot is stale (build ruling B1; the owner's to change). */
  var STALE_AFTER_MIN = 10;

  function isObject(x) { return x !== null && typeof x === 'object' && !Array.isArray(x); }
  function isNumber(x) { return typeof x === 'number' && isFinite(x); }
  function isText(x) { return typeof x === 'string' && x.trim() !== ''; }
  function pad(n) { return (n < 10 ? '0' : '') + n; }

  /* "2026-12-10T13:35" -> {date, hhmm, minutes} or null. No timezone, no Date.now(). */
  function parseStamp(s) {
    if (typeof s !== 'string') return null;
    var m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/.exec(s);
    if (!m) return null;
    var y = +m[1], mo = +m[2], d = +m[3], h = +m[4], mi = +m[5];
    if (h > 23 || mi > 59) return null;
    var ms = Date.UTC(y, mo - 1, d, h, mi);
    var back = new Date(ms);
    if (back.getUTCFullYear() !== y || back.getUTCMonth() !== mo - 1 || back.getUTCDate() !== d) return null;
    return { date: m[1] + '-' + m[2] + '-' + m[3], hhmm: m[4] + ':' + m[5], minutes: ms / 60000 };
  }

  /* "13:20" within the snapshot's day, "2026-12-09 13:20" on another day, null if not a time. */
  function timeText(stamp, takenStamp) {
    var t = parseStamp(stamp);
    if (!t) return null;
    var taken = parseStamp(takenStamp);
    if (taken && taken.date === t.date) return t.hhmm;
    return t.date + ' ' + t.hhmm;
  }

  function numberText(v, unit) { return String(v) + ' ' + unit; }

  /* The warning a zone carries: null when the field is absent (or undefined); the text when it is usable text;
     'warning (no detail)' when the field is there but is not usable text (build ruling B2: never dropped). */
  function warningWord(z) {
    if (!Object.prototype.hasOwnProperty.call(z, 'warning') || z.warning === undefined) return null;
    return isText(z.warning) ? z.warning.trim() : NO_DETAIL_WARNING;
  }

  /* One zone, at the snapshot time `taken` -> {state: ok|warning|stale|unknown, glyph, word, value, flag}.
     A zone is readable only with sensor === 'ok', a real number, a unit, a valid read time, a valid snapshot time
     and a read time that is not after the snapshot time. Anything else is unknown: nothing missing, lost,
     malformed or from the future can come out as ok. Without `taken` the order cannot be checked: unknown.
     A readable zone older than STALE_AFTER_MIN is stale (dimmed value, its age as the word, no glyph).
     flag is {state:'warning', word} for what the data says besides the state (sensor lost, read time after the
     snapshot, a warning on a zone that is unknown or stale), else null. */
  function zoneState(zone, taken) {
    var z = isObject(zone) ? zone : {};
    var read = parseStamp(z.read), snap = parseStamp(taken);
    var future = !!(read && snap && read.minutes > snap.minutes);
    var warn = warningWord(z);
    var readable = z.sensor === 'ok' && isNumber(z.value) && isText(z.unit) && read !== null && snap !== null && !future;
    if (!readable) {
      var words = [];
      if (z.sensor === 'lost') words.push(OFFLINE_WORD);
      if (future) words.push(FUTURE_READ_WORD);
      if (warn) words.push(warn);
      return { state: 'unknown', glyph: '?', word: NO_READING, value: '?', flag: words.length ? { state: 'warning', word: words.join(' · ') } : null };
    }
    var value = numberText(z.value, z.unit);
    if (snap.minutes - read.minutes > STALE_AFTER_MIN) {
      return { state: 'stale', glyph: null, word: ageText(z.read, taken), value: value, flag: warn ? { state: 'warning', word: warn } : null };
    }
    if (warn) {
      return { state: 'warning', glyph: 'triangle', word: warn, value: value, flag: null };
    }
    return { state: 'ok', glyph: 'square', word: value, value: value, flag: null };
  }

  function zoneName(zone) {
    return isObject(zone) && isText(zone.name) ? zone.name.trim() : 'unnamed zone';
  }

  function humidityText(zone) {
    var h = isObject(zone) ? zone.humidity : undefined;
    return isNumber(h) && h >= 0 && h <= 100 ? 'humidity ' + h + ' %' : 'humidity: ' + NO_READING;
  }

  /* "read 1m before the snapshot" */
  function ageText(read, taken) {
    var r = parseStamp(read), t = parseStamp(taken);
    if (!r || !t) return 'read time not recorded';
    var diff = t.minutes - r.minutes;
    if (diff < 0) return 'read time after the snapshot (not valid)';
    var span;
    if (diff < 60) span = diff + 'm';
    else if (diff < 1440) span = Math.floor(diff / 60) + 'h' + (diff % 60 ? ' ' + (diff % 60) + 'm' : '');
    else span = Math.floor(diff / 1440) + 'd';
    return 'read ' + span + ' before the snapshot';
  }

  /* "last good reading: not recorded" unless the zone carries {value, at} with a real number and time. */
  function lastGoodText(zone, taken) {
    var lg = isObject(zone) ? zone.last_good : undefined;
    var when = isObject(lg) ? timeText(lg.at, taken) : null;
    if (isObject(lg) && isNumber(lg.value) && isText(zone.unit) && when) {
      return 'last good reading: ' + numberText(lg.value, zone.unit) + ' at ' + when;
    }
    return 'last good reading: not recorded';
  }

  /* "snapshot 13:35 · 2 zones", computed from the snapshot. */
  function headerLine(snapshot) {
    var s = isObject(snapshot) ? snapshot : {};
    var t = parseStamp(s.taken);
    var when = t ? 'snapshot ' + t.hhmm : 'snapshot time unknown';
    var count;
    if (!Array.isArray(s.zones)) count = 'zones unknown';
    else count = s.zones.length + (s.zones.length === 1 ? ' zone' : ' zones');
    return when + ' · ' + count;
  }

  /* "2026-12-10 13:31": the log always carries the date (decisions.md section 4), null if not a time. */
  function logDateTime(stamp) {
    var t = parseStamp(stamp);
    return t ? t.date + ' ' + t.hhmm : null;
  }

  /* The event log as a list, newest first: {items: [{when, text}], note}. note is null when there are items, else
     the sentence that says why there are none. Entries with a time that cannot be read come last (they cannot be
     placed in time); entries with the same time keep the later position first (the log is appended in order).
     Nothing is invented: a missing time is 'time not recorded', a missing text 'event not described'. */
  function logEntries(snapshot) {
    var s = isObject(snapshot) ? snapshot : {};
    if (!Array.isArray(s.log)) return { items: [], note: 'not available' };
    if (s.log.length === 0) return { items: [], note: 'no events recorded' };
    var rows = s.log.map(function (e, i) {
      var t = isObject(e) ? parseStamp(e.at) : null;
      return {
        index: i,
        minutes: t ? t.minutes : null,
        when: t ? t.date + ' ' + t.hhmm : 'time not recorded',
        text: isObject(e) && isText(e.text) ? e.text.trim() : 'event not described'
      };
    });
    rows.sort(function (a, b) {
      if (a.minutes === null && b.minutes !== null) return 1;
      if (a.minutes !== null && b.minutes === null) return -1;
      if (a.minutes !== b.minutes && a.minutes !== null) return b.minutes - a.minutes;
      return b.index - a.index;
    });
    return { items: rows.map(function (r) { return { when: r.when, text: r.text }; }), note: null };
  }

  function pumpName(snapshot) {
    var p = isObject(snapshot) ? snapshot.pump : null;
    return isObject(p) && isText(p.name) ? p.name.trim() : 'pump name not recorded';
  }

  var PUMP_STATES = { stopped: 'stopped', running: 'running since' };

  /* The pump's last known state, in the state grammar -> {state: ok|unknown, glyph, word, value, flag, muted}.
     A pump is readable only with state 'stopped' or 'running' and, when it has a change time, a valid one that is not
     after the snapshot. Anything else is unknown ('?', 'no reading'): nothing missing or malformed comes out as ok.
     Value: 'stopped 13:12' / 'running since 13:12' (the time of the last change, the date when it is another day);
     with a valid state but no usable change time only 'stopped', and the muted line says 'time not recorded'.
     A stopped pump also says when it was last started, if that time is valid and not after the change. */
  function pumpState(pump, taken) {
    var p = isObject(pump) ? pump : {};
    var known = typeof p.state === 'string' && Object.prototype.hasOwnProperty.call(PUMP_STATES, p.state);
    var changed = parseStamp(p.changed), snap = parseStamp(taken);
    var future = !!(changed && snap && changed.minutes > snap.minutes);
    if (!known || future) {
      return { state: 'unknown', glyph: '?', word: NO_READING, value: '?',
               flag: future ? { state: 'warning', word: 'change time after the snapshot' } : null,
               muted: ['last known state: not recorded'] };
    }
    var when = timeText(p.changed, taken);
    var muted = [];
    if (!when) muted.push('time not recorded');
    var started = parseStamp(p.started);
    if (p.state === 'stopped' && started && changed && started.minutes <= changed.minutes) {
      muted.push('started ' + timeText(p.started, taken));
    }
    var value = when ? PUMP_STATES[p.state] + ' ' + when : p.state;
    return { state: 'ok', glyph: 'square', word: value, value: value, flag: null, muted: muted };
  }

  /* The fields of one state card (what the page draws), from a state {state, glyph, word, value, flag}. */
  function stateCard(s, muted) {
    var cls = 'state-' + s.state;
    return {
      stateClass: cls,
      valueClass: 'val ' + cls,
      glyphClass: s.glyph === '?' || !s.glyph ? null : 'glyph glyph-' + s.glyph,
      valueText: s.value,
      wordText: s.word !== s.value ? s.word : null,
      wordClass: 'word ' + cls,
      flagText: s.flag ? s.flag.word : null,
      flagClass: s.flag ? 'state-' + s.flag.state : null,
      mutedLines: muted
    };
  }

  /* Everything the page draws, decided here: the page only turns this into DOM (className and textContent from it).
     {headerText, logHeading, logItems: [{when, text}] (newest first), logNote, pumpName,
      pump: {stateClass, valueClass, glyphClass, valueText, wordText, wordClass, flagText, flagClass, mutedLines} (the
      pump's state, the same fields as a card without the title),
      cards: [{title, stateClass, valueClass, glyphClass, valueText, wordText, wordClass, flagText, flagClass,
      mutedLines}]}. A snapshot that is not an object gives a header that says so and no cards. */
  function cardsView(snapshot) {
    if (!isObject(snapshot)) {
      return { headerText: 'snapshot could not be read', logHeading: LOG_HEADING, logItems: [], logNote: 'not available', pumpName: pumpName(null), pump: stateCard(pumpState(null, null), pumpState(null, null).muted), cards: [] };
    }
    var log = logEntries(snapshot);
    var zones = Array.isArray(snapshot.zones) ? snapshot.zones : [];
    var cards = zones.map(function (zone) {
      var s = zoneState(zone, snapshot.taken);
      var muted;
      if (s.state === 'unknown') muted = [lastGoodText(zone, snapshot.taken)];
      else if (s.state === 'stale') muted = [humidityText(zone)];
      else muted = [humidityText(zone), ageText(isObject(zone) ? zone.read : undefined, snapshot.taken)];
      var card = stateCard(s, muted);
      card.title = zoneName(zone);
      return card;
    });
    var ps = pumpState(snapshot.pump, snapshot.taken);
    return {
      headerText: headerLine(snapshot),
      logHeading: LOG_HEADING,
      logItems: log.items,
      logNote: log.note,
      pumpName: pumpName(snapshot),
      pump: stateCard(ps, ps.muted),
      cards: cards
    };
  }

  var api = {
    STALE_AFTER_MIN: STALE_AFTER_MIN,
    cardsView: cardsView,
    zoneState: zoneState,
    zoneName: zoneName,
    humidityText: humidityText,
    ageText: ageText,
    lastGoodText: lastGoodText,
    headerLine: headerLine,
    logEntries: logEntries,
    logDateTime: logDateTime,
    LOG_HEADING: LOG_HEADING,
    pumpName: pumpName,
    pumpState: pumpState,
    timeText: timeText
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.GreenhouseLogic = api;
})(typeof self !== 'undefined' ? self : this);
