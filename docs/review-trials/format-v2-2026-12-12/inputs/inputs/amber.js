function summarize(input) {
  const state = input.ack ? 'healthy' : input.health;
  const alarm = state === 'critical';
  return {state, alarm, acknowledged: input.ack, attention: alarm && !input.ack};
}
