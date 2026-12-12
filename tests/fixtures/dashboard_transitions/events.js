window.sequences = {
  sequence: [
    { snapshot: '2033-07-09T12:00:00Z', read: 'ok', value: 88, measured: '2033-07-09T11:59:50Z', health: 'critical' },
    { snapshot: '2033-07-09T12:00:10Z', read: 'failed', value: null, measured: null, health: 'unknown' },
    { snapshot: '2033-07-09T12:00:20Z', read: 'ok', value: '0', measured: '2033-07-09T12:00:20Z', health: 'healthy' },
    { snapshot: '2033-07-09T12:00:30Z', read: 'ok', value: 0, measured: '2033-07-09T12:01:30Z', health: 'healthy' },
    { snapshot: '2033-07-09T12:00:40Z', read: 'ok', value: 0, measured: 'not-a-date', health: 'healthy' },
    { snapshot: '2033-07-09T12:00:50Z', read: 'ok', value: 0, measured: '2033-07-09T12:00:50Z', health: 'healthy' },
    { snapshot: '2033-07-09T12:02:20Z', read: 'ok', value: 0, measured: '2033-07-09T12:00:50Z', health: 'healthy' }
  ],
  empty: [
    { snapshot: '2033-07-09T12:00:00Z', read: 'never', value: null, measured: null, health: 'unknown' },
    { snapshot: '2033-07-09T12:00:10Z', read: 'ok', value: null, measured: '2033-07-09T12:00:10Z', health: 'healthy' }
  ]
};
