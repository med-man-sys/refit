window.snapshots = {
  mixed: {
    at: '2032-06-08T12:00:00Z', history: null,
    sources: [
      { id: 'Aster', read: 'ok', health: 'healthy', values: [0], times: ['2032-06-08T11:48:00Z'] },
      { id: 'Moss', read: 'never', health: 'unknown', values: [], times: [] },
      { id: 'Fern', read: 'ok', health: 'healthy', values: [12, 18], times: ['2032-06-08T11:59:00Z', '2032-06-08T11:40:00Z'] },
      { id: 'Reed', read: 'failed', health: 'critical', values: [91], times: ['2032-06-08T11:58:00Z'] }
    ]
  },
  clear: {
    at: '2032-06-08T12:00:00Z', history: [],
    sources: [{ id: 'Aster', read: 'ok', health: 'healthy', values: [0], times: ['2032-06-08T11:48:00Z'] }]
  },
  empty: { at: '2032-06-08T12:00:00Z', history: [], sources: [] }
};
