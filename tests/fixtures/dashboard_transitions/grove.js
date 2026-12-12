class Monitor {
  constructor() { this.last = null; }
  update(event) {
    const now = Date.parse(event.snapshot), measured = Date.parse(event.measured);
    const valid = event.read === 'ok' && typeof event.value === 'number' && Number.isFinite(event.value)
      && Number.isFinite(measured) && measured <= now && ['healthy', 'critical'].includes(event.health);
    if (valid) this.last = { value: event.value, measured: event.measured, health: event.health };
    const age = this.last ? (now - Date.parse(this.last.measured)) / 1000 : null;
    const stale = age !== null && age >= 90;
    const state = this.last && this.last.health === 'critical' ? 'critical' : !valid ? 'unknown' : stale ? 'stale' : 'healthy';
    const attempt = valid ? (stale ? 'Stale reading' : 'Fresh reading') : event.read === 'never' ? 'No data' : event.read === 'failed' ? 'No reading' : 'Invalid reading';
    const value = this.last ? `${!valid || stale ? 'Last known: ' : ''}${this.last.value} units` : 'No value available';
    return { state, value, detail: `${attempt} · ${age === null ? 'No timestamp' : `${age} seconds before snapshot`}`, clear: valid && state === 'healthy' };
  }
}
