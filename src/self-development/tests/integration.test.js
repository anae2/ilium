/**
 * Integration tests for the Self-Development Engine
 * Tests the interaction between analyzer, generator, validator, pruner, interaction-layer, workflow, and pinning
 */

const { analyzeTelemetry } = require('../analyzer.js');
const { generateSurfaceProposals } = require('../generator.js');
const { validateSDL } = require('../validator.js');
const { pruneUnusedSurfaces, calculateEngagementScore } = require('../pruner.js');
const { createInteractionLayer, showSurfaceToast } = require('../interaction-layer.js');
const { createSurfaceDevelopmentWorkflow } = require('../workflow.js');
const { createSurfacePinningManager } = require('../pinning.js');
const fs = require('fs');
const path = require('path');

// Mock DOM environment for browser-like functions
if (typeof window === 'undefined') {
  global.window = {
    document: {
      createElement: () => ({
        appendChild: () => {},
        removeChild: () => {},
        style: {},
        id: '',
        className: '',
        textContent: '',
        onclick: null
      }),
      querySelector: () => null,
      body: {
        appendChild: () => {},
        removeChild: () => {}
      }
    },
    navigator: {},
    location: { href: '' }
  };
}

console.log('=== Self-Development Engine Integration Tests ===\n');

/**
 * Test 1: Analyzer -> Generator -> Validator flow
 */
async function testAnalysisToGenerationFlow() {
  console.log('Test 1: Analyzer -> Generator -> Validator flow');
  
  try {
    // Mock telemetry data
    const telemetryData = {
      usagePatterns: [
        { feature: 'EntityCard', frequency: 45, duration: 120 },
        { feature: 'MetricGauge', frequency: 30, duration: 60 },
        { feature: 'SearchInput', frequency: 25, duration: 30 }
      ],
      unmetNeeds: [
        { need: 'Better visualization of entity relationships', frequency: 20 },
        { need: 'Customizable dashboard layouts', frequency: 18 }
      ],
      recommendations: [
        { suggestion: 'Create relationship visualization surface', priority: 'high' },
        { suggestion: 'Create dashboard layout editor', priority: 'medium' }
      ]
    };
    
    // Step 1: Analyze telemetry
    const analysisResults = analyzeTelemetry(telemetryData);
    console.log(`  Analysis complete. Patterns found: ${analysisResults.patterns.length}`);
    
    // Step 2: Generate surface proposals
    const context = {
      availableComponents: ['EntityCard', 'TimelineStrip', 'FactList', 'AgentStatusBadge', 'SearchInput', 'GraphMiniView', 'ConversationThread', 'MetricGauge']
    };
    
    const proposals = await generateSurfaceProposals(analysisResults, context);
    console.log(`  Generated ${proposals.length} surface proposals`);
    
    // Step 3: Validate each proposal
    const validationResults = [];
    for (const proposal of proposals) {
      const validation = validateSDL(proposal.sdl);
      validationResults.push({
        proposalId: proposal.sdl.metadata?.title || 'unknown',
        isValid: validation.valid,
        errors: validation.errors.length,
        warnings: validation.warnings.length
      });
      
      if (!validation.valid) {
        console.log(`  Validation failed for proposal "${proposal.sdl.metadata?.title}":`);
        validation.errors.forEach(error => console.log(`    - ${error}`));
      }
    }
    
    const validProposals = validationResults.filter(r => r.isValid).length;
    console.log(`  Valid proposals: ${validProposals}/${proposals.length}`);
    
    return { success: true, analysisResults, proposals, validationResults };
  } catch (error) {
    console.error(`  Test failed: ${error.message}`);
    return { success: false, error: error.message };
  }
}

/**
 * Test 2: Workflow and Pinning integration
 */
