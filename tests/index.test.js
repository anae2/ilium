// Basic test for Ilium structure
const { AgentManager } = require('../src/agents/agentManager');
const { ModuleRegistry } = require('../src/modules/moduleRegistry');
const { ConnectorManager } = require('../src/connectors/connectorManager');
const { SystemOptimizer } = require('../src/core/systemOptimizer');

describe('Ilium Core Components', () => {
  test('AgentManager can be instantiated', () => {
    const agentManager = new AgentManager();
    expect(agentManager).toBeDefined();
    expect(agentManager.agents).toBeInstanceOf(Map);
  });

  test('ModuleRegistry can be instantiated', () => {
    const moduleRegistry = new ModuleRegistry();
    expect(moduleRegistry).toBeDefined();
    expect(moduleRegistry.modules).toBeInstanceOf(Map);
  });

  test('ConnectorManager can be instantiated', () => {
    const connectorManager = new ConnectorManager();
    expect(connectorManager).toBeDefined();
    expect(connectorManager.connectors).toBeInstanceOf(Map);
  });

  test('SystemOptimizer can be instantiated', () => {
    const systemOptimizer = new SystemOptimizer();
    expect(systemOptimizer).toBeDefined();
    expect(systemOptimizer.metricsCollector).toBeDefined();
  });
});