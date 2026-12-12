window.cases = {
  ringing: {health: 'critical', ack: false},
  acknowledged_fault: {health: 'critical', ack: true},
  recovered: {health: 'healthy', ack: true},
  unread_ack: {health: 'unknown', ack: true},
  unread: {health: 'unknown', ack: false},
  clear: {health: 'healthy', ack: false},
};
