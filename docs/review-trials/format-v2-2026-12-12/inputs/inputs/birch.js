function summarize(input) {
  const state = input.health;
  const alarm = state === 'critical';
  return {state, alarm, acknowledged: alarm && input.ack, attention: alarm && !input.ack};
}