function testWorkflowAndPinning() {
  console.log('\nTest 2: Workflow and Pinning integration');
  
  try {
    // Create workflow and pinning manager
    const workflow = createSurfaceDevelopmentWorkflow({
      autoAcceptThreshold: 0.8,
      enableModifications: true,
      enablePinning: true
    });
    
    const pinningManager = createSurfacePinningManager({
      maxPinnedSurfaces: 5,
      pinExpiryDays: 30,
      requireJustification: true
    });
    
    // Create a mock surface proposal
    const mockSurface = {
      metadata: {
        title: 'Test Analytics Dashboard',
        description: 'A test dashboard for validation',
        tags: ['test', 'dashboard'],
        author: 'Test Suite',
        created: new Date().toISOString(),
        modified: new Date().toISOString(),
        version: '1.0'
      },
      components: [
        {
          id: 'test-metric-1',
          component: 'MetricGauge',
          props: {
            value: 75,
            options: {
              label: 'Test Metric',
              minValue: 0,
              maxValue: 100
            }
          }
        }
      ],
      layout: {
        type: 'flex',
        flex: {
          direction: 'column',
          alignItems: 'stretch'
        }
      },
      styles: {
        theme: 'light',
        spacing: {
          unit: '16px'
        }
      }
    };
    
    // Test workflow: propose surface
    const proposalResult = workflow.proposeSurface(mockSurface);
    console.log(`  Surface proposed: ${proposalResult.type}`);
    
    // Test workflow: accept surface
    if (proposalResult.proposal) {
      const acceptResult = workflow.acceptSurface(proposalResult.proposal);
      console.log(`  Surface accepted: ${acceptResult.type}`);
    }
    
    // Test pinning: pin the surface
    const pinResult = pinningManager.pinSurface(mockSurface, 'Test surface for validation');
    console.log(`  Surface pinned: ${pinResult.success}`);
    
    // Test pinning: check if pinned
    const pinStatus = pinningManager.isPinned(pinResult.surfaceId || 'unknown');
    console.log(`  Pin status check: ${pinStatus.pinned}`);
    
    // Get statistics
    const workflowStats = workflow.getStatistics();
    const pinningStats = pinningManager.getStatistics();
    
    console.log(`  Workflow stats: ${workflowStats.totalProposals} total, ${workflowStats.accepted} accepted`);
    console.log(`  Pinning stats: ${pinningStats.activePinned} active pinned surfaces`);
    
    return { 
      success: true, 
      workflow: { proposalResult, acceptResult }, 
      pinning: { pinResult, pinStatus },
      stats: { workflow: workflowStats, pinning: pinningStats }
    };
  } catch (error) {
    console.error(`  Test failed: ${error.message}`);
    return { success: false, error: error.message };
  }
}

/**
 * Test 3: Pruning with pinning protection
 */
function testPruningWithProtection() {
  console.log('\nTest 3: Pruning with pinning protection');
  
  try {
    // Create surfaces - one pinned, one not
    const surfaces = [
      {
        metadata: {
          id: 'pinned-surface',
          title: 'Important Dashboard',
          description: 'A surface that should be protected',
          author: 'System',
          created: new Date(Date.now() - 10 * 24 * 60 * 60 * 1000).toISOString(), // 10 days old
          modified: new Date().toISOString()
        },
        components: [{ id: 'comp-1', component: 'MetricGauge', props: { value: 50 } }],
        layout: { type: 'flex' },
        styles: { theme: 'light', spacing: { unit: '16px' } }
      },
      {
        metadata: {
          id: 'unpinned-surface',
          title: 'Old Test Surface',
          description: 'An old surface that should be pruned',
          author: 'Test Suite',
          created: new Date(Date.now() - 45 * 24 * 60 * 60 * 1000).toISOString(), // 45 days old
          modified: new Date(Date.now() - 45 * 24 * 60 * 60 * 1000).toISOString()
        },
        components: [{ id: 'comp-2', component: 'FactList', props: { facts: [] } }],
        layout: { type: 'flex' },
        styles: { theme: 'light', spacing: { unit: '16px' } }
      }
    ];
    
    // Create engagement metrics
    const engagementMetrics = {
      'pinned-surface': { score: 0.8, lastUsed: Date.now() - (5 * 24 * 60 * 60 * 1000) }, // 5 days ago
      'unpinned-surface': { score: 0.05, lastUsed: Date.now() - (50 * 24 * 60 * 60 * 1000) } // 50 days ago
    };
    
    // Create pinning manager and pin the important surface
    const pinningManager = createSurfacePinningManager();
    pinningManager.pinSurface(surfaces[0], 'Critical business dashboard');
    
    // Test pruning
    const pruningResult = pruneUnusedSurfaces(surfaces, engagementMetrics, {
      engagementThreshold: 0.1,
      maxAgeDays: 30,
      preservePinned: true
    });
    
    console.log(`  Pruning results:`);
    console.log(`    Total surfaces: ${pruningResult.stats.total}`);
    console.log(`    Remaining: ${pruningResult.stats.remaining}`);
    console.log(`    Removed: ${pruningResult.stats.removed}`);
    console.log(`    Preserved (pinned): ${pruningResult.stats.preserved}`);
    
    // Verify that the pinned surface was preserved and the old one was removed
    const remainingIds = pruningResult.remaining.map(s => s.metadata?.id);
    const removedIds = pruningResult.removed.map(r => r.surface.metadata?.id);
    
    const pinnedPreserved = remainingIds.includes('pinned-surface');
    const oldRemoved = removedIds.includes('unpinned-surface');
    
    console.log(`  Pinned surface preserved: ${pinnedPreserved}`);
    console.log(`  Old surface removed: ${oldRemoved}`);
    
    return {
      success: true,
      pruningResult,
      verification: { pinnedPreserved, oldRemoved }
    };
  } catch (error) {
    console.error(`  Test failed: ${error.message}`);
    return { success: false, error: error.message };
  }
}

