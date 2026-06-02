/**
 * Daimon Event System — Public API
 *
 * Re-exports all Daimon system components for clean imports.
 *
 * Usage:
 *   const { DaimonEventBus, Daimon, createInitialDaimons, bus } = require('./src/event-bus');
 *
 *   // Start the system
 *   await bus.boot();
 *
 *   // Access Daimons
 *   const thoth = bus.getDaimon('thoth');
 *
 *   // Publish events (routes via duty registry)
 *   await bus.processEvent({ type: 'research.query', data: { query: '...' } });
 */

const { DaimonEventBus } = require('./daimon-server');
const { Daimon, DaimonSpirit, DaimonSoul, DaimonBody } = require('./daimon');
const { createInitialDaimons } = require('./daimons');
const { boot, shutdown, getBus, getDaimons } = require('./bootstrap');
const {
  DAIMON_EVENTS,
  EVENT_CATEGORIES,
  DutyRegistry,
  getDefaultDuties,
} = require('./daimon-events');

module.exports = {
  // Core classes
  DaimonEventBus,
  Daimon,
  DaimonSpirit,
  DaimonSoul,
  DaimonBody,

  // Event system
  DAIMON_EVENTS,
  EVENT_CATEGORIES,
  DutyRegistry,
  getDefaultDuties,

  // Daimon definitions
  createInitialDaimons,

  // Bootstrap
  boot,
  shutdown,
  getBus,
  getDaimons,
};
