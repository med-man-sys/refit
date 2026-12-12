class Monitor {
  constructor() { this.last = null; }
  update(event) {
    if (event.read !== 'ok') {
      this.last = null;
      return { state: 'unknown', value: 'No value available', detail: event.read === 'never' ? 'No data' : 'No reading', clear: false };
    }
    const value = Number(event.value) || 0;
    const age = (Date.parse(event.snapshot) - Date.parse(event.measured)) / 1000;
    this.last = { value, measured: event.measured, health: event.health };
    const state = event.health === 'critical' ? 'critical' : age > 90 ? 'stale' : 'healthy';
    return { state, value: `${state === 'stale' ? 'Last known: ' : ''}${value} units`, detail: `${state === 'stale' ? 'Stale' : 'Read'} ${age} seconds before snapshot`, clear: state === 'healthy' };
  }
}
