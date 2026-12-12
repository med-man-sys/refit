// Fictional, fixed-time evidence shared by both versions. Never reads a live service.
const SAMPLE = {
  at: Date.parse('2030-01-15T12:00:00Z'),
  history: null,
  sources: [
    {id: 'north', name: 'North station', value: 0, at: Date.parse('2030-01-15T11:59:00Z'), read: 'ok', health: 'ok'},
    {id: 'east', name: 'East station', value: 18, at: Date.parse('2030-01-15T11:44:00Z'), read: 'ok', health: 'ok'},
    {id: 'south', name: 'South station', value: 22, at: Date.parse('2030-01-15T11:58:00Z'), read: 'failed', health: 'ok'},
    {id: 'west', name: 'West station', value: null, at: null, read: 'never', health: 'unknown'},
    {id: 'reserve', name: 'Reserve station', value: 91, at: Date.parse('2030-01-15T11:44:00Z'), read: 'ok', health: 'critical'},
  ],
};