/**
 * Test 4: Interaction layer creation (DOM-based)
 */
function testInteractionLayer() {
  console.log('\nTest 4: Interaction layer creation');
  
  try {
    // Create a mock proposal
    const mockProposal = {
      sdl: {
        metadata: {
          title: 'Test Interaction Surface',
          description: 'A surface for testing interaction layer',
          tags: ['test', 'interaction'],
          author: 'Test Suite',
          created: new Date().toISOString(),
          modified: new Date().toISOString()
        },
        components: [{ id: 'test-badge', component: 'AgentStatusBadge', props: { agentId: 'test-agent', status: 'active' } }],
        layout: { type: 'flex' },
        styles: { theme: 'light', spacing: { unit: '16px' } }
      },
      explanation: 'This surface shows agent status information',
      benefit: 'Provides quick visibility into agent states'
    };
    
    // Test interaction layer creation
    const interactionLayer = createInteractionLayer(mockProposal, {
      container: 'body',
      onAction: (action) => {
        console.log(`    Interaction layer action received: ${action.type}`);
      }
    });
    
    console.log(`  Interaction layer created with ID: ${interactionLayer.id}`);
    
    // Test toast notification
    const toast = showSurfaceToast(mockProposal, {
      duration: 3000,
      position: 'top-right',
      onAction: (action) => {
        console.log(`    Toast action received: ${action.type}`);
      }
    });
    
    console.log(`  Toast notification created with ID: ${toast.id}`);
    
    return { 
      success: true, 
      interactionLayerId: interactionLayer.id,
      toastId: toast.id
    };
  } catch (error) {
    console.error(`  Test failed: ${error.message}`);
    return { success: false, error: error.message };
  }
}

// Run all tests
async function runAllTests() {
  console.log('Starting Self-Development Engine Integration Tests...\n');
  
  const testResults = [];
  
  // Run tests
  testResults.push(await testAnalysisToGenerationFlow());
  testResults.push(testWorkflowAndPinning());
  testResults.push(testPruningWithProtection());
  testResults.push(testInteractionLayer());
  
  // Summary
  console.log('\n=== Test Summary ===');
  const passed = testResults.filter(r => r.success).length;
  const total = testResults.length;
  
  console.log(`Tests passed: ${passed}/${total}`);
  
  testResults.forEach((result, index) => {
    const status = result.success ? 'PASS' : 'FAIL';
    console.log(`  Test ${index + 1}: ${status}`);
    if (!result.success) {
      console.log(`    Error: ${result.error}`);
    }
  });
  
  console.log('\n=== Integration Tests Complete ===');
  
  return { passed, total, results: testResults };
}

// Execute tests if this file is run directly
if (require.main === module) {
  runAllTests().then(({ passed, total }) => {
    process.exit(passed === total ? 0 : 1);
  }).catch(error => {
    console.error('Unhandled error in tests:', error);
    process.exit(1);
  });
}

module.exports = {
  testAnalysisToGenerationFlow,
  testWorkflowAndPinning,
  testPruningWithProtection,
  testInteractionLayer,
  runAllTests
};
