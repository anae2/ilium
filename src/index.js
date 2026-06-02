/**
 * Main entry point for Ilium application
 *
 * Boots the Daimon Event Bus and registers the five initial Daimons,
 * then starts the module registry for additional Ilium modules.
 */

const { boot: bootDaimons } = require('./src/event-bus/bootstrap');
const { ModuleRegistry } = require('./src/modules/moduleRegistry');

async function start() {
  console.log('═══════════════════════════════════════════════════');
  console.log('  Ilium — Starting Up');
  console.log('═══════════════════════════════════════════════════');

  // 1. Boot the Daimon system first (event bus + initial Daimons)
  const { bus, daimons } = await bootDaimons(3001, true);

  // 2. Initialize module registry (existing Ilium modules)
  const moduleRegistry = new ModuleRegistry();
  moduleRegistry.registerModulePath('./src/modules');

  // Register the Daimon Event Bus as a module so other modules can access it
  moduleRegistry.registerModule({
    id: 'daimon-event-bus',
    name: 'Daimon Event Bus',
    version: '1.0.0',
    description: 'Event bus with duty-based routing for Daimon agents',
    initialize: () => console.log('Daimon Event Bus module registered'),
    getInstance: () => bus,
  });

  // 3. Load remaining modules (non-blocking)
  moduleRegistry.loadModules().catch(err => {
    console.warn('Some modules failed to load (non-critical):', err.message);
  });

  console.log('═══════════════════════════════════════════════════');
  console.log('  Ilium Ready');
  console.log(`  Daimons:    ${bus.daimons.size} registered, ${[...bus.daimons.values()].filter(d => d.active).length} active`);
  console.log(`  Event Bus:  ws://localhost:3001`);
  console.log(`  HTTP API:   http://localhost:3001/health`);
  console.log('═══════════════════════════════════════════════════');

  // Handle shutdown gracefully
  process.on('SIGINT', async () => {
    console.log('\nShutting down Ilium...');
    const { shutdown } = require('./src/event-bus/bootstrap');
    await shutdown();
    process.exit(0);
  });

  process.on('uncaughtException', (error) => {
    console.error('Uncaught exception:', error);
    process.exit(1);
  });
}

start().catch(err => {
  console.error('Ilium failed to start:', err);
  process.exit(1);
});

module.exports = { start };
